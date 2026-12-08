# TrustLens model evaluation (2026-12-08)

Re-run any time, no retraining and no RapidAPI requests:

```
cd backend
.\venv\Scripts\python.exe evaluate_models.py                 # everything
.\venv\Scripts\python.exe evaluate_models.py misinfo --server # misinformation via the running backend
```

The raw results are the `.json` files in this folder.

Two kinds of evidence, kept apart on purpose:

1. **Held-out test sets.** Data each model never saw in training, with known right answers.
   All the accuracy numbers come from these.
2. **Real accounts.** 185 public Instagram accounts collected on 2026-10-20/21
   (`datasets/instagram_samples/`). They have no verified labels, so they can't give an
   accuracy. They show how the system behaves on real profiles: how often it raises an alarm,
   and on what.

## 1. Fake-account model (Random Forest, trained by us)

| Held-out test (120 accounts) | |
|---|---|
| Accuracy | **95.8%** |
| Real accounts wrongly called fake | 3 of 60 |
| Fake accounts missed | 2 of 60 |

**On real accounts:**

- **Established accounts (1,000+ followers): 0 of 115 flagged.** The highest fake-likelihood was 27.5%.
- **Tiny or empty accounts (under 1,000 followers): 51 of 70 flagged.** 33 of them have 0 posts. These are handles that
  turned out not to be the real celebrity's account (e.g. "alexhormozi" with 0 followers), so
  flagging them is correct behaviour.
- **Its limit, stated plainly:** the model judges whether the *account itself* is fake. It
  does not inspect followers, because Instagram blocks outside tools from reading follower
  lists. A genuine account can still have bot followers. The engagement check is the signal
  for that, and the Results page says so.

## 2. Misinformation classifier (XLM-RoBERTa, fine-tuned by us) + red-flag rules

**Held-out test (4,640 texts):**

- **6-class accuracy: 77.3%.** This matches the reported 77%.
- The model alone wrongly flags 26.4% of genuine texts, the weakness behind the "credible"
  class's 74% recall.

**On real accounts (1,534 bios and captions, 150 accounts):** every text the system
scored as risky was read by hand.

| | Before 2026-12-08 | After |
|---|---|---|
| Texts scored risky (50+) | 34 | **7** |
| Accounts with misinformation score under 50 | 22 of 150 | **6 of 150** |
| Genuinely suspicious captions caught | 2 | **2** |

**What was wrong:**

- The "health misinformation" class was trained on COVID-era *news* (CoAID), so ordinary news
  captions came back "health misinformation" at ~89%. Examples: Al Jazeera on Sudan, Reuters on
  a Japanese spacecraft, the Financial Times, even Ronaldo's "@WHOOP, now available in Arabic".
- Tiny fragments such as "#BiggBoss20", "Money Mentor" and "humnewspk.com" came back
  "clickbait".

**What changed (`misinfo_assessment.py`):**

- A "health misinformation" label now counts only when real health-scam wording backs it, for
  example a cure or miracle claim. This is the same rule as "financial scam" since 2026-09-25.
- Texts under 5 real words aren't judged by the AI alone.
- A red flag always counts.

**The cost, stated plainly:**

- On the old test set, the hybrid now misses 24.6% of misinformation texts (16.8% before).
  These are mostly formal COVID claims without scam wording.
- That trade was chosen on real-world evidence. Every genuinely suspicious real caption carried
  a red flag, and every AI-only health flag was a false alarm.

**Remaining real-world flags (7):**

- 2 genuinely suspicious: "the NEXT MIRACLE DRUG" and "People getting wealthy sharing
  testimonies on this telegram link".
- 5 "clickbait" labels on bios and short headlines, at risk 50-59.

## 3. Deepfake Scanner (CLIP ViT-L/14 + classifier trained by us)

Recomputed now with the website's own weights file, on 8,162 held-out faces of people never
seen in training:

| Picture size | Accuracy | Real photos called AI | AI faces missed |
|---|---|---|---|
| Original | 96.0% | 3.6% | 4.3% |
| 320 px (Instagram HD) | **94.3%** | 5.5% | 5.9% |
| 160 px | 89.9% | 11.0% | 9.6% |
| 128 px | 86.9% | 12.8% | 13.2% |

**Offline sample check** (`check_picture.py`):

- StyleGAN face: AI-generated, 100%
- Stable Diffusion face: AI-generated, 100%
- Real photo: real, 0%
- Logo: no face

**Live check:** Ronaldo's real profile picture came back as a real photo.

## 4. Engagement analyzer (rules)

- **Rate recomputed by hand for 136 real accounts: 0 mismatches.**
- **What was wrong:** the "normal for this size" benchmarks (5 / 3 / 1.5 / 0.8%) had no source,
  so Nike, Netflix and most news pages were "Suspicious".
- **What changed (2026-12-08):** they are now the **industry medians from HypeAuditor's State
  of Influencer Marketing 2026**. That report covers 88.7 million Instagram influencer accounts
  and uses the same formula, (likes + comments) / followers. The values are on page 18:

| Tier | Followers | Median |
|---|---|---|
| Nano | 1K–10K | 1.78% |
| Micro | 10K–50K | 0.54% |
| Mid-tier | 50K–500K | 0.43% |
| Macro | 500K–1M | 0.35% |
| Mega | 1M+ | 0.33% |

- **Effect on the 136 accounts:** "Suspicious" went from 48 to 33.
- **What's still "Suspicious":** accounts that really are far below the influencer median, such
  as Nike at 0.13% and The Rock at 0.09%. Many of them are brands or news pages, which normally
  sit below influencers. The page says so.

## 5. Trust Score engine (our formula)

1,600 random cases covering every combination of checks:

- The weights always sum to 100%.
- The score always stays between 0 and 100.
- A more fake-looking account never scores higher.
- The same input always gives the same output.
- The kill-switch caps the score at 15.

All of these held.

**Ronaldo's misinformation score of 94, worked out:**

- His riskiest caption ("Exciting news! Production of my first TV show…") was judged 83%
  credible, with 6% "financial scam" and 6% "political" left over.
- Weighted by how often each label is right, that gives risk 6, so the score is 100 − 6 = 94.
- All 12 of his texts were judged credible.
- His "#CR7FRAGRANCES" advert was labelled "financial scam" at 96% and counted as 0, because
  no real scam wording backs it.
