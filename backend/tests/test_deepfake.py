"""
Deepfake Scanner (Module 7): how its result enters the Trust Score, the
earned kill-switch, and that the scanner itself never crashes a scan.

The model's ACCURACY is measured in training (deepfake_model/README.md and
deepfake_meta.json), not here; these tests pin the wiring around it.
"""
import numpy as np
import pytest
from PIL import Image

import deepfake_detector
import scan_service
from trust_score import calculate_trust_score

REAL = {"status": "success", "band": "real", "p_ai": 0.03, "image_risk": 3}
FAKE = {"status": "success", "band": "fake", "p_ai": 0.97, "image_risk": 97}


def test_weights_follow_the_scope_and_still_add_up_to_100():
    mi = {"status": "success", "risk_score": 10}
    cred = {"confidence_score": 90}
    ts = calculate_trust_score(5, 80, mi, cred, REAL)
    w = ts["weights_used"]
    # 25 : 20 : 25 : 10 : 10 out of 90
    assert w == {"fake_follower": 27.78, "engagement": 22.22, "misinformation": 27.78,
                 "credential": 11.11, "deepfake": 11.11}
    assert round(sum(w.values()), 2) == 100.0
    assert ts["module_scores"]["deepfake"] == 97


@pytest.mark.parametrize("result", [
    None,
    {"status": "skipped"},                                   # no profile picture
    {"status": "error", "band": None, "image_risk": None},   # download failed
    {"status": "success", "band": "not_applicable", "image_risk": None},   # logo / pet
    {"status": "success", "band": "uncertain", "p_ai": 0.55, "image_risk": 55},
])
def test_no_clear_verdict_means_the_picture_is_left_out(result):
    ts = calculate_trust_score(5, 80, None, None, result)
    assert "deepfake" not in ts["weights_used"]
    assert ts == calculate_trust_score(5, 80, None, None, None)


def test_an_ai_face_lowers_the_score_but_only_caps_it_when_the_switch_is_on():
    real = calculate_trust_score(5, 80, None, None, REAL)["trust_score"]
    fake = calculate_trust_score(5, 80, None, None, FAKE)
    assert fake["trust_score"] < real and fake["trust_score"] > 15 and fake["killswitch"] is None
    killed = calculate_trust_score(5, 80, None, None, dict(FAKE, killswitch=True))
    assert killed["trust_score"] == 15 and killed["killswitch"] == "ai_face"
    assert killed["verdict"] == "High Risk"


def test_the_fake_account_switch_is_reported_first():
    ts = calculate_trust_score(90, 80, None, None, dict(FAKE, killswitch=True))
    assert ts["trust_score"] <= 15 and ts["killswitch"] == "fake_account"


# --------------------------------------------------------------------------- #
# scan_service: the kill-switch is decided from the earned flag
# --------------------------------------------------------------------------- #
class _Done:
    def __init__(self, value=None, exc=None):
        self.value, self.exc = value, exc

    def result(self, timeout=None):
        if self.exc:
            raise self.exc
        return self.value


def test_killswitch_needs_the_flag_earned_in_testing(monkeypatch):
    sure_fake = dict(FAKE, p_ai=0.95)
    monkeypatch.setattr(deepfake_detector, "killswitch_threshold", lambda: 0.90)
    monkeypatch.setattr(deepfake_detector, "killswitch_enabled", lambda: False)
    assert scan_service._picture_result(_Done(sure_fake))["killswitch"] is False
    monkeypatch.setattr(deepfake_detector, "killswitch_enabled", lambda: True)
    assert scan_service._picture_result(_Done(sure_fake))["killswitch"] is True
    # Below 90% it never fires, earned or not.
    assert scan_service._picture_result(_Done(dict(FAKE, p_ai=0.85)))["killswitch"] is False
    assert scan_service._picture_result(_Done(REAL))["killswitch"] is False


def test_a_slow_or_broken_scanner_never_breaks_the_scan():
    from concurrent.futures import TimeoutError as FutureTimeout
    for exc in (FutureTimeout(), RuntimeError("boom")):
        out = scan_service._picture_result(_Done(exc=exc))
        assert out["status"] == "error" and out["killswitch"] is False and out["message"]
    assert "deepfake" not in calculate_trust_score(5, 80, None, None, out)["weights_used"]


def test_no_picture_is_skipped_without_loading_any_model():
    assert deepfake_detector.analyze_profile_picture("")["status"] == "skipped"


# --------------------------------------------------------------------------- #
# The exported classifier: plain arithmetic on the saved weights
# --------------------------------------------------------------------------- #
def test_numpy_classifier_matches_a_hand_computed_logistic(monkeypatch):
    d = {"mean": np.zeros(3), "scale": np.ones(3), "W0": np.array([[1.0], [-2.0], [0.5]]), "b0": np.array([0.1])}
    monkeypatch.setitem(deepfake_detector._state, "probe", d)
    x = np.array([[0.2, 0.1, 0.4]])
    z = 0.2 * 1 - 0.1 * 2 + 0.4 * 0.5 + 0.1
    assert abs(deepfake_detector._probability(x) - 1 / (1 + np.exp(-z))) < 1e-9


HAVE_MODEL = (deepfake_detector.MODEL_DIR / "deepfake_probe.npz").exists()


@pytest.mark.skipif(not HAVE_MODEL, reason="trained model not present")
def test_the_real_model_says_not_applicable_for_a_picture_without_a_face():
    logo = Image.new("RGB", (320, 320), (225, 48, 108))
    out = deepfake_detector.analyze_image(logo)
    assert out["status"] == "success" and out["band"] == "not_applicable" and out["p_ai"] is None


def test_cache_tells_picture_sizes_apart_but_ignores_the_signature():
    base = "https://scontent.cdninstagram.com/v/t51/123_n.jpg"
    hd = deepfake_detector._cache_key(base + "?_nc_cat=1&oh=abc&oe=1")
    hd_new_signature = deepfake_detector._cache_key(base + "?_nc_cat=1&oh=xyz&oe=2")
    small = deepfake_detector._cache_key(base + "?stp=dst-jpg_s150x150_tt6&oh=abc")
    assert hd == hd_new_signature and hd != small


def test_a_failed_load_is_retried_not_given_up_for_good(monkeypatch):
    st = deepfake_detector._state
    monkeypatch.setitem(st, "loaded", False)
    monkeypatch.setitem(st, "error", "ImportError: earlier failure")
    monkeypatch.setitem(st, "failed_at", 0.0)        # long ago -> must try again
    calls = []
    monkeypatch.setattr(deepfake_detector, "meta", lambda: calls.append(1) or (_ for _ in ()).throw(OSError("x")))
    deepfake_detector._load()
    assert calls and st["error"].startswith("OSError")
    calls.clear()
    deepfake_detector._load()                         # just failed -> waits before retrying
    assert not calls


def test_short_memory_picks_the_small_model_or_waits(monkeypatch):
    st = deepfake_detector._state
    for k, v in {"loaded": False, "error": None, "failed_at": 0.0, "size": None}.items():
        monkeypatch.setitem(st, k, v)
    monkeypatch.setattr(deepfake_detector, "MODEL_SIZE", "large")
    tried = []
    monkeypatch.setattr(deepfake_detector, "meta", lambda: tried.append(deepfake_detector.model_size()) or 1 / 0)
    monkeypatch.setattr(deepfake_detector, "_commit_available_gb", lambda: 2.5)
    deepfake_detector._load()
    assert tried == ["small"]                         # 2.5 GB: large won't fit, small will
    monkeypatch.setitem(st, "failed_at", 0.0)
    monkeypatch.setattr(deepfake_detector, "_commit_available_gb", lambda: 1.5)
    tried.clear()
    deepfake_detector._load()
    assert tried == [] and "try again" in st["error"]   # 1.5 GB: nothing is loaded at all
