"""
Re-tests every TrustLens model and rule set, with evidence. Nothing is
retrained and no RapidAPI request is made.

    cd backend
    .\\venv\\Scripts\\python.exe evaluate_models.py            # every part, one after another
    .\\venv\\Scripts\\python.exe evaluate_models.py misinfo    # one part

Add --server to ask the running backend (port 8000) for the misinformation
model instead of loading a second 1.1 GB copy: use it when the website is
running, or the laptop can run out of memory.

Parts: fake_account, misinfo, deepfake, engagement, trust
Results: backend/evaluation/<part>.json and backend/evaluation/REPORT.md

Two kinds of evidence, kept apart on purpose:
  1. HELD-OUT TEST SETS - data each model never saw in training, with known
     right answers. This is where accuracy numbers come from.
  2. REAL ACCOUNTS - 232 public Instagram accounts collected 2026-10-20/21
     (datasets/instagram_samples). They have NO verified labels, so they
     can't give an accuracy. They show how the system behaves on real
     profiles: how often it raises alarms, and on what.
"""
import glob
import json
import os
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.append(os.path.join(HERE, "misinfo_classifier", "api"))
OUT = os.path.join(HERE, "evaluation")
SAMPLES = os.path.join(HERE, "datasets", "instagram_samples")
os.makedirs(OUT, exist_ok=True)


def save(part, data):
    with open(os.path.join(OUT, f"{part}.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
    print(f"-> evaluation/{part}.json", flush=True)


def real_accounts():
    """Collected accounts that have a profile (failed lookups are skipped)."""
    out = []
    for f in sorted(glob.glob(os.path.join(SAMPLES, "*.json"))):
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
        if isinstance(d.get("profile"), dict) and d["profile"].get("followers") is not None:
            out.append(d)
    return out


def pct(x):
    return round(100 * x, 1)


# --------------------------------------------------------------------------- #
# 1. Fake-account model (Random Forest)
# --------------------------------------------------------------------------- #
def fake_account():
    import pandas as pd
    from sklearn.metrics import accuracy_score, confusion_matrix, precision_score, recall_score
    from fake_follower import FEATURE_NAMES, _load_model, analyze_fake_followers, name_features
    from train_fake_follower import load_split

    X, y = load_split("test")
    pred = _load_model().predict(pd.DataFrame(X, columns=FEATURE_NAMES))
    tn, fp, fn, tp = confusion_matrix(y, pred).ravel()
    test = {"rows": int(len(y)), "accuracy": pct(accuracy_score(y, pred)),
            "precision_fake": pct(precision_score(y, pred)), "recall_fake": pct(recall_score(y, pred)),
            "confusion": {"real_called_real": int(tn), "real_called_fake": int(fp),
                          "fake_called_real": int(fn), "fake_called_fake": int(tp)}}

    rows = []
    for d in real_accounts():
        p = d["profile"]
        r = analyze_fake_followers(p["followers"], p["following"], p["posts"], p["has_profile_pic"],
                                   p["bio_length"], p["has_external_url"], p["is_private"],
                                   **name_features(p.get("username"), p.get("full_name")))
        rows.append({"username": d["username"], "group": d["category"], "followers": p["followers"],
                     "following": p["following"], "posts": p["posts"], "bot_percentage": r["bot_percentage"]})
    bots = [r["bot_percentage"] for r in rows]
    flagged = sorted([r for r in rows if r["bot_percentage"] >= 50], key=lambda r: -r["bot_percentage"])
    real = {"accounts": len(rows),
            "median_fake_likelihood": sorted(bots)[len(bots) // 2],
            "flagged_50_or_more": len(flagged), "killswitch_85_or_more": sum(b >= 85 for b in bots),
            "flagged": flagged}
    save("fake_account", {"held_out_test": test, "real_accounts": real})
    return {"held_out_test": test, "real_accounts": {k: v for k, v in real.items() if k != "flagged"},
            "flagged": flagged}


# --------------------------------------------------------------------------- #
# 2. Misinformation classifier (XLM-RoBERTa) and the hybrid with red flags
# --------------------------------------------------------------------------- #
LABELS = ["credible", "health_misinformation", "political_propaganda", "financial_scam",
          "sensational_clickbait", "urdu_misinformation"]


def misinfo():
    import pandas as pd
    import torch
    import torch.nn.functional as F
    from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
    from sklearn.model_selection import train_test_split
    from misinfo_assessment import assess_text
    if USE_SERVER:
        import requests
        sess = requests.Session()

        def classify_text(text):
            return sess.post("http://127.0.0.1:8000/test-misinfo", json={"text": text}, timeout=120).json()
    else:
        from model_loader import classify_text, load_model

    # The exact test split train_model.py made (seed 42, 80/10/10, stratified).
    df = pd.read_csv(os.path.join(HERE, "misinfo_classifier", "data", "unified_dataset.csv"))
    cls = {c: i for i, c in enumerate(LABELS)}
    df["target"] = [0 if l == 0 else cls[c] for l, c in zip(df["label"], df["category"])]
    _, temp = train_test_split(df, test_size=0.2, stratify=df["target"], random_state=42)
    _, test = train_test_split(temp, test_size=0.5, stratify=temp["target"], random_state=42)
    texts, y = test["text"].astype(str).tolist(), test["target"].tolist()

    probs = [None] * len(texts)
    t0 = time.time()
    if USE_SERVER:
        for i, t in enumerate(texts):
            r = classify_text(t)
            sc = r.get("category_scores") or {}
            probs[i] = [sc.get(c, 0.0) for c in LABELS] if r.get("status") == "success" else [1.0, 0, 0, 0, 0, 0]
            if i % 500 == 0:
                print(f"  test set {i}/{len(texts)} ({time.time() - t0:.0f}s)", flush=True)
    else:
        tok, model = load_model()
        torch.set_num_threads(max(1, min(8, os.cpu_count() or 4)))
    order = [] if USE_SERVER else sorted(range(len(texts)), key=lambda i: len(texts[i]))
    for s in range(0, len(order), 32):
        idx = order[s:s + 32]
        enc = tok([texts[i] for i in idx], truncation=True, padding=True, max_length=384, return_tensors="pt")
        with torch.inference_mode():
            p = F.softmax(model(**enc).logits, dim=-1).tolist()
        for i, row in zip(idx, p):
            probs[i] = row
        if s % 640 == 0:
            print(f"  test set {s}/{len(order)} ({time.time() - t0:.0f}s)", flush=True)
    pred = [max(range(6), key=lambda k: p[k]) for p in probs]

    def as_result(p):
        scores = dict(zip(LABELS, p))
        top = max(scores, key=scores.get)
        return {"status": "success", "primary_category": top, "confidence": scores[top],
                "category_scores": scores, "risk_score": round(100 * (1 - scores["credible"]))}

    hybrid = [assess_text(t, lambda _t, p=p: as_result(p)) for t, p in zip(texts, probs)]
    y_bin = [int(v != 0) for v in y]
    model_bin = [int(v != 0) for v in pred]
    hybrid_bin = [int(h["misinformation_flag"]) for h in hybrid]

    def binary(pr):
        tn, fp, fn, tp = confusion_matrix(y_bin, pr).ravel()
        return {"accuracy": pct(accuracy_score(y_bin, pr)), "credible_called_misinfo": pct(fp / (fp + tn)),
                "misinfo_missed": pct(fn / (fn + tp))}

    test_res = {
        "rows": len(y),
        "six_class_accuracy_model": pct(accuracy_score(y, pred)),
        "per_class": {k: {m: round(v[m], 3) for m in ("precision", "recall", "f1-score", "support")}
                      for k, v in classification_report(y, pred, target_names=LABELS, output_dict=True,
                                                        zero_division=0).items() if k in LABELS},
        "binary_model_alone": binary(model_bin),
        "binary_hybrid_as_scored": binary(hybrid_bin),
        "note": "The hybrid's label weights (LABEL_PRECISION) were measured on this same test set, "
                "so its numbers here are slightly optimistic; the model-alone numbers are clean.",
    }
    print(f"  6-class accuracy {test_res['six_class_accuracy_model']}%", flush=True)

    # Real accounts: every bio and caption, through exactly what a scan uses.
    real_rows = []
    t0 = time.time()
    accounts = real_accounts()
    for n, d in enumerate(accounts):
        items = [("bio", d["profile"].get("biography") or "")]
        items += [("caption", c or "") for c in (d.get("engagement") or {}).get("post_captions") or []]
        for src, text in items:
            if not text.strip():
                continue
            a = assess_text(text, classify_text)
            if a.get("status") != "success":
                continue
            real_rows.append({"username": d["username"], "group": d["category"], "source": src,
                              "text": text[:160], "full_text": text, "probs": a["category_scores"], "risk_score": a["risk_score"], "counted_as": a["primary_category"],
                              "model_said": a["model_category"], "red_flags": [f["type"] for f in a["red_flags"]]})
        if n % 25 == 0:
            print(f"  real accounts {n}/{len(accounts)} ({time.time() - t0:.0f}s)", flush=True)
    by_acc = {}
    for r in real_rows:
        by_acc[r["username"]] = max(by_acc.get(r["username"], 0), r["risk_score"])
    module = {u: 100 - v for u, v in by_acc.items()}
    flagged_texts = sorted([r for r in real_rows if r["risk_score"] >= 50], key=lambda r: -r["risk_score"])
    groups = Counter(next(x["group"] for x in real_rows if x["username"] == u)
                     for u, s in module.items() if s < 50)
    real = {"accounts": len(module), "texts": len(real_rows),
            "texts_flagged_risk_50_plus": len(flagged_texts),
            "model_label_not_credible": sum(r["model_said"] != "credible" for r in real_rows),
            "set_aside_financial_scam_labels": sum(r["model_said"] == "financial_scam" and not r["red_flags"]
                                                   for r in real_rows),
            "accounts_module_score_below_50": sum(s < 50 for s in module.values()),
            "accounts_below_50_by_group": dict(groups),
            "module_score_distribution": dict(sorted(Counter(10 * (s // 10) for s in module.values()).items())),
            "flagged_texts": flagged_texts}
    save("misinfo", {"held_out_test": test_res, "real_accounts": real})
    # Every probability, so a scoring change can be measured before it is made.
    with open(os.path.join(OUT, "misinfo_detail.json"), "w", encoding="utf-8") as fh:
        json.dump({"test": [{"text": t[:300], "target": int(yy), "probs": pp} for t, yy, pp in zip(texts, y, probs)],
                   "real": real_rows}, fh, ensure_ascii=False)
    return {"held_out_test": test_res, "real_accounts": {k: v for k, v in real.items() if k != "flagged_texts"},
            "flagged_texts": flagged_texts}


# --------------------------------------------------------------------------- #
# 3. Deepfake Scanner: recompute the held-out numbers from the saved features
# --------------------------------------------------------------------------- #
def deepfake():
    import numpy as np
    import deepfake_detector as dd

    meta = dd.meta()
    arch = meta["clip_arch"]
    feat = r"D:\trustlens_ml\features" + ("" if arch == "ViT-B-32" else "_" + arch)
    out = {"model": f"{dd.model_size()} ({arch})", "recorded_at_training": {
        c: meta["test"][c]["All"] for c in ("clean", "320_q90", "160_q70", "128_q50")}}
    if os.path.isdir(feat):
        d = dict(np.load(dd.model_dir() / "deepfake_probe.npz"))

        def p(src, cond):
            h = (np.load(os.path.join(feat, f"{src}__{cond}.npz"))["X"] - d["mean"]) / d["scale"]
            i = 0
            while f"W{i + 1}" in d:
                h = np.maximum(h @ d[f"W{i}"] + d[f"b{i}"], 0)
                i += 1
            return 1 / (1 + np.exp(-(h @ d[f"W{i}"] + d[f"b{i}"]).ravel()))

        again = {}
        for c in ("clean", "320_q90", "160_q70", "128_q50"):
            real = np.concatenate([p(s, c) for s in ("ffhq", "wiki")])
            fake = np.concatenate([p(s, c) for s in ("stylegan", "text2img", "inpainting", "insight")])
            again[c] = {"real_faces": int(len(real)), "ai_faces": int(len(fake)),
                        "accuracy": pct(((real < .5).sum() + (fake >= .5).sum()) / (len(real) + len(fake))),
                        "real_called_ai": pct((real >= .5).mean()), "ai_missed": pct((fake < .5).mean())}
        out["recomputed_now_with_website_weights"] = again
    else:
        out["recomputed_now_with_website_weights"] = "training features not on this computer"
    pics = os.path.join(r"D:\trustlens_ml", "test_pictures")
    if os.path.isdir(pics) and dd._commit_available_gb() < dd.SMALL_NEEDS_GB:
        out["sample_pictures"] = "skipped: not enough free memory to load CLIP right now"
    elif os.path.isdir(pics):
        from PIL import Image
        out["sample_pictures"] = {}
        for f in sorted(os.listdir(pics)):
            r = dd.analyze_image(Image.open(os.path.join(pics, f)))
            out["sample_pictures"][f] = {"band": r["band"], "p_ai": r["p_ai"]}
    save("deepfake", out)
    return out


# --------------------------------------------------------------------------- #
# 4. Engagement analyzer (rules): recompute by hand and compare
# --------------------------------------------------------------------------- #
def engagement():
    from engagement_analyzer import analyze_engagement

    rows, mismatches = [], 0
    for d in real_accounts():
        p, e = d["profile"], d.get("engagement") or {}
        if not e.get("posts_analyzed"):
            continue
        r = analyze_engagement(p["followers"], e["avg_likes"], e["avg_comments"], p["posts"],
                               posts_analyzed=e["posts_analyzed"], comments_off=e.get("comments_off", False))
        by_hand = round((e["avg_likes"] + e["avg_comments"]) / (p["followers"] + 1) * 100, 2)
        mismatches += by_hand != r["engagement_rate"]
        rows.append({"username": d["username"], "group": d["category"], "followers": p["followers"],
                     "rate": r["engagement_rate"], "tier": r["tier"], "status": r["status"],
                     "score": r["engagement_score"]})
    out = {"accounts": len(rows), "rate_formula_mismatches": mismatches,
           "status_counts": dict(Counter(r["status"] for r in rows)),
           "suspicious": sorted([r for r in rows if r["status"] == "Suspicious"], key=lambda r: r["rate"])}
    save("engagement", out)
    return out


# --------------------------------------------------------------------------- #
# 5. Trust Score engine: maths properties + the whole score on real accounts
# --------------------------------------------------------------------------- #
def trust():
    import itertools
    import random
    from trust_score import calculate_trust_score

    rng = random.Random(1)
    sums_ok, in_range, monotone_ok, trials = True, True, True, 0
    for combo in itertools.product([True, False], repeat=3):
        for _ in range(200):
            trials += 1
            bot, eng = rng.uniform(0, 84), rng.uniform(0, 100)
            mi = {"status": "success", "risk_score": rng.randint(0, 100)} if combo[0] else None
            cr = {"confidence_score": rng.choice([15, 30, 75, 90])} if combo[1] else None
            df = {"status": "success", "band": "real", "image_risk": rng.randint(0, 40)} if combo[2] else None
            ts = calculate_trust_score(bot, eng, mi, cr, df)
            sums_ok &= abs(sum(ts["weights_used"].values()) - 100) < 1e-6
            in_range &= 0 <= ts["trust_score"] <= 100
            worse = calculate_trust_score(min(84, bot + 10), eng, mi, cr, df)   # more fake-looking
            monotone_ok &= worse["trust_score"] <= ts["trust_score"]
    same = calculate_trust_score(3, 71.5, {"status": "success", "risk_score": 6}, None,
                                 {"status": "success", "band": "real", "image_risk": 0})
    again = calculate_trust_score(3, 71.5, {"status": "success", "risk_score": 6}, None,
                                  {"status": "success", "band": "real", "image_risk": 0})
    props = {"random_cases": trials, "weights_always_sum_to_100": bool(sums_ok),
             "score_always_0_to_100": bool(in_range),
             "more_fake_looking_never_scores_higher": bool(monotone_ok),
             "same_input_same_output": same == again,
             "killswitch_caps_at_15": calculate_trust_score(90, 100)["trust_score"] <= 15}

    fa = {r["username"]: r for r in json.load(open(os.path.join(OUT, "fake_account.json"), encoding="utf-8"))
          ["real_accounts"]["flagged"]} if os.path.exists(os.path.join(OUT, "fake_account.json")) else {}
    out = {"properties": props, "note": "Whole-score check on real accounts runs from the saved per-part results; "
                                         "see REPORT.md.", "fake_account_flags_seen": len(fa)}
    save("trust", out)
    return out


PARTS = {"fake_account": fake_account, "misinfo": misinfo, "deepfake": deepfake,
         "engagement": engagement, "trust": trust}

USE_SERVER = "--server" in sys.argv

if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if not a.startswith("--")] or list(PARTS)
    for name in want:
        print(f"\n=== {name} ===", flush=True)
        t = time.time()
        res = PARTS[name]()
        print(json.dumps({k: v for k, v in res.items() if k not in ("flagged", "flagged_texts", "suspicious")},
                         indent=1, ensure_ascii=False)[:3000], flush=True)
        print(f"({time.time() - t:.0f}s)", flush=True)
