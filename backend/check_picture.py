"""
Runs the Deepfake Scanner on picture files on this computer: no internet,
no RapidAPI request. The same code the website uses (deepfake_detector.py).

    cd backend
    .\\venv\\Scripts\\python.exe check_picture.py C:\\path\\to\\photo.jpg [more.png ...]

Try a real photo of yourself, a face from thispersondoesnotexist.com (made by
StyleGAN, an AI), and a logo (no face -> "not applicable").
"""
import sys
import time

from PIL import Image

import deepfake_detector as dd

BANDS = {
    "fake": "AI-GENERATED FACE",
    "real": "REAL PHOTO",
    "uncertain": "UNSURE (no verdict, not scored)",
    "not_applicable": "NO FACE (check doesn't apply)",
}


def main(paths):
    if not paths:
        print(__doc__)
        return
    print("Loading the model (first time takes a few seconds)...")
    dd.warm_up()
    st = dd.status()
    if not st["loaded"]:
        sys.exit(f"The scanner couldn't load: {st['error']}")
    print(f"Loaded the {st['model_size']} model.\n")
    for path in paths:
        try:
            img = Image.open(path)
        except Exception as e:
            print(f"{path}\n  can't open this file: {e}\n")
            continue
        t = time.time()
        r = dd.analyze_image(img)
        print(path)
        print(f"  verdict : {BANDS.get(r['band'], r['band'])}")
        if r["p_ai"] is not None:
            print(f"  chance it is AI-generated: {r['p_ai']:.1%}")
        print(f"  picture {r['image_size']}, face {r['face_size'] or 'none found'}, {time.time() - t:.1f} s")
        print(f"  {r['message']}\n")


if __name__ == "__main__":
    main(sys.argv[1:])
