# Deepfake Scanner (Module 7): is the profile picture an AI-generated face?

Code: `backend/deepfake_detector.py`. Training scripts: `D:\trustlens_ml\scripts\`
(`encode.py`, `train.py`, `deepfake_common.py`, `parity_check2.py`; kept outside the
repo with the 6 GB of datasets they use).

## How one picture is checked

```
profile picture (Instagram's HD version, downloaded from its CDN - no API request)
   |
   |-- 1. face gate   MTCNN face detector. No face (logo, pet, scenery)
   |                  -> "not applicable": nothing added to the Trust Score.
   |-- 2. crop        the largest face, with 35% extra space on each side
   |-- 3. features    frozen CLIP ViT-L/14 (OpenAI) turns the face into 768 numbers
   |-- 4. classify    OUR trained classifier (a small neural network, MLP) -> P(AI-generated)
   '-- 5. verdict     confidence under 60% -> "uncertain", not scored
                      otherwise "AI-generated face" or "real photo"
```

**What is ours and what isn't.** MTCNN and CLIP are pretrained models used as-is, never
trained by us. The classifier in step 4 is ours: trained on 39,395 faces and tested on
8,000+ faces of people it never saw.

**Why a frozen CLIP and not a CNN trained end to end.** A CNN trained on one generator
learns that generator's own artefacts and fails on new ones. CLIP was pretrained on 400
million images, so a small classifier on its features carries over to other generators
much better (Ojha et al., "Towards Universal Fake Image Detectors that Generalize Across
Generative Models", CVPR 2023, which also uses ViT-L/14).

## Training data (all public)

| | Source | Used for training |
|---|---|---|
| Real | FFHQ (via "140k Real and Fake Faces") | 11,994 |
| Real | IMDB-WIKI celebrity photos (DeepFakeFace) | 7,679 |
| AI | StyleGAN (the thispersondoesnotexist.com generator) | 6,000 |
| AI | Stable Diffusion v1.5 | 5,122 |
| AI | Stable Diffusion inpainting | 4,393 |
| AI | InsightFace face-swap | 4,207 |

Totals 19,673 real and 19,722 AI. Fewer than the 48,000 images read, because pictures in
which the face gate found no face, or only a tiny one, are dropped exactly as the live
site would drop them.

**Train / test split.** DeepFakeFace is split **by person**: a person's real photo and
the fakes made from it are always on the same side. 1,500 test images per source were
never used for anything except the final numbers below. The model type (MLP vs
logistic regression) was chosen on a validation slice of the training data.

## The fix that made this retraining necessary (2026-11-29)

Ali Ahmad designed and first trained this module in August 2026. His model was trained on
**whole images**, but the live code **cropped the face first**. A model is only measured
correctly when it is tested on what it will actually see, so his reported 94% was never
the accuracy of the pipeline that ran. (His own notebook's final check, through the real
pipeline, called a Stable Diffusion fake "REAL PHOTO" at 99.9% confidence.)

Here every training and test image goes through the identical live pipeline: Instagram-
like shrink and JPEG -> face gate -> crop -> CLIP. **Checked afterwards:** 240 held-out
images were run through both the training code (GPU) and the website's
`deepfake_detector.py` (CPU). The face gate agreed on all 240, and the verdict agreed on
169 of 170 faces (median probability difference 0.00000).

## Results: held-out test faces, people never seen in training

Accuracy (all six sources together; real photos 2,000-2,900, AI faces 3,900-5,700 per row):

| Picture reaches the model at | Large (ViT-L/14, live) | Small (ViT-B/32) |
|---|---|---|
| original size | **96.0%** | 91.1% |
| 320 px, JPEG 90 (Instagram HD) | **94.3%** | 88.7% |
| 160 px, JPEG 70 | **89.9%** | 86.5% |
| 128 px, JPEG 50 | **86.9%** | 83.1% |

Large model at 320 px, by kind of fake:

| Fake | Accuracy | Real photos called AI | AI faces missed |
|---|---|---|---|
| StyleGAN (GAN) | 95.3% | 2.5% | 6.9% |
| Stable Diffusion + inpainting | 93.7% | 9.1% | 3.8% |
| Face-swap | 91.2% | 9.1% | 8.5% |

Precision for "AI-generated" at 320 px: 97.2%; recall 94.1% (also on the admin console).

Live scans use Instagram's HD picture (1080 px on the accounts tried), so the 320 px row
is a cautious stand-in for them.

**Real Instagram check (2026-11-30, 6 accounts, HD pictures):** @leomessi, @cristiano,
@garyvee, @mahirahkhan -> real photo, 0-0.5% AI; @irfanjunejo -> real photo, 32% AI;
@natgeo (a logo) -> no face, not applicable. About 2 s each including the download. Six
accounts is a smoke test, not a measurement.

## The kill-switch: built, but OFF (not earned)

The scope says a high-confidence AI face can cap the Trust Score. A cap of 15 on a real
person would be a serious error, so the rule here is: the switch only goes live if, on
held-out real photos at Instagram sizes, it fires on **1% or fewer**. Its threshold was
set on validation data (99.5% certainty, never lower than the scope's 90%) and then
checked on the test set:

| | Real photos it would wrongly cap |
|---|---|
| Large model | 1.6% (320 px), 2.4% (160 px), 1.7% (128 px) |
| Small model | 3.8%, 2.9%, 2.9% |

Both are above 1%, so the switch is **off**. An AI face still lowers the score through
its 10% weight, and the Results page says so. `deepfake_meta.json` -> `killswitch.earned`
controls this: a future model that earns it turns it on with no code change.

## How it enters the Trust Score

Scope weight 10 (alongside Fake Follower 25, Engagement 20, Misinformation 25,
Credential 10), re-normalised over the checks that applied. Module score =
100 - P(AI) x 100. Left out (weight redistributed) when there's no profile picture, no
face, a face too small, an "uncertain" verdict, or the download fails.

## Two model sizes

| | large (default) | small |
|---|---|---|
| CLIP | ViT-L/14 | ViT-B/32 |
| RAM | ~2.2 GB | ~1.0 GB |
| CPU time per picture | ~0.6 s | ~0.05 s |

For a laptop with 8 GB of RAM, add `DEEPFAKE_MODEL=small` to `backend/.env` and restart.
First start downloads CLIP's weights once (~1.7 GB large, ~0.6 GB small).

## Honest limitations

1. **Generators it never saw.** Trained on StyleGAN, Stable Diffusion 1.5, inpainting and
   InsightFace. Midjourney, Flux, DALL-E 3 and newer generators are not in the training
   data; expect lower accuracy on them.
2. **Real photos called AI.** 2.5-9% at 320 px, more on small or heavily compressed
   pictures. Beauty filters and heavy editing were not in the training data.
3. **A stolen real photo looks real.** A fake account using someone else's genuine photo
   passes; catching that needs a reverse image search, not this check.
4. **Small faces.** Below 48 px the face is "too small to judge" rather than guessed.
5. **Only the profile picture** is checked, not posts or reels.

## Files

- `large/deepfake_probe.npz`, `small/deepfake_probe.npz` - the trained classifier as plain
  arrays (weights, biases, feature scaling). No pickle, so library upgrades can't change a
  prediction.
- `large/deepfake_meta.json`, `small/deepfake_meta.json` - every number above, the
  kill-switch decision, the face-gate counts.
