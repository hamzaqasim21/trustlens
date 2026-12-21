# ============================================================
# TrustLens — Misinformation assessment (AI classifier + rule check)
# ============================================================
#
# WHY THIS EXISTS
# ---------------
# The XLM-RoBERTa classifier's "financial_scam" class was trained on an SMS
# spam dataset used as a stand-in (no public Instagram-scam dataset exists).
# SMS spam is mostly advertising, so the class learned "promotional wording
# = scam". Measured on real scans (2026-09-25): "Follow @x to learn how to
# build an expert brand" -> financial_scam 99%; an earphones advert ->
# financial_scam 100%; a bio that only says "Biz inquiries: <email>" -> 85%.
# On 20 ordinary creator captions it raised 8 false alarms, and because the
# worst of ~13 texts decides the module score, one false alarm was enough to
# zero the whole misinformation score for almost any creator who promotes
# anything.
#
# THE RULE
# --------
# - A "financial_scam" label only counts when a hard red flag backs it up
#   (guaranteed returns, impossible claims, disguised links, ...). Without
#   one, that single class's probability is set aside and the text is judged
#   on the remaining classes.
# - A hard red flag counts even when the model says "credible", because the
#   model also misses concrete scam wording ("guaranteed 50% monthly
#   returns" -> credible, risk 3).
# - The same now holds for "health_misinformation" (changed 2026-12-08, on
#   evidence): that class was trained on COVID-era news claims (CoAID), so it
#   learned "news-style writing = health misinformation". Measured on 1,534
#   real captions from 150 public accounts (evaluate_models.py): ordinary
#   news (Al Jazeera on Sudan, Reuters on a Japanese spacecraft, the
#   Financial Times) came back health_misinformation at ~89%, and every one
#   of those health-only flags was a false alarm; the genuinely suspicious
#   captions in that sample all carried a red flag ("miracle drug", a
#   "get wealthy" Telegram link). Health claims with scam wording ("cures
#   diabetes", "miracle") are still caught by the health_claim red flag.
# - Very short texts (fewer than MIN_WORDS real words, after removing
#   hashtags, @mentions and links) are not judged by the AI alone: there is
#   no sentence for it to read. Measured false alarms: "#BiggBoss20",
#   "Money Mentor", "humnewspk.com" -> sensational clickbait. A red flag in a
#   short text still counts.
# - The other classes (political, clickbait, Urdu) are weighted by how often
#   they were right on held-out data (LABEL_PRECISION below).
# Effect on the 150 real accounts: accounts with a misinformation score
# under 50 went from 22 to 6; on the 4,640-text test set, genuine texts
# wrongly flagged went from 5.1% to 4.4%. Cost, stated plainly: formal
# health claims without scam wording are no longer flagged by the AI alone.
#
# The browser extension already judged captions this way (red flags lead,
# the category only corroborates). The website now uses the same rules, from
# the same red_flags.py, so the two can't disagree about the same caption.
#
# HONESTY: the red flags are hand-written regular expressions, NOT AI. This
# module is a hybrid — AI classifier + rule-based corroboration — and must
# be described that way.

from red_flags import detect_red_flags

import re

# Classes measured to over-fire on real Instagram text: they only count when a
# hard red flag backs them up.
# urdu_misinformation added 2026-12-12: on the held-out test set the model gave
# that label to ALL 90 Urdu-script texts (40 fake AND 50 genuine), i.e. it
# detects the Urdu script, not misinformation (hence its 44% precision); live,
# it flagged 15 of 16 ordinary Urdu bios/captions (BBC Urdu news, Babar Azam's
# flag caption, an HBL ad). Urdu reel speech already had this rule
# (scan_service._unbacked_urdu_label).
NEEDS_RED_FLAG = ("financial_scam", "health_misinformation", "urdu_misinformation")

# Fewer real words than this and the AI's label alone is not used.
MIN_WORDS = 5


# Contact lines ("For Business Queries:", "Contact", "Email", "DM for
# collabs") are directions, not claims, so they don't count as words to judge.
# Found 2026-12-21: Ducky Bhai's bio "YouTuber | Gamer / For Business Queries:
# @x / For Other Queries: @y" -> sensational_clickbait 72% -> misinformation
# 57 "Flagged" on the Results page. Measured on 185 real bios + 1,403 real
# captions: this changes exactly that one text and nothing else.
_CONTACT = re.compile(
    r"\b(?:for\s+)?(?:(?:business|biz|brand|work|collab\w*|booking|pr|other|any|all|general|paid)\s+)*"
    r"(?:quer(?:y|ies)|inquir(?:y|ies)|enquir(?:y|ies)|collab(?:oration)?s?|bookings?|deals?)\b"
    r"|\bcontact(?:\s+(?:us|me))?\b|\be-?mail(?:\s+(?:us|me))?\b|\bdms?\b|\bmanagement\b|\bmgmt\b",
    re.I)


def real_words(text):
    """Words the classifier can actually read: no links, hashtags, mentions,
    numbers, emoji or contact lines."""
    text = re.sub(r"https?://\S+|www\.\S+|\S+\.(com|pk|net|org)\S*|[@#]\w+", " ", text or "")
    text = _CONTACT.sub(" ", text)
    return re.findall(r"[^\W\d_]{2,}", text)

# How often each label was actually right when the model gave it, measured on
# the held-out test set (precision column of the classification report in
# CLAUDE.md / misinfo_classifier/README.md). Without a red flag to back it, a
# label counts only as much as it has been shown to be right. Measured case
# that prompted this: "The official Instagram account of the Baltimore
# Ravens." was labelled political_propaganda at 95% and scored 5/100.
LABEL_PRECISION = {
    "health_misinformation": 0.89,
    "political_propaganda": 0.49,
    "sensational_clickbait": 0.60,
    "urdu_misinformation": 0.44,
}

# A hard red flag is a concrete scam signature, not a style of writing, so a
# text carrying one is scored as clearly risky even if the model disagreed.
HARD_FLAG_RISK_FLOOR = 85

# A text whose top AI label was set aside is only flagged if the labels left
# over still add up to a real risk (the module's own midpoint).
SET_ASIDE_FLAG_RISK = 50


def assess_text(text, classify):
    """Assess one bio or caption.

    `classify` is the model's classify_text (passed in so this logic can be
    tested without loading a 1 GB model). Returns the model's own verdict
    plus the verdict actually used for scoring, and why they differ.
    """
    model = classify(text)
    if model.get("status") != "success":
        return model

    probs = dict(model.get("category_scores") or {})
    model_category = model.get("primary_category")
    model_risk = model.get("risk_score")

    hard = [f for f in detect_red_flags(text) if f["severity"] == "high"]
    flags = [{"type": f["type"], "title": f["title"], "severity": f["severity"]} for f in hard]

    if hard:
        types = {f["type"] for f in hard}
        if "health_claim" in types:
            category = "health_misinformation"
        elif model_category != "credible":
            category = model_category
        else:
            category = "scam_pattern"
        risk = max(model_risk or 0, HARD_FLAG_RISK_FLOOR)
        note = "Counted: " + ", ".join(f["title"].lower() for f in hard) + "."
        corroborated = True
    else:
        # Set the over-firing classes aside and judge the text on the rest.
        remaining = {k: v for k, v in probs.items() if k not in NEEDS_RED_FLAG}
        category = max(remaining, key=remaining.get) if remaining else "credible"
        risk = round(100 * sum(p * LABEL_PRECISION.get(c, 1.0)
                               for c, p in probs.items()
                               if c not in ("credible",) + NEEDS_RED_FLAG))
        risk = max(0, min(100, risk))
        corroborated = False
        too_short = len(real_words(text)) < MIN_WORDS
        if too_short:
            category, risk = "credible", 0
        elif model_category in NEEDS_RED_FLAG and risk < SET_ASIDE_FLAG_RISK:
            # Found 2026-12-08: once the top label is set aside, the runner-up
            # can be a label with ~0% probability (garyvee's bio: "clickbait",
            # risk 0). Reporting it as a flag contradicted the risk score, so
            # the leftover label only counts if it is itself risky.
            category = "credible"
        if too_short and model_category != "credible":
            note = (f"Too short for the AI to judge on its own (fewer than {MIN_WORDS} real words), "
                    "and no concrete scam pattern was found, so it wasn't counted.")
        elif model_category == "financial_scam":
            note = ("The AI labelled this 'financial scam', but no concrete scam pattern was "
                    "found, so it wasn't counted — that label is unreliable on promotional captions.")
        elif model_category == "health_misinformation":
            note = ("The AI labelled this 'health misinformation', but no concrete health-scam wording "
                    "(such as a cure or miracle claim) was found, so it wasn't counted — on real "
                    "captions that label mostly fires on ordinary news.")
        elif model_category == "urdu_misinformation":
            note = ("The AI labelled this 'Urdu misinformation', but no concrete scam pattern was "
                    "found, so it wasn't counted — on test data the model gave that label to every "
                    "Urdu text, genuine or fake, so on its own it says nothing.")
        elif model_category in LABEL_PRECISION and LABEL_PRECISION[model_category] < 0.8:
            label = model_category.replace("_", " ")
            note = (f"The AI labelled this '{label}', a label that was right "
                    f"{round(LABEL_PRECISION[model_category] * 100)}% of the time on test data. "
                    f"With no concrete red flag behind it, it counts only that much.")
        else:
            note = None

    return {
        "status": "success",
        "input_type": model.get("input_type", "caption"),
        # What the score actually uses.
        "misinformation_flag": category != "credible",
        "primary_category": category,
        "confidence": round(probs.get(category, model.get("confidence", 0)), 4) if category in probs else model.get("confidence"),
        "risk_score": risk,
        # What the model said on its own, kept for transparency.
        "model_category": model_category,
        "model_risk_score": model_risk,
        "category_scores": probs,
        "red_flags": flags,
        "corroborated": corroborated,
        "note": note,
    }


def worst(assessments):
    """The single riskiest text decides the module score — one scam caption
    is enough to matter. Safe now that uncorroborated promo labels no longer
    count."""
    ok = [a for a in assessments if a.get("status") == "success"]
    return max(ok, key=lambda a: a["risk_score"]) if ok else None
