"""Turns the seven Higgsfield hover clips (media/hover/<color>.mp4: the cap swings open and the egg rises out)
into one frame sheet per color for the colors row on the home page.

    python3 src/make_hover.py            # all colors
    python3 src/make_hover.py red blue   # some

Writes assets/anim/hover/<color>.webp (frames in a grid, COLS across), <color>-0.webp (the first frame,
shown until the sheet loads) and assets/anim/hover.json.
The clips are studio shots (from Higgsfield stills on a light gray sweep) and are used as shot, except that each backdrop is matched to
the same light gray (match_backdrop); the page shows each in a rounded card.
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
BACKDROP = np.array([228, 228, 230], float)   # .neg background in styles.css


def frames(color):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{SRC}/{color}.mp4", "-vf", f"fps={FPS},scale={W}:{H}:flags=lanczos",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).astype(float)


def match_backdrop(fr):
    """The clips' gray sweeps differ a little (yellow is darker). Shift only pixels close to each frame's
    backdrop gray onto BACKDROP, fading out over the next 25 levels, so the cards match side by side
    while the plastic, the egg and real shadows keep their color."""
    out = np.empty_like(fr, np.uint8)
    for i, f in enumerate(fr):
        border = np.concatenate([f[:6].reshape(-1, 3), f[:, :4].reshape(-1, 3), f[:, -4:].reshape(-1, 3)])
        bg = np.median(border, 0)
        w = np.clip(1 - (np.abs(f - bg).max(2, keepdims=True) - 10) / 25, 0, 1)
        out[i] = np.clip(f + (BACKDROP - bg) * w, 0, 255).astype(np.uint8)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    info_path = f"{ROOT}/assets/anim/hover.json"
    info = json.load(open(info_path)) if os.path.exists(info_path) else {}
    for color in (sys.argv[1:] or COLORS):
        if not os.path.exists(f"{SRC}/{color}.mp4"):
            print("no clip for", color); continue
        fr = match_backdrop(frames(color))   # otherwise kept as shot; each color sits in a card showing its studio backdrop
        n = len(fr); rows = -(-n // COLS)
        sheet = Image.new("RGB", (W * COLS, H * rows), tuple(int(v) for v in fr[0][2, 2]))
        for i, f in enumerate(fr):
            sheet.paste(Image.fromarray(f), ((i % COLS) * W, (i // COLS) * H))
        sheet.save(f"{OUT}/{color}.webp", quality=78, method=6)
        Image.fromarray(fr[0]).save(f"{OUT}/{color}-0.webp", quality=82, method=6)   # shown before the sheet loads
        info[color] = {"n": n, "cols": COLS, "w": W, "h": H}
        print(color, n, "frames", os.path.getsize(f"{OUT}/{color}.webp") // 1024, "KB")
    json.dump(info, open(info_path, "w"), indent=1)


if __name__ == "__main__":
    main()
