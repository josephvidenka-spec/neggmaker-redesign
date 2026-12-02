"""Turns media/negg-peel.mp4 (the Higgsfield clip) into the home page's scroll frames in assets/anim/frames/.

    python3 src/make_frames.py               # media/negg-peel.mp4
    python3 src/make_frames.py other.mp4     # another clip

The clip has a gray vignette behind the product. To make it melt into the page, this fits a smooth
background model (a 2D polynomial over the empty parts of the frame) and divides it out, so the
backdrop becomes flat BG. Shadows and the clear plastic keep their shading. Run src/build.py afterwards.
"""
import glob, io, os, subprocess, sys
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1] if len(sys.argv) > 1 else f"{ROOT}/media/negg-peel.mp4"
OUT = f"{ROOT}/assets/anim/frames"
FPS, SIZE = 15, 720          # frames per second kept, output size in px
BG = np.array([245, 245, 247], float)   # --bg-2 in styles.css


def grab(t):
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", SRC, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
                       capture_output=True, check=True).stdout
    return np.asarray(Image.open(io.BytesIO(b)).convert("RGB").resize((SIZE, SIZE), Image.LANCZOS), float)


def basis(n):
    y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1
    terms = [x ** i * y ** j for i in range(5) for j in range(5 - i)]
    return np.stack([t.ravel() for t in terms], 1)


def fit_background():
    """Per-channel smooth background, fitted on low-saturation pixels that agree with the fit."""
    A = basis(SIZE)
    samples = [grab(t) for t in (0.1, 7.95)]
    model = np.zeros((SIZE * SIZE, 3))
    for c in range(3):
        rows, vals = [], []
        for im in samples:
            sat = im.max(2) - im.min(2)
            rows.append((sat < 10).ravel()); vals.append(im[..., c].ravel())
        ok = np.concatenate(rows); v = np.concatenate(vals); AA = np.concatenate([A, A])
        for _ in range(4):
            coef, *_ = np.linalg.lstsq(AA[ok][::7], v[ok][::7], rcond=None)
            res = np.abs(AA @ coef - v)
            ok = ok & (res < 5)
        model[:, c] = A @ coef
    return model.reshape(SIZE, SIZE, 3)


def main():
    bg = fit_background()
    gain = BG / bg
    os.makedirs(OUT, exist_ok=True)
    for f in glob.glob(OUT + "/*.jpg"): os.remove(f)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-vf", f"fps={FPS},scale={SIZE}:{SIZE}:flags=lanczos",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, SIZE, SIZE, 3)
    for i, fr in enumerate(frames):
        out = fr * gain
        # snap what is left of the backdrop (faint rings, noise) to exactly BG; real shadows are darker and stay
        d = np.abs(out - BG).max(2, keepdims=True)
        out = BG + (out - BG) * np.clip((d - 5) / 9, 0, 1)
        out = np.clip(out, 0, 255).astype(np.uint8)
        Image.fromarray(out).save(f"{OUT}/{i + 1:03d}.jpg", quality=80, optimize=True, progressive=True)
    print(len(frames), "frames,", sum(os.path.getsize(p) for p in glob.glob(OUT + "/*.jpg")) // 1024, "KB")


if __name__ == "__main__":
    main()
