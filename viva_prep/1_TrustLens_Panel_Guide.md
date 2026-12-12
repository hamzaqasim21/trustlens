# TrustLens — The Complete Panel Guide (Second Presentation)

*Everything about the project, in plain words. Updated 9 December 2026 for the second panel. Read sections 1–4 first (15 minutes). Then read sections 6 (where each AI model lives) and 7 (security): the panel focused on these last time. Use the rest as a reference.*

**Final Year Project, BS Computer Science, Air University Islamabad (Faculty of Computing and AI)**
Hamza Qasim (231556) · Ali Ahmad (231667) · Umar Zubair (231601) · Supervisor: M. Zulfiqar Khan

---

## What changed since the first presentation (read this first)

| Before (first panel) | Now |
|---|---|
| Deepfake Scanner: not in this version | **Built, retrained and live.** It checks the profile picture for AI-generated faces. 94.3% on unseen people |
| Reel audio only in the extension | **Website scans also listen to the 3 newest reels** (English and Urdu) |
| Creator and Brand dashboards set aside | **Restored.** Account type is chosen at sign-up |
| Comparison radar chart set aside | **Bar chart + radar chart are live** on the Compare page |
| Engagement benchmarks were our own guesses (5 / 3 / 1.5 / 0.8%) | **Industry standard:** HypeAuditor *State of Influencer Marketing 2026* (88.7 million accounts) |
| Misinformation false alarms on news captions | Fixed: "health" labels now need a red flag, like "scam" labels. Risky texts on real accounts: **34 → 7** |
| Trust Score had 4 checks | **5 checks** (profile picture added, weight 10) |
| Security: hashing, JWT, admin checks | **Added:** a brute-force limit on login and email codes, a server-side username check, and `show_db.py` to show the database live |
| Scope progress ~71% | **11 of 12 modules fully done, 1 partly (~96%)** |
| *(12 Dec live test)* Every Urdu caption was flagged "Urdu misinformation" | The Urdu label now needs a red flag too: the model gave it to **every** Urdu test text, genuine or fake (section 5, Module 6) |
| *(12 Dec live test)* A bit.ly link made a normal ad look like a scam | Short links count only next to money talk; Telegram / WhatsApp invites always count |
| *(12 Dec live test)* 3 of 14 famous-account scans failed on a RapidAPI hiccup | Hiccups are waited out and retried: all 16 accounts scanned |

---

## Contents

1. The 60-second story (memorise this)
2. The problem we are solving
3. What the project is built with (the tech, in plain words)
4. The journey of one scan: what happens in those 30 seconds
5. Every module, one by one
6. **Where each AI model lives: open the file** (NEW)
7. **Security: what is protected, and how to prove it on the database** (NEW)
8. How the Trust Score is calculated, and why those weights
9. All datasets and research papers (with links)
10. The demo: what to show, in what order, what to say
11. Question bank: what the panel may ask, and your answer
12. Honest limitations: say them before they catch you
13. Numbers to remember (one-page card)
14. Start-up checklist for the demo

---

## 1. The 60-second story (memorise this)

> "Every day people in Pakistan follow influencers who sell fake cures or fake investment schemes, or who have bought thousands of fake followers. Pakistan loses billions of dollars a year to digital scams. An ordinary person has no way to check whether an influencer is genuine.
>
> **TrustLens** is our answer. You type an Instagram username. In about 30 seconds TrustLens gives that account a **Trust Score from 0 to 100**, with a clear verdict: **Trusted**, **Moderate Risk** or **High Risk**.
>
> It gets there by running **five checks** on real, live Instagram data:
> 1. **Does the account itself look fake?** A machine-learning model we trained.
> 2. **Is the engagement real?** Likes and comments, compared with the industry median for an account of that size.
> 3. **Do the bio, the captions and what is *said* in the reels spread misinformation or scams?** A language model we fine-tuned. It reads English and Urdu, and scam-detection rules double-check it. A speech model turns the reel audio into text first.
> 4. **Are the credentials real?** If the bio says "Dr.", we check the official doctor registers.
> 5. **Is the profile picture an AI-generated face?** A deepfake detector we trained.
>
> Every score comes with a full breakdown of how it was made, so nothing is a black box. There is also a **Chrome extension** that puts a trust badge on Instagram reels while you scroll."

Say it slowly. That is your opening.

---

## 2. The problem we are solving

Three kinds of harm happen through influencers (all from our scope document):

| Problem | What it looks like | Which TrustLens check catches it |
|---|---|---|
| **Fake popularity** | Accounts buy followers and likes so they look big and trusted | Fake-account model + engagement check |
| **Misinformation and scams** | "This herb cures diabetes", "Guaranteed 300% returns", said in a caption or out loud in a reel | Misinformation classifier + red-flag rules + reel speech-to-text |
| **Fake identities and fake experts** | An AI-generated face as the profile picture; "Dr." with no medical licence | Deepfake Scanner; credential check against the PMDC / US NPI registers |

**Why it matters in Pakistan (from the scope document's references):**

- Pakistan loses about **US $9.3 billion a year** to digital financial scams (Internews Pakistan / Global Anti-Scam report, about 2.5% of GDP).
- Over a thousand people were arrested over online fraud complaints in 2024 (ProPakistani).

**Who uses TrustLens (three account types):**

- **Personal:** an ordinary person checking an account before trusting it.
- **Creator:** an influencer proving they are genuine with a Trust Badge.
- **Brand:** a company checking influencers before paying them (bulk checks and an API).

**What makes it different from HypeAuditor or Social Blade:** those tools are paid, built for marketers, and keep their formulas secret. TrustLens:

- shows exactly how every score was made;
- reads Urdu captions and **listens to Urdu reels** (with an honest limit on judging Urdu, see Module 6);
- checks **Pakistani doctor registrations (PMDC)**;
- works **inside Instagram** through the extension.

---

## 3. What the project is built with (the tech, in plain words)

Think of TrustLens like a **restaurant**:

| Restaurant part | In TrustLens | What it actually is |
|---|---|---|
| The dining room the customer sees | **Frontend** (the website) | **React** (a JavaScript library for building web pages), run with **Vite** at `localhost:5173` |
| The kitchen | **Backend** (the server) | **Python** with **FastAPI** (a framework for building web APIs), served by **Uvicorn** at `localhost:8000` |
| The waiter carrying orders | **API** | The website sends requests like "scan @nasa" and gets the answer back as JSON (structured text) |
| The pantry | **Database** | **SQLite**: one file, `backend/trustlens.db`. We talk to it through **SQLAlchemy** (a Python library, so PostgreSQL could replace it with one setting) |
| The suppliers | **Instagram data** | **RapidAPI's "Instagram Scraper Stable API"**, a paid service that returns public profile, post, caption and reel data |
| The chefs' special recipes | **AI models** | (1) **Random Forest** (scikit-learn): fake accounts. (2) **XLM-RoBERTa** (Hugging Face Transformers on PyTorch): misinformation. (3) **MTCNN + CLIP + our classifier**: AI-generated faces. (4) **Whisper** (faster-whisper): reel speech to text |
| The security guard | **Login** | Passwords hashed with **bcrypt**. Login passes are **JWT** tokens (signed, valid 7 days). Email verified with a 6-digit code sent through **Gmail**. Guessing is blocked after 5 wrong tries |
| The takeaway counter | **Browser extension** | A **Chrome extension (Manifest V3)** plus a small helper server, the **gateway** (FastAPI, port `8100`) |
| The printed bill | **PDF reports** | **ReportLab** (a Python library that writes real PDF files) |
| The menu photos | **Charts** | **Recharts** (React charts) on the Compare page; hand-drawn SVG charts in the admin console |
| The friendly waiter who explains the dish | **"Why?" in the extension** | **Google Gemini** turns the badge's result into one plain sentence, **from our results only**. It never decides a score. If Gemini is down, our own rule-based sentence is used |

**One-line answer if asked "what is your backend?"**

> "Python with the FastAPI framework, served by Uvicorn. Data is in SQLite through SQLAlchemy. The AI runs on scikit-learn (Random Forest), Hugging Face Transformers on PyTorch (XLM-RoBERTa), open_clip and facenet-pytorch (Deepfake Scanner), and faster-whisper (speech to text). All of it runs on our own machine."

**Why these choices (if asked):**

- **FastAPI + Python:** every AI library we use is Python, so the models load straight into the web server. FastAPI also writes the API documentation itself (open `http://127.0.0.1:8000/docs`).
- **React:** the most widely used frontend library; the page updates without reloading.
- **SQLite:** zero setup, one file, ideal for a demo. Switching to PostgreSQL means changing one setting (`DATABASE_URL`).
- **RapidAPI instead of Instagram's official Graph API:** the official API only gives data about accounts that log in and give permission, and it needs Meta business verification and App Review. We need to analyse **any public** account.

---

## 4. The journey of one scan: what happens in those 30 seconds

Tell this as a story in the demo: "let me show you what happens behind the scenes".

**Step 1: You type `@cristiano` and press Scan.**
The website sends one request to the backend. The backend first checks two things:

- **Your login pass (JWT):** is it real and still valid?
- **The username itself:** only letters, numbers, dots and underscores are allowed, up to 30 characters. Anything else is refused **before** any outside service is called.

**Step 2: The backend fetches the facts from Instagram (in parallel, to save time).**

- The **profile**: followers, following, posts, bio, HD profile picture, verified tick, link in bio.
- The **last 12 posts**: likes, comments and caption of each, and for reels, the link to the **audio track**.
- The **comments** on the newest post.

**Step 3: Five checks run.** Three of them run side by side in separate threads.

1. **Account authenticity:** the Random Forest looks at 16 facts about the profile and gives the chance it is fake (e.g. "3%").
2. **Engagement:** average likes plus comments, divided by followers, compared with the industry median for that size.
3. **Misinformation:** the bio, **every one of the 12 captions**, and the **speech from the 3 newest reels** are each read by XLM-RoBERTa and cross-checked against scam-pattern rules. The **riskiest** text decides this check, because one scam post is enough to matter.
4. **Credentials:** if the bio claims "Dr." or "MBBS", the name is looked up in the **PMDC** register (Pakistan) and the **US NPI** register.
5. **Profile picture:** the Deepfake Scanner finds the face and judges whether it is AI-generated. No face (e.g. a logo) means this check is skipped, never guessed.

**Step 4: The Trust Score is calculated.** Each check gives a 0–100 score. They are combined with fixed weights (section 8) into one number and a verdict.

**Step 5: The result is saved and shown.** It is saved in the database (table `scan_history`), so it appears on your Dashboard, can be disputed, and can be downloaded as a PDF. The Results page shows:

- the score and verdict;
- a one-line summary;
- the five checks;
- "What the reels actually say";
- the full breakdown.

**Where this whole journey lives in code:** one function, `analyze_username()` in `backend/scan_service.py`. **Open this file first if they ask to see "the pipeline".**

---

## 5. Every module, one by one

The scope document lists **12 modules**. Here is the honest status of each.

| # | Module | Status |
|---|---|---|
| 1 | Web Dashboard | ✅ Personal, Creator, Brand and Admin sides |
| 2 | Data Ingestion Pipeline | ✅ Done |
| 3 | Engagement Analyzer | ✅ Done (industry benchmarks) |
| 4 | Fake Follower Detection | ✅ Two methods: live Random Forest + offline graph clustering |
| 5 | Credential Extractor | ✅ Checks the PMDC and US NPI registers |
| 6 | Misinformation Classifier | ✅ XLM-RoBERTa (77%) + red-flag rules |
| 7 | Deepfake Scanner | ✅ **New:** retrained, live, 94.3% on unseen people |
| 8 | Trust Score Engine | ✅ 5 weights, kill switch, verdicts, disputes (confidence % set aside at the team's request) |
| 9 | Visual Analytics | 🟡 Comparison charts and admin charts live; per-result charts set aside |
| 10 | Influencer Comparison Engine | ✅ 2–4 accounts, table, bar + radar chart, PDF + CSV |
| 11 | Browser Extension | ✅ Instagram (no TikTok) |
| 12 | Video-to-Text (Whisper) | ✅ **New:** in website scans and in the extension |

**Overall: 11 fully done, 1 partly done: about 96% of the scope.** The supervisor's bar was 60%.

---

### Module 1 — Web Dashboard

**The story:** everything you see in the browser.

**Pages (all React):**

- **Landing** (home), **Sign up / Log in** (email verified with a 6-digit code).
- **Scan → Results:** the main product.
- **Dashboard:** your scan history, a **watchlist** (accounts re-checked daily, with an alert if the score drops 5+ points), your disputes, and CSV export.
- **Compare:** 2 to 4 accounts side by side.
- **How it works, Methodology, Extension, Settings.**

**The three account types (chosen at sign-up, changeable in Settings):**

| Type | What they get | Code |
|---|---|---|
| **Personal** | Scan, history, watchlist, compare, PDF reports | `scan_service.py`, `watchlist.py`, `insights.py` |
| **Creator** | **Creator studio** (`/creator`). Proves they own the account by putting a code in their Instagram bio. Gets an audience-authenticity report and improvement tips. Gets a **Trust Badge certificate** (PDF with a QR code) that anyone can check at `/badge/<code>` | `backend/creator.py` |
| **Brand** | **Brand tools** (`/brand`). Bulk check up to 10 accounts at once, CSV + PDF. **API keys** so their own software can call `POST /api/v1/analyze` (100 scans a day) | `backend/brand.py` |

**Admin console (the scope's Admin role):**

| Scope says the admin does… | Where in TrustLens |
|---|---|
| Platform-wide analytics | Admin → Overview (scans per day, sign-ups, verdict split) |
| User account management | Admin → Users (search, suspend / reactivate, give admin rights) |
| Review disputed scores within 48 hours | Admin → Score reports (48-hour countdown; uphold with a corrected score, or reject) |
| Model performance monitoring | Admin → Models & system (the fake-account model is **re-tested live** on its test set: 95.8%; the Deepfake Scanner's numbers and health are shown) |
| Retraining feedback | Upheld disputes export as a labelled CSV, the input for retraining |
| Audit log | Every admin action, with who, when and why |

**How disputing a score works:** the user presses **"Report this score"** on Results and writes why. It goes to the admin queue. The admin upholds or rejects it, and the user sees the decision on their Dashboard. **The original score is never overwritten**: the corrected one is stored next to it, because the difference is what we would retrain on.

**Honest parts:**

- Creator "login with Instagram" is a **bio code**, not Meta's official login (that needs Meta App Review).
- There are **no payments**, so brand tools are simply open to brand accounts.
- Subscription management (in the scope) is not built: there is no paid tier to manage.

---

### Module 2 — Data Ingestion Pipeline

**The story:** before we can judge an account, we need its facts.

**How:** calls to **RapidAPI's "Instagram Scraper Stable API"**:

1. **Profile:** followers, following, posts, bio, **HD profile picture**, verified, private, link.
2. **Last 12 posts:** likes, comments, caption and date of each, plus each reel's **audio-only track link** (no extra request needed).
3. **Comments on the newest post.**

**Smart details worth mentioning:**

- Profile and posts are fetched **at the same time** to save time.
- Every call has a **time limit** and a retry. Before this, one stalled request once hung a scan for 7 minutes.
- If Instagram's data service is **busy** ("429 Too Many Requests"), it waits 2 s, then 4 s, and tries again.
- If the **monthly request limit** is used up, the user gets a plain message ("resets in about N days"), and no more requests are wasted until then.
- A username that doesn't exist gives a clear message: "There's no public Instagram account called …".
- If the creator has **turned comments off**, zero comments are **not** treated as a bot signal.

**Code:** `backend/data_ingestion.py`

**Honest part:** the **follower-list** endpoint is blocked: RapidAPI returns "Please try again later" every time (Instagram polices follower lists very strictly). That is why the graph method (Module 4b) runs offline.

---

### Module 3 — Engagement Analyzer (rules, not AI)

**The story:** bought followers don't like or comment. An account with 1 million followers but only 200 likes per post is suspicious.

**How it works:**

1. **Engagement rate** = (average likes + average comments) ÷ followers × 100.
2. Compare it with the **industry median for that size**. Since 8 December these come from **HypeAuditor's *State of Influencer Marketing 2026*** (88.7 million Instagram accounts, page 18), which uses the same formula:

| Tier | Followers | Median engagement |
|---|---|---|
| Nano | 1K–10K (smaller accounts use this too) | 1.78% |
| Micro | 10K–50K | 0.54% |
| Mid-tier | 50K–500K | 0.43% |
| Macro | 500K–1M | 0.35% |
| Mega | over 1M | 0.33% |

3. **Ratio** = the account's rate ÷ the median. It becomes a 0–100 score on a **smooth curve** with no sudden jumps:

| Ratio | Score |
|---|---|
| 0× | 5 |
| half of normal | 35 |
| exactly normal | 65 |
| 1.5× normal | 85 |
| 2.5× normal or more | 95 |

4. **Comment authenticity:** reads the real comments. Many identical comments can mean bots or a "comment pod". But many *different* people writing one keyword ("link", "info") is a normal "comment X to get the link" campaign, so it is **not** flagged.
5. **No posts returned → "Not measured"**, left out of the score (never treated as zero engagement).

**Code:** `backend/engagement_analyzer.py` → `analyze_engagement()`, `analyze_comment_authenticity()`, `BENCHMARKS`

**Evidence:** the rate was recomputed by hand for 136 real accounts: 0 mismatches.

**Why we changed the benchmarks:** the old figures (5 / 3 / 1.5 / 0.8%) had no source, so even Nike and most news pages came out "Suspicious". With the industry medians, "Suspicious" fell from 48 to 33 of 136 real accounts. Nike, Apple and The Rock still are (0.09–0.13%, far below even the median).

---

### Module 4 — Fake Follower Detection (two methods)

**We have two different, real methods, because they answer two different questions.**

#### 4a. The live method: Random Forest (machine learning), on every scan

**The story:** we taught a computer what fake Instagram accounts look like by showing it hundreds of labelled examples. Now it looks at a new account and says how likely it is to be fake.

**What a Random Forest is (simple version):** imagine **200 people each making a checklist** ("no profile picture? very few posts? follows 3,000 but only 20 follow back?"). Each one votes "fake" or "genuine", and the **majority wins**. Each "person" is a decision tree trained on a slightly different sample, so together they are more reliable than any one.

**The dataset:**

- "Instagram fake spammer genuine accounts", public on Kaggle: https://www.kaggle.com/datasets/free4ever1/instagram-fake-spammer-genuine-accounts
- **696 accounts**, split by the dataset's authors: **576 training** (288 fake, 288 genuine) and **120 testing** (60 fake, 60 genuine). Labelled by hand.
- In the repo: `backend/archive/fake_follower_detection_ali/goyal-dataset/train.csv` and `test.csv`

**The 16 features:** 11 from the dataset, plus 5 we calculate.

- **From the dataset:** profile pic, digits in username, full-name words, digits in full name, name = username, bio length, external URL, private, posts, followers, following.
- **We calculate:** follower/following ratio, posts per follower, has a bio, an engagement signal, and whether the username looks auto-generated.

**Result on 120 accounts it never saw: 95.8%** (115 correct). Only 3 genuine accounts were wrongly called fake, and 2 fakes were missed.

**On 185 real Instagram accounts:**

- It flagged **0 of 115** accounts with 1,000+ followers.
- The 51 it flagged all have under 1,000 followers (33 have 0 posts). These were wrong or empty handles, so flagging them is correct.

**The bug story (tell it; it shows honesty):**
> "An earlier version claimed 99.3%. When we tested it properly, it said 'genuine' for **every** account. The original training scaled the numbers, but the saved model was fed unscaled numbers. We retrained it on a dataset in our repository, with a proper held-out test set. The honest result is 95.8%, and anyone can reproduce it."

**Important wording:** it judges **the account itself**, not its followers. That's why the site says **"Account authenticity"** / **"fake-account likelihood"**.

**Honest limit:** a brand-new genuine account with very few posts can look fake.

#### 4b. The scope's method: graph theory + Manhattan distance (offline)

**The story:** bot farms make hundreds of accounts **with the same script**, so they look almost identical. Real people are all different. On a map, bots pile up in tight clumps.

**Step by step:**

1. **Measure how different every pair of accounts is** with **Manhattan distance**: add up the difference on each feature, like walking city blocks (3 east + 4 north = 7). *Why not normal (Euclidean) distance?* It squares differences, so one huge number (follower count) would drown out the rest. It is also what the scope specifies.
2. **Draw a graph:** each account is a dot. Two dots are joined if they are among the closest 1% of all pairs.
3. **Find the groups** with **Louvain community detection**. *Why not k-means?* k-means must be told how many groups exist. Louvain finds that out itself.
4. **Flag bot clusters:** groups of 5+ accounts with the "mass-produced" fingerprint.

**Dataset:** `master_dataset.csv`, **1,890 accounts** (1,342 genuine, 548 fake), from the Kaggle dataset above plus **InstaFake** (Akyon & Kalfaoglu): https://github.com/fcakyon/instafake-dataset

| Measure | Result | In plain words |
|---|---|---|
| Precision | **94.7%** | When it says "bot farm", it's right 95% of the time |
| Recall | 38.9% | It finds about 4 in 10 fakes (only those that come in batches) |
| Accuracy | 81.6% | Overall correct calls |

**Why recall is low:** "A lone fake has no twins to cluster with. That's why we keep **both** methods: the Random Forest catches lone fakes; the graph catches coordinated farms."

**The picture:** `backend/fake_follower_graph/follower_network.png` (also on the Methodology page). Bot farms are dense red knots.

**Code:** `backend/fake_follower_graph/graph_cluster.py` → `cluster_accounts()`; run with `run_analysis.py`.

---

### Module 5 — Credential Extractor (rules + official registers)

**The story:** anyone can write "Dr." in their bio. We check whether a registered doctor has that name.

1. **Find claims** with patterns: MBBS, MD, "Dr.", PhD, CFA, CPA, Registered Dietitian, and so on. Short ones only count in the right form, so "Mall **Rd**" isn't "Registered Dietitian" and "**Md.** Usman" isn't a doctor.
2. **Doctor claims are checked** in two official, free registers: **PMDC** (the same search pmdc.pk offers the public) and the **US NPI Registry**.
3. **Score:**

| Result | Score |
|---|---|
| Found, active licence | 90 |
| Found, but several doctors share the name | 75 |
| Found, licence inactive | 30 |
| Not found in either register | 15 |

4. **Other claims** (PhD, CFA…) have no free public register, so they are **shown but not scored**.

**Code:** `backend/credential_extractor.py` → `calculate_credential_confidence()`, `verify_medical_claim()`

**Honest limit:** a match proves *a* registered doctor has the name, not that this account is that person.

---

### Module 6 — Misinformation Classifier (AI + rules = "hybrid")

**The model: XLM-RoBERTa (base).** A model from Facebook AI that has already read text in **100 languages**, including Urdu. We **fine-tuned** it: we trained it further on our own labelled examples. Think of a student who knows 100 languages, trained to be a fact-checker.

**Why not GPT?** It's paid and closed, we can't train it on our data, and every scan would send users' data outside. XLM-RoBERTa runs free on our machine and reads Urdu.

**6 classes:** credible, health misinformation, political propaganda, financial scam, sensational clickbait, Urdu misinformation.

**Dataset:** `backend/misinfo_classifier/data/unified_dataset.csv`, **46,392 rows** from 5 public datasets (CoAID, LIAR, SMS Spam, FakeNewsNet, UrduFake; see section 9).

**Training:** Google Colab (free T4 GPU), 4 epochs, learning rate 2e-5, batch 16, up to 384 tokens, split 80 / 10 / 10. Rare classes were given more weight. Script: `backend/misinfo_classifier/scripts/train_model.py`.

**Result on 4,640 test texts it never saw: 77.3%.**

| Class | Precision (right when it says this) | Recall (how many it found) |
|---|---|---|
| credible | 94% | 74% |
| health misinformation | 89% | 94% |
| political propaganda | 49% | 93% |
| financial scam | 92% | 95% |
| sensational clickbait | 60% | 77% |
| Urdu misinformation | 44% | 100% |

**The hybrid ("AI checked by rules"). Say it this way:**

- **"Scam", "health" and "Urdu misinformation" labels need proof.** They count only when a concrete red flag backs them: guaranteed returns, "cures diabetes", "you have won a prize", a disguised link. *Why?* The scam class learned from SMS adverts that any promotion is a scam ("use my code for 10% off"). The health class learned from COVID news that **any news** is health misinformation (Al Jazeera, Reuters, even Ronaldo's "@WHOOP, now available in Arabic").
- **A hard red flag always counts**, even if the AI said "credible".
- **Other labels count by how often they were right** on the test set (political propaganda counts 49%).
- **Texts under 5 real words** ("#BiggBoss20") aren't judged by the AI alone.
- **Short links (bit.ly)** are a red flag only next to money talk ("earn daily profit: bit.ly/…"). Brands use them in normal ads (a Jubilee insurance ad on Irfan Junejo's account). **Telegram / WhatsApp group invites** always count: the one real scam among our 1,534 collected captions was a Telegram "get wealthy" invite.
- **12 kinds of red flags**, as rules in `backend/red_flags.py`.

**Real-world evidence (1,534 real bios and captions, 150 accounts, every risky one read by hand):**

- Texts scored risky: **34 → 7**.
- Both genuinely suspicious captions are still caught ("the NEXT MIRACLE DRUG", a "get wealthy on this telegram link" post).

**The cost, said honestly:** on the old test set the hybrid now misses 24.6% of misinformation (was 16.8%), mostly formal COVID claims with no scam wording. We chose this trade on real-world evidence: every AI-only health flag on real accounts was a false alarm.

**The Urdu finding (found in the 12 December live test; say it honestly if asked about Urdu):**

- On the held-out test set, the model gave the "Urdu misinformation" label to **all 90 Urdu texts**: the 40 fake ones *and* the 50 genuine ones. It learned to spot the **Urdu script**, not misinformation. That is exactly why that class's precision was 44% (40 right out of 90).
- Live, it flagged 15 of 16 ordinary Urdu captions: BBC Urdu news, Babar Azam's caption about the flag, an HBL bank ad.
- **So that label now only counts with a red flag**, like "scam" and "health". Babar Azam went from 83.6 to **98.2**, BBC Urdu from 67.9 to **83.7**.
- **Honest cost:** Urdu fake *news* (without scam wording) is no longer caught by the AI alone. But the old rule only "caught" it by flagging every Urdu text. Scam wording in Urdu posts ("guaranteed returns", "invest", Roman Urdu "kamao") is still caught by the rules.
- **What to say:** "Our model reads Urdu, but our own test showed it cannot tell Urdu fake news from real Urdu news, so we don't let that label lower anyone's score on its own. Fixing it needs a better Urdu dataset; that's future work."

**Live example to quote:** "This one root cures diabetes. Doctors hate this trick." The AI said *political propaganda*, but the rule caught the health claim, so it was still flagged.

**What it reads:** the bio, all 12 captions, and the speech from 3 reels. The riskiest decides.

**Code:** `misinfo_classifier/api/model_loader.py` (runs the AI), `misinfo_assessment.py` (AI + rules), `red_flags.py` (rules).

---

### Module 7 — Deepfake Scanner (NEW: built, retrained, live)

**The story:** scammers often use a face that **doesn't exist**, made by AI (StyleGAN, Stable Diffusion), so nobody can trace them. We check the profile picture.

**The pipeline, in 5 steps (learn this order):**

1. **Download the HD profile picture** (320 px, not the tiny 150 px one) straight from Instagram's image server. This costs no RapidAPI request.
2. **MTCNN finds the face.** If there is no face (a logo, a landscape), the check is **skipped**, not guessed. Faces under 48 px are too small to judge.
3. **Crop the face** with a 35% margin around it.
4. **CLIP ViT-L/14** (OpenAI's model, used **frozen**, not changed) turns the face into 768 numbers that describe it.
5. **Our classifier** (a small neural network, an MLP with 512 hidden units, **trained by us**) reads those numbers and gives the **chance the face is AI-generated**.

If it is less than 60% sure either way, it says "unsure" and the check is left out of the score.

**What is pretrained and what is ours (they will ask; be exact):**

| Part | Who made it | Changed by us? |
|---|---|---|
| MTCNN face finder | Zhang et al. 2016 (via `facenet-pytorch`) | No, used as-is |
| CLIP ViT-L/14 | OpenAI 2021 (via `open_clip`) | No, frozen |
| The classifier on top | **Us** | **Trained by us** on ~39,000 faces |

*Why this design?* A 2023 study (Ojha et al., CVPR) showed that a frozen CLIP plus a small trained classifier spots AI images from generators it never saw much better than training a whole network from scratch.

**Ali's part and why we retrained (tell it honestly):**
> "Our teammate Ali designed this in August. His model reported 94%, but it was trained on **whole images** while the live code **cropped the face first**, so his 94% never described the pipeline that actually ran. We rebuilt the training so every image goes through the **exact same steps as the live website**, and retrained it. We checked: on 240 test images, training code and website code gave the same face detection 240/240 times and the same verdict 169/170 times."

**Training data (39,395 faces):**

- **Real:** FFHQ (Flickr faces, via the *140k Real and Fake Faces* dataset) and IMDB-WIKI celebrity photos (via *DeepFakeFace*).
- **AI:** StyleGAN, Stable Diffusion v1.5, SD inpainting, InsightFace face-swap.
- **Split by person:** the same person's real photo and fakes are always on the same side, so the test never contains a face it has "met".
- Trained on our laptop's GPU (RTX 4050).

**Results on 8,162 held-out faces of people never seen in training:**

| Picture size | Accuracy | Real photos called AI | AI faces missed |
|---|---|---|---|
| Original | 96.0% | 3.6% | 4.3% |
| **320 px (Instagram HD)** | **94.3%** | 5.5% | 5.9% |
| 160 px | 89.9% | 11.0% | 9.6% |

At 320 px: precision 97.2%, recall 94.1%. Real Instagram check: Messi, Ronaldo, garyvee and Mahira Khan came out real; NatGeo's logo was skipped as "no face".

**Weight in the score:** 10 (from the scope). An AI face lowers the score through this weight.

**Kill switch: built but OFF, on purpose.** The scope suggests capping the score when the picture is AI. Our rule: a kill switch may wrongly hit at most 1% of real people. Even at the strictest setting, it would wrongly cap 1.6–2.4% of real photos. So we left it off. A future model that meets the rule turns it on with no code change.

**Code:** `backend/deepfake_detector.py` → `analyze_profile_picture()`, `analyze_image()`. Model weights: `backend/deepfake_model/large/deepfake_probe.npz` (plain numbers, not a pickle file). Numbers: `deepfake_meta.json`. Test any picture offline: `check_picture.py`.

**Honest limits:**

- Newer generators (Midjourney, Flux, DALL-E 3) and beauty filters were not in training.
- A **stolen real photo** looks real (catching that needs a reverse image search).
- **Heavily retouched studio photos can look AI-made.** Live example: Wasim Akram's real, professionally retouched portrait came back 99.8% "AI-like". That is the 5.5% false-alarm rate in action. It's why the screen now says "looks AI-generated **or heavily retouched**", why it only counts 10%, and why the kill switch is off. He still scores 73.4 Trusted.
- Only the profile picture is checked, not post images.

---

### Module 8 — Trust Score Engine (our own formula, not AI)

Fully explained in section 8. **In short:**

- Five check scores, weights 25 / 20 / 25 / 10 / 10 from the scope.
- They are re-balanced to add up to 100% over the checks that actually ran.
- 85%+ fake account → capped at 15.
- **70+ Trusted · 40–69 Moderate Risk · below 40 High Risk.**

**Code:** `backend/trust_score.py` → `calculate_trust_score()`, `verdict_for()`

**Honest part:** the scope's ethics section asks for a **confidence %** and a "Requires further review" label (35–55). We built both, and the team decided to take them out. They are archived in `backend/archive/charts_and_confidence/`.

---

### Module 9 — Visual Analytics (partly)

**Live:**

- **Compare page:** a bar chart of Trust Scores and a **radar chart** of the checks, each with a "View as table" button.
- **Admin console:** scans per day, sign-ups per day, verdict split.
- **Methodology page:** the bot-network picture.

**Set aside (team decision):** extra charts on each Results page (likes per post, follower timeline). They are archived and ready to restore. **Never say they are live.**

---

### Module 10 — Influencer Comparison Engine

Compare **2 to 4 accounts**. The table has every metric the scope asks for:

- Trust Score and verdict
- bot %
- misinformation flags
- engagement authenticity
- comment authenticity
- credential confidence
- profile picture
- reel speech

The best value in each row is marked. There are **bar + radar charts**, a **PDF report** and a **CSV export**.

**Code:** `frontend/src/pages/Comparison.jsx`, `frontend/src/components/charts/ComparisonCharts.jsx`, PDF in `backend/reports.py` → `comparison_pdf()`

---

### Module 11 — Browser Extension

**The story:** you don't want to leave Instagram to check someone. The extension puts a small trust badge on the reel you're watching. Press **"Scan this reel"**.

**How it works:**

- The extension reads the reel's data **from Instagram's own page** (caption, likes, audio): free and fast.
- The **gateway** (port 8100) fetches the poster's account and runs **the same models as the website**. It asks the website's backend, so there is **one copy of each model** and the two can never disagree.
- It **listens to the audio** with Whisper and checks the speech too.
- The badge shows the same five-part breakdown as the website.
- **"Why?"** gives a one-sentence explanation (Gemini, with a rule-based fallback).

**Honest rules we kept:**

- If the audio wasn't heard, or the **account couldn't be checked**, the badge is grey ("not fully checked") and never a falsely reassuring green.
- An unclear Urdu transcript is labelled "rough, read for the gist".

**Quota care (fixed 9 December):** it only spends Instagram-data requests when you press Scan (about 2 per new creator), never just for scrolling past.

**Built by:** Ali Ahmad (original); rewired by us to the project's own models. **Limit:** Instagram only, no TikTok.

**Code:** `backend/browser_extension/extension/` (Chrome part) and `backend/browser_extension/gateway/` (helper server)

---

### Module 12 — Video-to-Text Transcriber (NEW in the website)

**The story:** scams are often **spoken**, not written. We turn speech into text, then check the text like a caption.

**How:**

- **faster-whisper** (a faster version of OpenAI's **Whisper**), "base" model, on the laptop's CPU.
- Each website scan listens to the **first 45 seconds of the 3 newest reels**. It downloads only the small **audio track**.
- The scan waits at most **45 seconds** for reels. Anything unfinished says "not listened to", never "clean".
- **Music and unclear speech:** shown, but **not scored**.
- **Urdu:** Whisper often mislabels Urdu as Hindi. Our rules (ported from Ali's transcriber) write it in Urdu script.
- **Only English and Urdu speech can count**, because the classifier was only trained on those. Portuguese reels (Neymar) are shown but not scored.
- **Urdu speech labelled "Urdu misinformation" only counts with a red flag.** On ordinary Urdu reels the model said "misinformation" 99% of the time, a false alarm.

**Measured:** @garyvee scan with 3 reels heard correctly: 26 s.

**Code:** `backend/video_transcriber.py` → `transcribe_reel()`; `backend/urdu_language.py`; in the scan: `scan_service.py` → `_listen_to_reels()`. Extension: `gateway/reel_audio.py`.

**Honest limits:** the "base" model (not the scope's large-v3, which is too slow on a CPU laptop); no reading of on-screen text; Urdu transcripts are rough.

---

## 6. Where each AI model lives: open the file (NEW)

Last time, the panel asked students to **open the file where the AI models are**. Here is the map. All paths start from the project folder in VS Code. **Tip:** press `Ctrl+P` and type the file name to open it instantly. Press `Ctrl+Shift+O` inside a file to jump to a function.

### The four AI models

| Model | What it does | The trained model file | Code that USES it (open this) | Code that TRAINED it |
|---|---|---|---|---|
| **Random Forest** | Is the account fake? | `backend/fake_follower_model.pkl` | `backend/fake_follower.py` → `analyze_fake_followers()`, `build_features()`, `FEATURE_NAMES` (the 16 features) | `backend/train_fake_follower.py` |
| **XLM-RoBERTa** | Is the text misinformation? | `backend/misinfo_classifier/api/model/` (`model.safetensors`, 1.1 GB, not on GitHub) | `backend/misinfo_classifier/api/model_loader.py` → `classify_text()`, `LABEL_NAMES` (the 6 classes) | `backend/misinfo_classifier/scripts/train_model.py` (+ `prepare_data.py`) |
| **Deepfake Scanner** (MTCNN + CLIP + our MLP) | Is the face AI-made? | `backend/deepfake_model/large/deepfake_probe.npz` + `deepfake_meta.json` | `backend/deepfake_detector.py` → `analyze_profile_picture()`, `analyze_image()`, `_load_clip_visual()` | Outside the repo (`D:/trustlens_ml/scripts/encode.py`, `train.py`), because the 6 GB of training pictures can't go on GitHub. Explained in `backend/deepfake_model/README.md` |
| **Whisper** (pretrained, used as-is) | Speech → text | Downloaded once to `backend/browser_extension/gateway/models/` | `backend/video_transcriber.py` → `transcribe_reel()`; `backend/urdu_language.py` | Not trained by us (OpenAI's model) |

### The rule-based parts (say "rules we wrote", never "AI")

| Part | File → main function |
|---|---|
| Red-flag scam rules (12 types) | `backend/red_flags.py` → `detect_red_flags()`, `FLAG_SEVERITY` |
| AI + rules combined | `backend/misinfo_assessment.py` → `assess_text()`, `NEEDS_RED_FLAG`, `LABEL_PRECISION` |
| Engagement | `backend/engagement_analyzer.py` → `analyze_engagement()`, `BENCHMARKS` |
| Credentials | `backend/credential_extractor.py` → `calculate_credential_confidence()` |
| Trust Score | `backend/trust_score.py` → `calculate_trust_score()`, `BASE_WEIGHTS`, `verdict_for()` |
| Graph clustering | `backend/fake_follower_graph/graph_cluster.py` → `cluster_accounts()` |

### The glue (how it all connects)

| What | File |
|---|---|
| The whole scan pipeline | `backend/scan_service.py` → `analyze_username()` (fetch → 5 checks → score), `save_scan()` (to the database) |
| Every web address (endpoint) and model loading at start-up | `backend/main.py` |
| Instagram data | `backend/data_ingestion.py` |
| Login, passwords, tokens, brute-force limit | `backend/auth.py` |
| Database tables | `backend/database.py` |
| Admin console API | `backend/admin.py` |
| PDF reports | `backend/reports.py` |
| Website ↔ backend calls | `frontend/src/api/trustlens.js` |
| Results page | `frontend/src/pages/Results.jsx` |

### Proof every number is real

`backend/evaluation/REPORT.md` holds the re-test of every model with evidence. Re-run it with:

```
cd backend
.\venv\Scripts\python.exe evaluate_models.py
```

**What to say when you open a model file:**
> "This is where the model is loaded once when the server starts, and this function is what the scan calls. The model file itself is here; the training script is here, so anyone can retrain it and get the same number."

---

## 7. Security: what is protected, and how to prove it on the database (NEW)

Last time, the panel **typed inputs** and then **looked in the database** to see what was stored. Be ready for exactly that.

### What is protected, in plain words

| Threat | What a hacker tries | How TrustLens stops it | Where in code |
|---|---|---|---|
| **Stolen passwords** | Read the database to get passwords | Passwords are stored only as **bcrypt hashes** (`$2b$12$…`). A hash can't be turned back into the password. Each has a random "salt", so two people with the same password get different hashes | `auth.py` → `hash_password()` |
| **Password guessing (brute force)** | Try thousands of passwords | **5 wrong tries on one email → blocked for 15 minutes** ("Too many wrong attempts…") | `auth.py` → `AttemptLimiter`; `main.py` → `/login` |
| **Code guessing** | Try all 1,000,000 six-digit email codes | The code expires in **10 minutes**, works **once**, and **5 wrong codes cancel it** | `main.py` → `/verify-email` |
| **Weak passwords** | "12345678" | At least 8 characters, with a letter **and** a number; max 72 bytes (bcrypt's limit, so it never crashes) | `auth.py` → `password_strength_error()` |
| **Fake email accounts** | Sign up with a made-up email | The account can't log in until the emailed code is entered | `main.py` → `/signup` |
| **SQL injection** | Type `Robert'); DROP TABLE users;--` in a form | **SQLAlchemy sends every value separately from the SQL command** (parameterised queries), so it is stored as plain text, never run | `database.py` (all queries go through SQLAlchemy) |
| **Script injection (XSS)** | Type `<script>alert('hacked')</script>` as a name | Stored as text; **React shows text, never runs it as HTML** | Frontend (React) |
| **Bad scan input** | `nasa' OR '1'='1`, `../../etc/passwd`, a 300-character name | Refused **on the server** before any outside call: usernames may only contain letters, numbers, dots and underscores (1–30) | `scan_service.py` → `VALID_USERNAME`, `parse_scan_input()` |
| **Oversized input** | A 5,000-character name | Names over 100 characters and emails over 254 are refused | `main.py` → `/signup` |
| **Forged login pass** | Make a fake token, or an unsigned "alg: none" token | Tokens are **signed with a secret key** (HS256); any change breaks the signature. "alg: none" is refused | `auth.py` → `_decode_token()` |
| **Old token after an account is deleted** | Reuse a deleted account's token on a new account with the same id | The token's issue time is checked against the account's creation time | `auth.py` → `_token_predates()` |
| **Normal user reaching admin** | Type `/admin` in the address bar, or call the admin API directly | Every admin endpoint checks the role **on the server** (`require_admin`). Hiding the button is only cosmetic. Result: **403 Forbidden** | `auth.py` → `require_admin()` |
| **Making yourself admin** | Find a "become admin" button | There is none. The first admin is made only from the command line: `make_admin.py` | `backend/make_admin.py` |
| **A suspended user with a valid token** | Keep using a 7-day token | Suspension is checked on **every request**, so it works immediately | `auth.py` → `get_current_user()` |
| **Admin abuse** | An admin decides their own dispute, or locks themselves out | Not allowed: a second admin must decide. Every admin action is in the **audit log** | `admin.py` |
| **Leaked API keys** | Read brand API keys from the database | Only a **SHA-256 hash** is stored. The key is shown once; 100 scans a day per brand | `brand.py` → `_hash()` |
| **Leaked secrets** | Find keys on GitHub | All secrets (RapidAPI key, JWT secret, Gmail password) are in `.env`, which is **never uploaded** (`.gitignore`). The admin page only shows whether each is set, never its value | `.gitignore`, `admin.py` |
| **Extension tricks** | Feed the gateway a malicious video link | Page data is treated as untrusted. Video links must be https on Instagram's own servers, so it can't be used to reach other machines (SSRF) | `gateway/main.py` |

### Our own attack test (20 out of 20 passed, 9 December)

We ran an attacker-style test against the real backend on a throwaway copy of the database:

- SQL injection in the sign-up name → stored as plain text; the users table is still there ✅
- SQL injection in login (`' OR '1'='1' --`) → refused (401) ✅
- Script tag as a name → stored as harmless text ✅
- 5,000-character name and 300-character email → refused ✅
- Empty or garbage request body → a clean error, no crash ✅
- No token, a random token, an "alg: none" token, a token signed with a guessed secret → all refused (401) ✅
- 4 kinds of bad scan input → all refused as "invalid" ✅
- Wrong email codes → refused; 5 wrong → the code is cancelled ✅
- Normal user → admin pages → refused (403) ✅
- Password in the database → a bcrypt hash, not the password ✅

### Live demo: "show me it reached the database"

We wrote `show_db.py` for this. It opens the database **read-only**, so it can never change or delete anything.

**Step by step (in a VS Code terminal):**

```
cd backend
.\venv\Scripts\python.exe show_db.py
```

This shows the newest 5 rows of users, scans, disputes and the audit log. Other options:

```
.\venv\Scripts\python.exe show_db.py users 10         # newest 10 users
.\venv\Scripts\python.exe show_db.py scan_history 10  # newest 10 scans
.\venv\Scripts\python.exe show_db.py tables           # every table and its row count
```

**Demo script (practise once):**

1. On the website, sign up with the name `Robert'); DROP TABLE users;--`.
2. Run `show_db.py users 3`. Point at it: "The name is stored exactly as typed, as text. The users table still exists. The password column shows `$2b$12$…`, a bcrypt hash, never the password."
3. Run a scan, then `show_db.py scan_history 3`: "Here's the scan we just ran: username, score, verdict, which user ran it, and the time."
4. Dispute the score, then `show_db.py appeals 3`. As admin, uphold it, then `show_db.py audit_log 3`: "Every admin action is recorded."
5. Type `nasa' OR '1'='1` in the scan box: "Refused before it ever reaches Instagram or the database."

**Note:** `show_db.py` shows only the first 12 characters of a password hash. That is enough to prove it is a bcrypt hash.

### Honest security gaps (say them if asked)

- **HTTPS:** the demo runs on our laptop (`localhost`). A real deployment would put HTTPS in front.
- **CORS is open (`*`)** for the local demo; in deployment it would allow only our own website's address.
- **The guessing limit is kept in memory**, so a backend restart clears it. With several servers it would move to a shared store such as Redis.
- **Email verification is not 2FA.** We verify the email once, at sign-up. Never call it 2FA.

---

## 8. How the Trust Score is calculated, and why those weights

### The formula (like a school report card)

Each check gets a mark out of 100, and each has a **weight**. The weights come from our scope document:

| Check | Weight | Score out of 100 |
|---|---|---|
| Account authenticity | 25 | 100 − fake-account % |
| Engagement | 20 | the smooth curve from Module 3 |
| Misinformation | 25 | based on the riskiest text (bio, captions, reel speech) |
| Credentials | 10 | the register result from Module 5 |
| Profile picture | 10 | 100 − chance the face is AI |

**If a check has nothing to check, it is left out and the others are re-balanced to 100%.** It never gets a made-up "neutral" number. Examples:

- **All five apply:** 27.8% / 22.2% / 27.8% / 11.1% / 11.1%.
- **No credential claim, but there is a face** (most people): 25 + 20 + 25 + 10 = 80, so **31.25% / 25% / 31.25% / 12.5%**.
- **No credential, no face** (e.g. a logo): 35.7% / 28.6% / 35.7%.

**Worked example (a real saved scan, @cristiano, scan #65):**

| Check | Score | × Weight | = |
|---|---|---|---|
| Account | 97 | 31.25% | 30.3 |
| Engagement | 71.5 | 25% | 17.9 |
| Misinformation | 94 | 31.25% | 29.4 |
| Profile picture | 100 | 12.5% | 12.5 |
| **Total** | | | **90.1 → Trusted** |

(No credential is claimed, so that weight was shared out.)

**Kill switch:** if the account is **85% or more likely fake**, the score is capped at **15**. A fake account can't be trusted, however clean its captions. (The profile-picture kill switch exists but is **off**; see Module 7.)

**Verdict:** 70+ Trusted · 40–69 Moderate Risk · below 40 High Risk.

### "Why these weights? Is there a standard?" (expect it)

> "There is **no official standard**. Instagram publishes none, and tools like HypeAuditor keep their formulas secret; tools that publish weights all use different ones. So we followed the recognised **method** for building a combined score: the **OECD/JRC Handbook on Constructing Composite Indicators** (2008):
> 1. Put each indicator on the same scale: our 0–100.
> 2. Choose weights by expert judgement: ours are from the supervisor-approved scope document.
> 3. Combine them with a weighted average.
> 4. Handle missing data: we re-balance.
> 5. Test sensitivity: we did."

**Sensitivity test (33 real saved scans):**

| If we change the weights to… | Verdicts that changed |
|---|---|
| All checks weighted equally | **0 of 33** |
| Any one weight 50% higher or lower | 0 to 4 of 33 |
| 500 random weight sets | 5.7%, all scores right next to a boundary |

> "So the verdicts come from the evidence, not from the exact weights."

**Honest note:** that test was run before the profile picture was added (4 checks). The picture weighs only 10, so it can't change the conclusion much, but say it was run on 4 checks if asked.

---

## 9. All datasets and research papers (with links)

### Datasets actually used

| Dataset | Module | Size | Link |
|---|---|---|---|
| Instagram fake spammer genuine accounts (Kaggle) | 4a + 4b | 696 accounts (576 train + 120 test) | https://www.kaggle.com/datasets/free4ever1/instagram-fake-spammer-genuine-accounts |
| InstaFake (Akyon & Kalfaoglu) | 4b | 1,194 accounts used | https://github.com/fcakyon/instafake-dataset |
| Combined `master_dataset.csv` | 4b | 1,890 accounts | built from the two above |
| CoAID | 6 health | 5,882 rows | https://github.com/cuilimeng/CoAID |
| LIAR | 6 political | 12,765 rows | https://www.cs.ucsb.edu/~william/data/liar_dataset.zip |
| SMS Spam Collection (UCI) | 6 financial scam (stand-in) | 5,127 rows | https://archive.ics.uci.edu/dataset/228/sms+spam+collection |
| FakeNewsNet (headlines) | 6 clickbait | 21,724 rows | https://github.com/KaiDMML/FakeNewsNet |
| UrduFake "Bend the Truth" | 6 Urdu | 894 rows | https://github.com/MaazAmjad/Datasets-for-Urdu-news |
| Combined `unified_dataset.csv` | 6 | **46,392 rows**, 6 classes | built from the five above |
| **140k Real and Fake Faces** (FFHQ real + StyleGAN fake) | **7** | part of 39,395 training faces | https://www.kaggle.com/datasets/xhlulu/140k-real-and-fake-faces |
| **DeepFakeFace** (IMDB-WIKI real + Stable Diffusion, inpainting, face-swap fakes) | **7** | part of 39,395 training faces | https://huggingface.co/datasets/OpenRL/DeepFakeFace |
| **HypeAuditor State of Influencer Marketing 2026** (report, not training data) | **3** benchmarks | 88.7M Instagram accounts, p.18 | hypeauditor.com (our copy: `D:/trustlens_ml/sources/`) |
| Our own collection of 185 real accounts | Real-world evaluation | profiles + 12 posts + comments | `backend/datasets/instagram_samples/` (not on GitHub) |

**Named in the scope but not used (say why):**

- **Cresci-2017, TwiBot-22:** Twitter datasets; we analyse Instagram.
- **FaceForensics++:** video face-swap of real people. Our risk is **AI-generated** profile photos, so we used StyleGAN / Stable Diffusion data, which matches it better.

### Research papers

| Paper | Used for | Link |
|---|---|---|
| Javed, Jhanjhi et al., *Identification of Spambots and Fake Followers… Interpretable AI-Based ML*, IEEE Access 2025 | 4 (scope ref.) | https://ieeexplore.ieee.org/document/10929025/ |
| *Detecting Influencer Authenticity… using ML and NLP*, IJCSE | Overall idea (scope ref.) | https://www.ijcscjournal.org/detecting-influencer-authenticity-social-media/ |
| Akyon & Kalfaoglu, *Instagram Fake and Automated Account Detection*, 2019 | 4 dataset | https://arxiv.org/abs/1910.03090 |
| Breiman, *Random Forests*, 2001 | 4a | https://doi.org/10.1023/A:1010933404324 |
| Blondel et al., *Fast unfolding of communities* (Louvain), 2008 | 4b | https://arxiv.org/abs/0803.0476 |
| Conneau et al., *XLM-RoBERTa*, ACL 2020 | 6 | https://arxiv.org/abs/1911.02116 |
| Cui & Lee, *CoAID*, 2020 | 6 data | https://arxiv.org/abs/2006.00885 |
| Wang, *"Liar, Liar Pants on Fire"*, ACL 2017 | 6 data | https://arxiv.org/abs/1705.00648 |
| Shu et al., *FakeNewsNet*, 2020 (scope ref.) | 6 data | https://arxiv.org/abs/1809.01286 |
| Amjad et al., *"Bend the Truth"* (Urdu), 2020 | 6 data | https://doi.org/10.3233/JIFS-179905 |
| **Radford et al., *CLIP: Learning Transferable Visual Models From Natural Language Supervision*, 2021** | **7** (the frozen image model) | https://arxiv.org/abs/2103.00020 |
| **Zhang et al., *MTCNN: Joint Face Detection and Alignment*, 2016** | **7** (face finder) | https://arxiv.org/abs/1604.02878 |
| **Ojha et al., *Towards Universal Fake Image Detectors*, CVPR 2023** | **7** (why frozen CLIP + small classifier) | https://arxiv.org/abs/2302.10174 |
| **Karras et al., *StyleGAN*, 2019** | **7** (fake faces in the data) | https://arxiv.org/abs/1812.04948 |
| **Song et al., *DeepFakeFace* (robustness with diffusion models), 2023** | **7** data | https://arxiv.org/abs/2309.02218 |
| Rössler et al., *FaceForensics++*, ICCV 2019 (scope ref.) | 7 background | https://arxiv.org/abs/1901.08971 |
| Radford et al., *Whisper*, 2022 (scope ref.) | 12 | https://arxiv.org/abs/2212.04356 |
| OECD/JRC, *Handbook on Constructing Composite Indicators*, 2008 | 8 | https://publications.jrc.ec.europa.eu/repository/handle/JRC47008 |

**Official services:**

- PMDC doctor search: https://www.pmdc.pk
- US NPI Registry: https://npiregistry.cms.hhs.gov/api-page
- RapidAPI Instagram Scraper Stable API

---

## 10. The demo: what to show, in what order, what to say

**About 12–14 minutes.** Practise once.

| # | Show | Say (short) | Time |
|---|---|---|---|
| 1 | **Landing page** | The 60-second story | 1 min |
| 2 | Log in, **Scan** `cristiano`, `garyvee`, `mahirahkhan` or `babarazam` | "Live Instagram data, fetched right now" | 30 s |
| 3 | **Results top:** verdict, score, one-line summary | "One number and one plain sentence" | 1 min |
| 4 | **The five checks**, the **profile picture** card, and **"What the reels actually say"** | "It checked his picture for an AI face, and it listened to his last 3 reels" | 1.5 min |
| 5 | **Show the breakdown** | "Every score and every weight; nothing hidden" | 1 min |
| 6 | **Download PDF**, **Watch this account** → Dashboard | "A real report; watched accounts are re-checked daily" | 1 min |
| 7 | **Compare** 3 accounts: table, bar + radar chart | "Side by side" | 1 min |
| 8 | **Open the code**: `scan_service.py` → `analyze_username()`, then `deepfake_detector.py` | "Here is the pipeline; here is where the deepfake model is loaded and used" | 1.5 min |
| 9 | **Security:** sign up with a SQL-injection name, then `show_db.py users 3` | "Stored as text, table intact, password is a bcrypt hash" | 1.5 min |
| 10 | **Extension:** open a reel, **Scan this reel** | "The same models, inside Instagram, listening to the audio" | 2 min |
| 11 | **Admin:** Models & system (live 95.8%), Score reports, Audit log | "The model is re-tested live; disputes reviewed within 48 hours" | 1 min |
| 12 | Creator studio or Brand tools (if time) | "Creators prove ownership and get a checkable badge; brands get bulk checks and an API" | 1 min |
| 13 | Close | "Four AI models, honest rules around them, every score explained" | 30 s |

**Wow points to say out loud:**

- "It reads and **listens to Urdu**."
- "It checks the **PMDC** register for fake doctors."
- "It spots **AI-generated faces**, and we retrained it so its accuracy describes the pipeline that actually runs."
- "We **caught our own models being wrong** twice (the fake-account model saying 'genuine' for everyone; the health class flagging news) and fixed both with evidence."
- "When our AI mislabelled 'this root cures diabetes' as political, our **rules still caught it**."

**If something goes wrong (stay calm):**

- **"monthly request limit is used up":** the RapidAPI plan is out of requests. Open a scan you already ran from the **Dashboard** (opens instantly, no internet needed). Say: "This is the data provider's monthly limit; our code tells the user plainly instead of failing silently."
- **A scan is slow:** big accounts with reels take 30–40 s. Wait, or open a saved scan.
- **"Profile picture: not checked":** the deepfake model needs free memory. Close other programs and restart the backend.
- **The backend window closed:** run `.\start.ps1` again (20–60 s).
- **The panel types a fake username:** it correctly says "There's no public Instagram account called …". Point it out as a feature.

**About big accounts:** with industry benchmarks, Ronaldo now scores 90.1 Trusted. Brands like Nike can still show low engagement (0.1%), and the page explains that brands and news pages naturally sit lower.

---

## 11. Question bank: what the panel may ask, and your answer

### About the idea

**Q: What problem does TrustLens solve?**
People can't tell if an influencer is genuine. Fake followers, scams, fake experts and fake faces cost Pakistan billions. TrustLens gives any public Instagram account a 0–100 Trust Score with a full explanation.

**Q: How is it different from HypeAuditor / Social Blade?**
They are paid, built for marketers, and hide their formulas. TrustLens explains every number, reads and hears Urdu, checks PMDC, detects AI faces, and works inside Instagram.

### About AI vs rules (they will push on this)

**Q: Which parts are real AI?**

- **Trained or fine-tuned by us (3):**
  - Random Forest (fake accounts, 95.8%)
  - XLM-RoBERTa (misinformation, 77.3%)
  - the Deepfake classifier on top of CLIP (94.3%)
- **Pretrained, used as-is (3):** MTCNN (face finder), CLIP (image features), Whisper (speech to text).
- **Rules we designed:** engagement, credentials, red flags, the Trust Score. We say so on the website.

**Q: Isn't this just calling an API?**
No. RapidAPI only gives us **raw facts** (numbers, captions, picture and audio links). Every judgement is made by our own models and rules, on our own machine.

**Q: Why Random Forest and not deep learning?**
The data is a small table (696 rows). On data like that, Random Forest is accurate, fast and explainable. Ali's comparison found Random Forest 93.4%, XGBoost 94.4% and LSTM 93.7%: deep learning didn't help.

**Q: Why XLM-RoBERTa and not GPT?**
It reads Urdu, runs free on our machine, can be trained on our data, and doesn't send users' data outside.

**Q: What is fine-tuning?**
Taking a model that already understands language and training it further on our own labelled examples, so it learns our task.

### About the Deepfake Scanner (NEW, expect several)

**Q: How does it work?**
Five steps: download the HD picture, MTCNN finds the face, crop it with a margin, frozen CLIP turns it into 768 numbers, and our trained classifier gives the chance it is AI-made.

**Q: What exactly did YOU train?**
The classifier on top: a small neural network (MLP, 512 hidden units). It was trained on 39,395 faces we put through the exact live pipeline, on our laptop's GPU. MTCNN and CLIP are pretrained and frozen.

**Q: Why freeze CLIP instead of training the whole network?**
CLIP learned from 400 million images, so its features describe images very well. Research (Ojha et al., CVPR 2023) shows a frozen CLIP + small classifier generalises better to new AI generators than training from scratch. It also needs far less data and compute.

**Q: Why did you retrain Ali's model?**
His was trained on whole images, but the live code cropped the face first, so his 94% never described what ran. We made training use the identical pipeline and checked it: 240/240 same face detection, 169/170 same verdict.

**Q: How do you know 94.3% is real?**
It was measured on 8,162 faces of **people never seen in training** (split by person), at Instagram's real HD size of 320 px. On the original-size pictures it is 96.0%.

**Q: Why is the kill switch off?**
Our rule is that a kill switch may wrongly hit at most 1% of real people. Even at its strictest, this one would wrongly cap 1.6–2.4% of real photos. So an AI face lowers the score only through its 10% weight.

**Q: What can fool it?**
Newer generators (Midjourney, Flux), beauty filters, and stolen real photos. And it only checks the profile picture.

### About speech-to-text (NEW)

**Q: How do you handle reels?**
Each scan downloads only the audio track of the 3 newest reels, Whisper transcribes the first 45 seconds, and clear English or Urdu speech is checked like a caption.

**Q: Why the "base" model and not "large-v3" like the scope says?**
We run on a CPU laptop. "base" takes 3–8 s per reel; a bigger model took over 40 s inside a scan. Users won't wait that long.

**Q: What about Urdu?**
Whisper often calls Urdu "Hindi" and writes it in Hindi script. Our rules write it in Urdu script. Urdu transcripts are rough, so an Urdu "misinformation" label only counts with a red flag.

**Q: What about music?**
If Whisper isn't confident there is speech, the text is shown but never scored.

### About accuracy and testing

**Q: How did you measure 95.8%?**
On **120 accounts the model never saw** (split by the dataset's own authors): 115 correct. Anyone can reproduce it with `python train_fake_follower.py`. The admin page re-runs this test live.

**Q: Why is misinformation only 77%?**
It's a 6-way choice across very different texts, in two languages. It rarely misses misinformation (high recall); its weakness is false alarms, which is why the rules cross-check it. On real accounts that cut risky texts from 34 to 7.

**Q: How do you know the models aren't overfitting?**
Every number is measured on a **test set kept separate from training**. We never quote training accuracy. `backend/evaluation/REPORT.md` has the evidence.

**Q: What are precision and recall?**

- **Precision:** when it says "fake", how often is it right?
- **Recall:** of all the fakes, how many did it find?

### About fake followers

**Q: Do you check the account's actual followers?**
The live model judges **the account itself**. Checking followers needs the follower list, which Instagram blocks (the RapidAPI endpoint fails every time). So our graph method runs offline on 1,890 labelled accounts. The code is ready for live follower lists.

**Q: Ronaldo is "97% genuine" but couldn't his followers be bots?**
Yes, and we say so on the Results page: the model checks the account, not its followers. The **engagement** check is our signal for bought followers.

**Q: Why is NatGeo only "Moderate Risk" (69.7)?**
Because Instagram really reports about 24,000 likes per post on 267 million followers: 0.009%, far below the 0.33% industry median for mega accounts. Every other check is clean. The number is computed correctly; NatGeo's audience simply engages very little for its size. Brands and news pages often do (Nike 0.09%).

**Q: Wasim Akram's picture came out "AI-like". Is your model broken?**
No, it's the measured false-alarm rate: 5.5% of real photos at Instagram size. A heavily retouched studio portrait has the smooth skin the model associates with AI faces. That's why the screen says "AI-generated or heavily retouched", the check counts only 10%, and the kill switch is off. He is still Trusted (73.4).

**Q: Does it really detect Urdu misinformation?**
Honestly, not on its own. Our test showed the model labels every Urdu text as misinformation, so that label only counts when a concrete scam pattern backs it. It does read and transcribe Urdu, and it catches Urdu scam wording through the rules.

**Q: Explain Manhattan distance and Louvain.**

- **Manhattan:** add up the difference on each feature, like walking city blocks.
- **Louvain:** finds tightly connected groups without being told how many exist.

### About the Trust Score

**Q: On what basis are the weights?**
Scope-document weights (expert judgement), following the OECD/JRC composite-indicator method, plus a sensitivity test (0 of 33 verdicts changed with equal weights).

**Q: What if a check can't run?**
It's left out and the others are re-balanced to 100%. Never a fake "neutral" number.

**Q: What if the score is wrong?**
"Report this score" → an admin reviews within 48 hours → the corrected score is stored **next to** the original, as retraining data.

### About security (NEW, expect them to test it live)

**Q: How are passwords stored?**
As bcrypt hashes with a random salt. Show `show_db.py users`: `$2b$12$…`. Nobody, including us, can read the password.

**Q: What stops someone guessing passwords or codes?**
5 wrong tries on one email → 15-minute block. Codes expire in 10 minutes, work once, and 5 wrong guesses cancel the code.

**Q: Is it safe from SQL injection?**
Yes. SQLAlchemy sends values separately from the command (parameterised queries). We tested `Robert'); DROP TABLE users;--`: stored as text, table intact. Show it live.

**Q: What is a JWT?**
A signed digital pass the server gives you at login. It says "user 7, valid until …" and is signed with our secret key. Change one letter and the signature fails. It lasts 7 days.

**Q: Can a normal user open admin pages?**
No. Every admin endpoint checks the role on the server and returns 403. Hiding the button is only cosmetic.

**Q: Where are your API keys?**
In `.env`, which is never uploaded to GitHub. Brand API keys are stored only as SHA-256 hashes.

**Q: Is this 2FA?**
No. It is **one-time email verification** at sign-up. Say that plainly.

**Q: What would you add for production?**
HTTPS, CORS limited to our own site, the guessing limit kept in Redis, and rate limits per IP address.

### About data, privacy and legality

**Q: Is it legal to use this data?**
We only use **public** data (visible without logging in), through a commercial provider. We never log into anyone's account or access private ones.

**Q: What personal data do you store?**
Name, email, hashed password, account type and scan results. Reel audio is deleted right after transcription, and the short-lived audio links are never saved.

**Q: Is there a backup?**
Yes. Every backend start saves a dated copy (the newest 14 are kept), optionally to a second drive.

### About the tech

**Q: How long does a scan take?**
About 15–40 seconds, mostly waiting for Instagram's data and listening to reels. The AI checks run in parallel.

**Q: Can it scale?**
The database switches to PostgreSQL with one setting; each model is loaded once and shared (the extension uses the website's copy). For many users: several backend copies behind a load balancer, a cache, and a GPU for Whisper and CLIP.

**Q: How did you test it?**

- **141 backend and 76 extension automated tests.**
- **A live test on the Pro plan (12 December):** 94 of 94 end-to-end checks with real Instagram data, 16 famous accounts scanned, and the extension gateway tested on real reels.
- An 87-step check of every feature on a throwaway database.
- A 20-attack security test.
- 33 pages opened in a real browser as every account type, with 0 errors.
- `evaluate_models.py` to re-measure every model.

### About the team and the scope

**Q: Who did what?**

- **Hamza:** backend, scan pipeline, AI integration and retraining (fake-account model, deepfake retraining), Trust Score, website, admin console, creator/brand tools, security, website transcription.
- **Ali:** the browser extension, the first transcriber (its Urdu rules are now used), a second fake-follower model (XGBoost), and the original deepfake design.
- **Umar:** the comparison page and the original misinformation code.

**Q: How many modules are done?**
11 of 12 fully; Visual Analytics partly (Comparison and admin charts live, per-result charts set aside by the team). About 96%. The supervisor's bar was 60%.

**Q: What would you do next?**

- TikTok support
- Retrain misinformation on real Instagram scam data
- Train the Deepfake Scanner on newer generators (Midjourney, Flux)
- A faster GPU server for larger Whisper models
- A mobile app
- Restore the confidence % and per-result charts

---

## 12. Honest limitations: say them before they catch you

1. **The follower-network method runs offline**, because Instagram blocks follower lists. The live model checks the account, not its followers.
2. **The fake-account model** can flag brand-new genuine accounts.
3. **Misinformation:** "scam" was trained on SMS spam (a stand-in) and "health" on COVID news. The Urdu label can't tell real from fake Urdu text, so it needs a red flag. Accuracy is 77%. The hybrid misses more formal misinformation (24.6%) to avoid false alarms on real accounts.
4. **Deepfake:** newer generators, filters and heavy retouching aren't in training (a retouched real portrait can look AI-made); stolen real photos look real; only the profile picture is checked; the kill switch is off.
5. **Speech:** the "base" model, so Urdu transcripts are rough; only English and Urdu are scored; no reading of on-screen text.
6. **Credential check** proves a registered doctor has the name, not that it's the same person. Only doctors can be checked.
7. **Engagement:** brands and news pages naturally have low engagement and can look "Suspicious".
8. **Instagram only**: no TikTok.
9. **Set aside by the team:** confidence % and per-result charts (archived, ready).
10. **Creator ownership** uses a bio code, not Meta's official login. **No payments.**
11. **Security for production** still needs HTTPS, tighter CORS and a shared guessing limit.
12. **Data depends on RapidAPI:** if the plan's monthly limit runs out, new scans pause until the reset; saved scans still open.

---

## 13. Numbers to remember (one-page card)

| What | Number |
|---|---|
| Fake-account model (held-out) | **95.8%** (115 / 120) · 16 features · 200 trees |
| Fake-account on real accounts | 0 of 115 established accounts flagged |
| Graph method | 1,890 accounts · precision **94.7%** · recall 38.9% · accuracy 81.6% |
| Misinformation (held-out) | **77.3%** on 4,640 texts · 46,392 training texts · 6 classes |
| Misinformation on real accounts | risky texts **34 → 7** (1,534 texts, 150 accounts) |
| Red-flag rule types | 12 |
| **Deepfake (held-out, unseen people)** | **94.3% at 320 px** · 96.0% original · precision 97.2% · recall 94.1% |
| Deepfake training | 39,395 faces · CLIP ViT-L/14 frozen + our MLP · kill switch OFF (1.6–2.4% > 1% rule) |
| **Reel speech** | 3 newest reels · first 45 s · Whisper base · English + Urdu scored |
| Engagement benchmarks | HypeAuditor 2026: 1.78 / 0.54 / 0.43 / 0.35 / 0.33% |
| Weights | 25 / 20 / 25 / 10 / 10 → re-balanced to 100% |
| Verdict bands | 70+ Trusted · 40–69 Moderate · <40 High Risk |
| Kill switch | 85%+ fake account → capped at 15 |
| Sensitivity test | equal weights: **0 of 33** verdicts change |
| Worked example | Ronaldo: 97 / 71.5 / 94 / 100 → **90.1 Trusted** |
| Security | 5 wrong tries → 15-min block · codes 10 min · bcrypt · JWT 7 days · **20/20 attack tests** |
| Scan time | ~15–40 s |
| **Live test, 12 Dec (Pro plan)** | **94/94** end-to-end checks · 16 famous accounts all scanned · ~4 RapidAPI requests per scan |
| Tests | **141 backend + 76 extension** |
| Scope progress | **11 full + 1 partial ≈ 96%** |

---

## 14. Start-up checklist for the demo

Do this **30 minutes before**, not in front of the panel.

1. **Check the RapidAPI plan has requests left.** RapidAPI dashboard → your app → Subscriptions & Usage → "Instagram Scraper Stable API". After upgrading to Pro (50,000 a month) this is no worry; on the free plan there are only 20 a month.
2. **Close heavy programs** (games, many Chrome tabs). The models need free memory, especially the Deepfake Scanner (3.5 GB).
3. Open the project in VS Code with **three terminals** (Terminal → New Terminal).
4. **Terminal 1, backend:**
   ```
   cd backend
   .\start.ps1
   ```
   Wait for `Application startup complete` (20–60 seconds).
5. **Terminal 2, website:**
   ```
   cd frontend
   npm run dev
   ```
   Open `http://localhost:5173`.
6. **Terminal 3, extension helper:**
   ```
   cd backend\browser_extension
   powershell -ExecutionPolicy Bypass -File start_all.ps1
   ```
   Then at `chrome://extensions`, press **reload** on TrustLens. Check that the popup shows **all dots green**, and log into Instagram in that Chrome profile.
7. Log into TrustLens: a normal account, plus an admin account (a second browser window).
8. **Run one test scan** (e.g. `cristiano`) so a result is ready on the Dashboard as a backup.
9. **Test the database demo once:** in a 4th terminal, `cd backend` then `.\venv\Scripts\python.exe show_db.py tables`.
10. Keep this guide open in another window, and have `scan_service.py` and `deepfake_detector.py` already open in VS Code tabs.

**If PowerShell says "running scripts is disabled":** use `powershell -ExecutionPolicy Bypass -File start.ps1`. It's a Windows permission setting, not a bug.
