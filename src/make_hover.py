"""Turns the seven Higgsfield hover clips (media/hover/<color>.mp4: the cap swings open and a peeled egg rises)
into one frame sheet per color for the colors row on the home page.

    python3 src/make_hover.py            # all colors
    python3 src/make_hover.py red blue   # some

Writes assets/anim/hover/<color>.webp (frames in a grid, COLS across), <color>-0.webp (the first frame,
shown until the sheet loads) and assets/anim/hover.json.
Like make_frames.py, the clip's backdrop is flattened, here to white to match the colors section.
Run src/build.py afterwards.
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = f"{ROOT}/media/hover"
OUT = f"{ROOT}/assets/anim/hover"
COLORS = ["red", "yellow", "fuchsia", "green", "white", "black", "blue"]
FPS, W, H, COLS = 15, 300, 400, 8
BG = np.array([255, 255, 255], float)


def basis(w, h):
    y, x = np.mgrid[0:h, 0:w]
    x = x / (w - 1) * 2 - 1; y = y / (h - 1) * 2 - 1
    return np.stack([(x ** i * y ** j).ravel() for i in range(5) for j in range(5 - i)], 1)


def frames(color):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{SRC}/{color}.mp4", "-vf", f"fps={FPS},scale={W}:{H}:flags=lanczos",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).astype(float)


def flatten(fr):
    """Fit the backdrop (low-saturation pixels that agree with a smooth surface) on the first and last frames,
    divide it out, and snap what is left of it to exactly BG."""
    A = basis(W, H)
    model = np.zeros((H * W, 3))
    samples = [fr[0], fr[-1]]
    for c in range(3):
        ok = np.concatenate([((im.max(2) - im.min(2)) < 10).ravel() for im in samples])
        v = np.concatenate([im[..., c].ravel() for im in samples]); AA = np.concatenate([A, A])
        for _ in range(4):
            coef, *_ = np.linalg.lstsq(AA[ok][::3], v[ok][::3], rcond=None)
            ok = ok & (np.abs(AA @ coef - v) < 5)
        model[:, c] = A @ coef
    gain = BG / model.reshape(H, W, 3)
    out = fr * gain
    d = np.abs(out - BG).max(3, keepdims=True)
    out = BG + (out - BG) * np.clip((d - 5) / 9, 0, 1)
    # fade the tile's edges and corners into the page so no square shows
    y, x = np.mgrid[0:H, 0:W]
    r = np.hypot((x - W / 2) / (W / 2), (y - H / 2) / (H / 2))[..., None]
    edge = np.clip((1 - r) / .22, 0, 1); edge = edge * edge * (3 - 2 * edge)
    out = BG + (out - BG) * edge
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    os.makedirs(OUT, exist_ok=True)
    info_path = f"{ROOT}/assets/anim/hover.json"
    info = json.load(open(info_path)) if os.path.exists(info_path) else {}
    for color in (sys.argv[1:] or COLORS):
        if not os.path.exists(f"{SRC}/{color}.mp4"):
            print("no clip for", color); continue
        fr = flatten(frames(color))
        n = len(fr); rows = -(-n // COLS)
        sheet = Image.new("RGB", (W * COLS, H * rows), tuple(BG.astype(int)))
        for i, f in enumerate(fr):
            sheet.paste(Image.fromarray(f), ((i % COLS) * W, (i // COLS) * H))
        sheet.save(f"{OUT}/{color}.webp", quality=78, method=6)
        Image.fromarray(fr[0]).save(f"{OUT}/{color}-0.webp", quality=82, method=6)   # shown before the sheet loads
        info[color] = {"n": n, "cols": COLS, "w": W, "h": H}
        print(color, n, "frames", os.path.getsize(f"{OUT}/{color}.webp") // 1024, "KB")
    json.dump(info, open(info_path, "w"), indent=1)


if __name__ == "__main__":
    main()
