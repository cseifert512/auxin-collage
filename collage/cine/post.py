"""After the render: film grain, then JPEG; and contact sheets. No bloom, no flare, no grade.

    python collage/cine/post.py grain <png or folder> [--keep]          each PNG -> JPEG beside it (q 93), PNG deleted unless --keep
    python collage/cine/post.py sheet <out.jpg> <img> <img> ... [--labels=a,b,c] [--cols=N]
    python collage/cine/post.py mp4 <folder of frames> <out.mp4> [--fps=30]
    python collage/cine/post.py finish <film folder> [--keep]           frames/ -> 1080x1920 grained -> <name>-silent.mp4 + beat sheet
    python collage/cine/post.py flicker <folder of frames>              frame-to-frame difference, whole frame and by region

Run with the collage venv's Python (numpy, Pillow, imageio_ffmpeg).
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter


def grain(path, keep=False, amount=0.022, seed=None):
    """Luminance grain, a touch coarser than a pixel, strongest in the mid-tones, as a scanned 35 mm negative has it."""
    path = Path(path)
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(np.float32) / 255.0
    rng = np.random.default_rng(seed if seed is not None else abs(hash(path.name)) % (2 ** 32))
    h, w = a.shape[:2]
    g = rng.normal(0, 1, (h, w)).astype(np.float32)
    gi = Image.fromarray(((g * 40 + 128).clip(0, 255)).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
    g = (np.asarray(gi).astype(np.float32) - 128) / 40 * 1.6
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    mid = 4 * lum * (1 - lum)  # 0 at black and white, 1 at mid grey
    a = a + (amount * (0.35 + 0.65 * mid) * g)[..., None]
    out = path.with_suffix(".jpg")
    Image.fromarray((a.clip(0, 1) * 255 + 0.5).astype(np.uint8)).save(out, quality=93, subsampling=0)
    if not keep:
        path.unlink()
    return out


def finish(film_dir, size=(1080, 1920), fps=30, keep_frames=False):
    """A film's 720 x 1280 JPEG frames -> scaled (Lanczos) to full reel size, grained (the grain changes every frame, as
    film's does), the silent mp4, and a contact sheet of one frame per beat from arrivals.json. The finished frames are
    deleted after the mp4 unless keep_frames: they can be remade from the rendered ones."""
    film_dir = Path(film_dir)
    src = sorted((film_dir / "frames").glob("f*.jpg"))
    dst = film_dir / "final"
    dst.mkdir(exist_ok=True)
    for k, p in enumerate(src):
        out = dst / p.name
        if out.exists():
            continue
        tmp = dst / (p.stem + ".png")
        Image.open(p).convert("RGB").resize(size, Image.LANCZOS).save(tmp, compress_level=1)
        grain(tmp, seed=1000 + k)
    name = film_dir.name
    movie = mp4(dst, film_dir / f"{name}-silent.mp4", fps)
    arr = json.loads((film_dir / "arrivals.json").read_text(encoding="utf-8"))
    bf = {int(k): v for k, v in arr["beat_frames"].items()}
    pics = [dst / f"f{bf[b]:04d}.jpg" for b in sorted(bf)]
    sheet(film_dir / f"{name}-beats.jpg", pics, [f"beat {b}  f{bf[b]}" for b in sorted(bf)], cols=8, thumb_w=240)
    if not keep_frames:
        for p in dst.glob("f*.jpg"):
            p.unlink()
        dst.rmdir()
    return movie


def sheet(out, imgs, labels=None, cols=None, thumb_w=360):
    imgs = [Path(i) for i in imgs]
    cols = cols or len(imgs)
    rows = (len(imgs) + cols - 1) // cols
    thumb_h = int(thumb_w * 16 / 9)
    pad, lab = 12, 34
    W = cols * thumb_w + (cols + 1) * pad
    Hh = rows * (thumb_h + lab) + (rows + 1) * pad
    S = Image.new("RGB", (W, Hh), (18, 18, 17))
    d = ImageDraw.Draw(S)
    try:
        f = ImageFont.truetype("arial.ttf", 20)
    except OSError:
        f = ImageFont.load_default()
    for k, p in enumerate(imgs):
        r, c = divmod(k, cols)
        x, y = pad + c * (thumb_w + pad), pad + r * (thumb_h + lab + pad)
        im = Image.open(p).convert("RGB")
        im.thumbnail((thumb_w, thumb_h), Image.LANCZOS)
        S.paste(im, (x, y))
        d.text((x + 2, y + thumb_h + 6), (labels[k] if labels else p.stem), fill=(225, 222, 214), font=f)
    S.save(out, quality=92)
    return out


def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def mp4(folder, out, fps=30):
    folder = Path(folder)
    frames = sorted(folder.glob("f*.jpg")) or sorted(folder.glob("f*.png"))
    ext = frames[0].suffix
    lst = folder / "frames.txt"
    lst.write_text("".join(f"file '{p.name}'\nduration {1 / fps:.6f}\n" for p in frames), encoding="utf-8")
    cmd = [ffmpeg(), "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-r", str(fps), "-c:v", "libx264", "-preset", "slow",
           "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True, cwd=folder, capture_output=True)
    lst.unlink()
    return out


def flicker(folder):
    """Mean absolute difference between neighbouring frames (0..255), overall and in a 4 x 6 grid, after removing the
    camera's own motion as far as a small shift can; and the 'boil' measure: the second difference (f[i-1] - 2 f[i] +
    f[i+1]), which a smooth camera move keeps small and noise that changes every frame does not."""
    frames = sorted(Path(folder).glob("f*.png")) or sorted(Path(folder).glob("f*.jpg"))
    A = [np.asarray(Image.open(p).convert("L").reduce(2)).astype(np.float32) for p in frames]
    d1 = [float(np.abs(A[i + 1] - A[i]).mean()) for i in range(len(A) - 1)]
    d2 = [np.abs(A[i - 1] - 2 * A[i] + A[i + 1]) for i in range(1, len(A) - 1)]
    h, w = A[0].shape
    grid = np.zeros((6, 4))
    for d in d2:
        for r in range(6):
            for c in range(4):
                grid[r, c] += d[r * h // 6:(r + 1) * h // 6, c * w // 4:(c + 1) * w // 4].mean()
    grid /= max(len(d2), 1)
    worst = int(np.argmax([d.mean() for d in d2])) + 1 if d2 else 0
    if d2:  # a map of where the second difference is largest, for looking at
        m = np.mean(d2, axis=0)
        Image.fromarray((np.clip(m * 8, 0, 255)).astype(np.uint8)).save(Path(folder) / "boil-map.png")
    return {"frames": len(A), "first_diff_mean": round(float(np.mean(d1)), 2), "first_diff_max": round(float(np.max(d1)), 2),
            "second_diff_mean": round(float(np.mean([d.mean() for d in d2])), 2), "worst_frame": worst,
            "second_diff_grid_rows_top_to_bottom": np.round(grid, 2).tolist()}


if __name__ == "__main__":
    cmd, rest = sys.argv[1], sys.argv[2:]
    flags = {a.split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else True) for a in rest if a.startswith("--")}
    rest = [a for a in rest if not a.startswith("--")]
    if cmd == "grain":
        p = Path(rest[0])
        for f in (sorted(p.glob("*.png")) if p.is_dir() else [p]):
            print(grain(f, keep="--keep" in flags))
    elif cmd == "sheet":
        labels = flags.get("--labels", "").split(",") if "--labels" in flags else None
        print(sheet(rest[0], rest[1:], labels, int(flags["--cols"]) if "--cols" in flags else None))
    elif cmd == "mp4":
        print(mp4(rest[0], rest[1], int(flags.get("--fps", 30))))
    elif cmd == "finish":
        print(finish(rest[0], keep_frames="--keep" in flags))
    elif cmd == "flicker":
        print(json.dumps(flicker(rest[0]), indent=1))
