"""
Module 7 - Deepfake Scanner (scope 6.7): is the profile picture an
AI-generated face?

Pipeline for one picture (identical to how the model was trained and tested,
see deepfake_model/README.md):
  1. download   - the profile picture from Instagram's CDN (no API request)
  2. face gate  - MTCNN looks for a human face. No face (logo, pet, scenery)
                  -> "not applicable": the check doesn't run and adds nothing
                  to the Trust Score.
  3. crop       - the largest face, with a 0.35 margin each side
  4. features   - frozen CLIP (OpenAI's pretrained image model, used as-is,
                  never trained by us; ViT-L/14 by default) turns the face
                  into 768 numbers (512 with the small ViT-B/32 model)
  5. classify   - OUR trained classifier (deepfake_model/deepfake_probe.npz)
                  gives P(AI-generated)
  6. verdict    - below 60% confidence: "uncertain" (no verdict, not scored);
                  otherwise "AI-generated face" or "real photo"

What is ours and what isn't, for the panel: MTCNN and CLIP are pretrained
models used as-is. The classifier on top was trained by us on 39,395 faces
(real FFHQ + IMDB-WIKI photos; StyleGAN, Stable Diffusion, inpainting and
face-swap fakes) and tested on people it never saw.

History: Ali Ahmad designed and first trained this module (Aug 2026). It was
removed from the site on 2026-09-23 and retrained here on 2026-11-29 because
the original was trained on whole images while the live code cropped faces,
so its reported accuracy never described the pipeline that actually ran.
"""
from __future__ import annotations

import io
import json
import logging
import os
import threading
import time
from collections import OrderedDict
from pathlib import Path

import numpy as np
import requests
from PIL import Image

log = logging.getLogger(__name__)

_HERE = Path(__file__).resolve().parent
try:                                   # DEEPFAKE_MODEL may be set in backend/.env
    from dotenv import load_dotenv
    load_dotenv(_HERE / ".env")
except Exception:
    pass

# Two trained versions ship (deepfake_model/README.md has the numbers):
#   large - CLIP ViT-L/14: more accurate (89.9% at 160 px, 94.3% at 320 px),
#           ~2.2 GB of RAM, ~0.6 s a picture on this laptop's CPU. Default.
#   small - CLIP ViT-B/32: 86.5% / 88.7%, ~1 GB, ~0.05 s. For 8 GB laptops:
#           put DEEPFAKE_MODEL=small in backend/.env and restart.
MODEL_SIZE = "small" if os.getenv("DEEPFAKE_MODEL", "large").strip().lower() == "small" else "large"
MODEL_DIR = _HERE / "deepfake_model" / MODEL_SIZE     # the configured one; see model_dir()

# Loading needs memory that Windows can actually hand out ("commit": RAM plus
# the pagefile). Measured 2026-11-30: with ~1 GB left, loading the large model
# failed with "The paging file is too small" (os error 1455) and, other times,
# crashed the whole process. So the size is checked before loading, and only
# CLIP's image half is ever loaded (_load_clip_visual).
# Measured peaks of the lean load (image half only, see _load_clip_visual):
# large ~1.6 GB, small ~0.6 GB. The margins are wide on purpose: on
# 2026-12-07 the small model still crashed loading with 1.5 GB free, because
# other programs kept taking memory while it loaded.
LARGE_NEEDS_GB = 3.5
SMALL_NEEDS_GB = 2.0

# --- must match D:\trustlens_ml\scripts\deepfake_common.py (training) ---
CROP_MARGIN = 0.35
MIN_FACE_PROB = 0.90
MIN_FACE_PX = 48
# -------------------------------------------------------------------------

MIN_CONFIDENCE = 0.60
MAX_IMAGE_BYTES = 8 * 1024 * 1024

_state: dict = {"loaded": False, "error": None, "failed_at": 0.0}
RETRY_AFTER_S = 60          # a failed load is tried again, never given up for good
_load_lock = threading.Lock()
_run_lock = threading.Lock()          # one picture at a time on the CPU
_cache: "OrderedDict[str, dict]" = OrderedDict()
_CACHE_MAX = 500


def model_size() -> str:
    """The model actually in use: the configured one, unless memory was too
    short for it at load time (then "small")."""
    return _state.get("size") or MODEL_SIZE


def model_dir() -> Path:
    return _HERE / "deepfake_model" / model_size()


def _commit_available_gb() -> float:
    """Memory Windows can still promise (RAM + pagefile). Elsewhere: free RAM."""
    try:
        import ctypes

        class _Mem(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + [
                (n, ctypes.c_ulonglong) for n in ("total_phys", "avail_phys", "total_commit", "avail_commit",
                                                  "total_virtual", "avail_virtual", "avail_ext")]
        m = _Mem()
        m.dwLength = ctypes.sizeof(_Mem)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
            return m.avail_commit / 2 ** 30
    except Exception:
        pass
    try:
        import psutil
        return psutil.virtual_memory().available / 2 ** 30
    except Exception:
        return 99.0


def meta() -> dict:
    p = model_dir() / "deepfake_meta.json"
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def killswitch_enabled() -> bool:
    """The scope's kill-switch (an AI face at >=90% caps the Trust Score) is
    only live if testing earned it: it must fire on at most 1% of real
    photos at Instagram sizes. Decided by train.py and written in the meta."""
    try:
        return bool(meta()["killswitch"]["earned"])
    except Exception:
        return False


def killswitch_threshold() -> float:
    """P(AI) at which the kill-switch fires: chosen on validation data in
    training (never below the scope's 90%), then checked on the test set."""
    try:
        return max(0.90, float(meta()["killswitch"]["p_threshold"]))
    except Exception:
        return 1.01                     # unknown -> never fires


def _load_clip_visual(arch: str, pretrained: str):
    """CLIP's image half only, with the least memory possible.

    open_clip's normal load builds the WHOLE model (image and text halves),
    then reads the WHOLE weights file, before we drop the text half: for
    ViT-L/14 that peaked above the 4.4 GB this laptop had free once the other
    models were loaded, and crashed the server (2026-11-30). Here the model is
    built on PyTorch's "meta" device (shapes only, no memory), and only the
    image half's weights are read from the same file and put in place.
    Checked to give the identical features and preprocessing as the normal
    load (trustlens_ml/scripts/lean_clip_check.py)."""
    import torch
    import open_clip
    from safetensors import safe_open

    cfg = open_clip.get_pretrained_cfg(arch, pretrained)
    path = open_clip.download_pretrained(cfg)
    quiet = logging.getLogger()          # open_clip logs "initialized randomly": true
    level = quiet.level                  # for a moment, until the weights below go in
    quiet.setLevel(logging.ERROR)
    try:
        with torch.device("meta"):
            model = open_clip.create_model(arch, pretrained=None, device="meta")
    finally:
        quiet.setLevel(level)
    visual = model.visual
    del model
    state = {}
    with safe_open(path, framework="pt", device="cpu") as f:
        for key in f.keys():
            if key.startswith("visual."):
                state[key[len("visual."):]] = f.get_tensor(key)
    visual.load_state_dict(state, assign=True)
    visual.eval()
    visual.requires_grad_(False)
    preprocess = open_clip.image_transform(
        visual.image_size, is_train=False, mean=cfg.get("mean"), std=cfg.get("std"),
        resize_mode=cfg.get("resize_mode"), interpolation=cfg.get("interpolation"))
    return visual, preprocess


def _load():
    if _state["loaded"] or (_state["error"] and time.monotonic() - _state["failed_at"] < RETRY_AFTER_S):
        return
    with _load_lock:
        if _state["loaded"] or (_state["error"] and time.monotonic() - _state["failed_at"] < RETRY_AFTER_S):
            return
        free = _commit_available_gb()
        size = MODEL_SIZE
        if size == "large" and free < LARGE_NEEDS_GB:
            size = "small"
            log.warning("Deepfake scanner: only %.1f GB of memory free, using the small model", free)
        if free < SMALL_NEEDS_GB:
            _state["error"] = (f"only {free:.1f} GB of memory was free; the scanner needs {SMALL_NEEDS_GB:.0f} GB "
                               f"and will try again in a minute")
            _state["failed_at"] = time.monotonic()
            return
        _state["size"] = size
        try:
            import torch
            from facenet_pytorch import MTCNN
            m = meta()
            w = np.load(model_dir() / "deepfake_probe.npz")
            _state["probe"] = {k: w[k] for k in w.files}
            _state["visual"], _state["preprocess"] = _load_clip_visual(m["clip_arch"], m["clip_pretrained"])
            _state["mtcnn"] = MTCNN(keep_all=True, device="cpu")
            _state["torch"] = torch
            _state["loaded"] = True
            _state["error"] = None
        except Exception as e:                       # the site must still work without it
            log.exception("Deepfake scanner failed to load")
            _state["error"] = f"{type(e).__name__}: {e}"
            _state["failed_at"] = time.monotonic()


def warm_up():
    _load()


def status() -> dict:
    return {"loaded": _state["loaded"], "error": _state["error"], "model_size": model_size(),
            "configured_size": MODEL_SIZE}


def _probability(features: np.ndarray) -> float:
    """The trained classifier, as plain arithmetic on the exported weights
    (no pickle, so a library upgrade can never change a prediction)."""
    d = _state["probe"]
    h = (features - d["mean"]) / d["scale"]
    i = 0
    while f"W{i + 1}" in d:
        h = np.maximum(h @ d[f"W{i}"] + d[f"b{i}"], 0)
        i += 1
    z = (h @ d[f"W{i}"] + d[f"b{i}"]).ravel()[0]
    return float(1 / (1 + np.exp(-z)))


def _largest_face(img):
    boxes, probs = _state["mtcnn"].detect(img)
    if boxes is None:
        return None
    keep = [(b, p) for b, p in zip(boxes, probs) if p is not None and p >= MIN_FACE_PROB]
    if not keep:
        return None
    b, _ = max(keep, key=lambda t: (t[0][2] - t[0][0]) * (t[0][3] - t[0][1]))
    return tuple(float(v) for v in b)


def _crop(img, box):
    x1, y1, x2, y2 = box
    mx, my = (x2 - x1) * CROP_MARGIN, (y2 - y1) * CROP_MARGIN
    return img.crop((max(0, int(x1 - mx)), max(0, int(y1 - my)),
                     min(img.width, int(x2 + mx)), min(img.height, int(y2 + my))))


def _result(status, band=None, **kw):
    out = {"status": status, "band": band, "p_ai": None, "confidence": None,
           "image_risk": None, "face_size": None, "image_size": None, "message": ""}
    out.update(kw)
    return out


def analyze_image(img: Image.Image) -> dict:
    """Score one picture. Never raises."""
    _load()
    if not _state["loaded"]:
        return _result("error", message=f"The deepfake scanner isn't available: {_state['error']}")
    img = img.convert("RGB")
    size = f"{img.width}x{img.height}"
    with _run_lock:
        box = _largest_face(img)
        if box is None:
            return _result("success", "not_applicable", image_size=size,
                           message="No human face in the profile picture (logo, pet, object or scenery), "
                                   "so the AI-face check doesn't apply.")
        face = _crop(img, box)
        fsize = f"{face.width}x{face.height}"
        if min(face.size) < MIN_FACE_PX:
            return _result("success", "uncertain", image_size=size, face_size=fsize,
                           message=f"The face is only {fsize} px, too small to judge.")
        torch = _state["torch"]
        with torch.inference_mode():
            f = _state["visual"](_state["preprocess"](face).unsqueeze(0))
            f = (f / f.norm(dim=-1, keepdim=True)).float().numpy()
        p = _probability(f)
    conf = max(p, 1 - p)
    if conf < MIN_CONFIDENCE:
        band, msg = "uncertain", f"The model isn't sure either way ({p:.0%} AI-generated), so no verdict."
    elif p >= 0.5:
        band, msg = "fake", f"The face looks AI-generated or heavily retouched ({p:.0%} AI-like). Real studio photos with heavy retouching can look like this too."
    else:
        band, msg = "real", f"The face looks like a real photo ({1 - p:.0%} likely real)."
    return _result("success", band, p_ai=round(p, 4), confidence=round(conf, 4),
                   image_risk=int(round(p * 100)), face_size=fsize, image_size=size, message=msg)


def _cache_key(url: str) -> str:
    """The picture's address without its expiring signature, but WITH its
    size: Instagram serves the same photo at 150 px and full size under the
    same path, told apart only by the "stp" part of the query."""
    from urllib.parse import parse_qs, urlsplit
    parts = urlsplit(url)
    return parts.path + "|" + ",".join(parse_qs(parts.query).get("stp", []))


def analyze_profile_picture(url: str) -> dict:
    """Downloads and scores a profile picture. Never raises."""
    if not url:
        return _result("skipped", message="The account has no profile picture.")
    key = _cache_key(url)
    if key in _cache:
        _cache.move_to_end(key)
        return _cache[key]
    try:
        r = requests.get(url, timeout=(5, 15), stream=True)
        r.raise_for_status()
        data = r.raw.read(MAX_IMAGE_BYTES + 1, decode_content=True)
        if len(data) > MAX_IMAGE_BYTES:
            return _result("error", message="The profile picture is unexpectedly large; not checked.")
        img = Image.open(io.BytesIO(data))
        img.load()
    except Exception as e:
        return _result("error", message=f"Couldn't download the profile picture: {type(e).__name__}")
    out = analyze_image(img)
    if out["status"] == "success":
        _cache[key] = out
        if len(_cache) > _CACHE_MAX:
            _cache.popitem(last=False)
    return out
