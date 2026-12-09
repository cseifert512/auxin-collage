"""Finish a process film: lay the song and the name on a rendered move, and write the reel.

A process film (the Bower coming together, the seasons) is one continuous rendered shot whose last frame
leads into its first. This takes its frames (a folder of pictures, or a silent mp4), cuts the stretch of
the song it was timed to, joins the song's end back to its start so the loop runs on, fades the plain
name in over the last beats, and writes the same files a garden.py reel has:

  out/reels/<name>/<name>.mp4, <name>-x3.mp4, poster.jpg, caption-credits.txt

Use (from collage/):
  python -P cine/finish.py <name> <frames folder or mp4> --song="Aruarian Dance - Nujabes.mp3"
         --start-beat=96 --beats=32 [--name-beat=30.5] [--name-y=0.2] [--name-width=0.5]
         [--name-fade=0.35] [--ink=53,77,64 | --ink=paper] [--credit="..."]

The name is the flat wordmark with its line (brand/bower-wordmark-tagline.png), no paper, edge or shadow.
"""
import glob, json, os, subprocess, sys, wave
import numpy as np
from PIL import Image
import imageio_ffmpeg

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
FF = imageio_ffmpeg.get_ffmpeg_exe()
W, H, FPS = 1080, 1920, 30
PAPER = (241, 238, 230)


def opt(key, default=None):
    for a in sys.argv[3:]:
        if a.startswith("--" + key + "="):
            return a.split("=", 1)[1]
    return default


def frames_of(src):
    """Every frame as an HxWx3 uint8 array, from a folder of pictures or from a film."""
    if os.path.isdir(src):
        files = sorted(glob.glob(os.path.join(src, "*.jpg")) + glob.glob(os.path.join(src, "*.png")))
        if not files:
            sys.exit("no frames in " + src)
        for f in files:
            im = Image.open(f).convert("RGB")
            if im.size != (W, H):
                im = im.resize((W, H), Image.LANCZOS)
            yield np.asarray(im)
    else:
        p = subprocess.Popen([FF, "-loglevel", "error", "-i", src, "-vf", "scale=%d:%d:flags=lanczos" % (W, H), "-r", str(FPS),
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        n = W * H * 3
        while True:
            b = p.stdout.read(n)
            if len(b) < n:
                break
            yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
        p.wait()


def song_loop(song, t0, dur, tmp):
    """The song from t0 for dur seconds as float samples, its last 12 ms crossfading into the song just
    before t0, so that the end runs on into the start when the reel loops."""
    lead = 0.05
    raw = os.path.join(tmp, "song.wav")
    subprocess.run([FF, "-y", "-loglevel", "error", "-ss", "%.4f" % (t0 - lead), "-i", song, "-t", "%.4f" % (dur + lead + 0.05),
                    "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", raw], check=True)
    w = wave.open(raw); sr = w.getframerate()
    a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float32) / 32768; w.close()
    i0 = int(round(lead * sr)); n = int(round(dur * sr)); x = int(0.012 * sr)
    body = a[i0:i0 + n].copy()
    t = np.linspace(0, 1, x, dtype=np.float32)[:, None]
    body[-x:] = body[-x:] * np.cos(t * np.pi / 2) + a[i0 - x:i0] * np.sin(t * np.pi / 2)
    return body, sr


def write_wav(path, a, sr):
    w = wave.open(path, "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()


def main():
    name, src = sys.argv[1], sys.argv[2]
    if not os.path.exists(src):
        sys.exit("no such frames folder or film: " + src)
    song_file = opt("song"); start = int(opt("start-beat")); nbeats = int(opt("beats"))
    grid = json.load(open(os.path.join(ROOT, "beats", [f for f in os.listdir(os.path.join(ROOT, "beats")) if f.endswith(".json")
                     and song_file in json.load(open(os.path.join(ROOT, "beats", f)))][0])))[song_file]["beats"]
    t0 = grid[start]; beat_s = [grid[start + k] - t0 for k in range(nbeats + 1)]
    out = os.path.join(ROOT, "out", "reels", name); os.makedirs(out, exist_ok=True)
    tmp = os.path.join(out, "tmp"); os.makedirs(tmp, exist_ok=True)

    # the name: flat, in one ink, faded in over half a beat
    nb = float(opt("name-beat", "0")); ny = float(opt("name-y", "0.2")); nw = float(opt("name-width", "0.5"))
    ink = opt("ink", "53,77,64"); ink = PAPER if ink == "paper" else tuple(int(v) for v in ink.split(","))
    card = None
    if nb > 0:
        m = Image.open(os.path.join(ROOT, "brand", "bower-wordmark-tagline.png")).convert("RGBA")
        cw = int(W * nw); m = m.resize((cw, int(m.height * cw / m.width)), Image.LANCZOS)
        alpha = np.asarray(m)[:, :, 3].astype(np.float32) / 255
        x0 = (W - cw) // 2; y0 = int(H * ny - m.height / 2)
        card = (alpha[:, :, None], x0, y0, np.array(ink, np.float32))
        k = int(nb) - 1; f_on = (beat_s[k] + (nb - int(nb)) * (beat_s[k + 1] - beat_s[k])) * FPS
        f_fade = (beat_s[k + 1] - beat_s[k]) * FPS * float(opt("name-fade", "0.35"))    # beats the name takes to come up

    silent = os.path.join(tmp, "silent.mp4")
    enc = subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-crf", "21", "-preset", "slow", "-maxrate", "9M", "-bufsize", "18M",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", silent], stdin=subprocess.PIPE)
    n = 0
    for fr in frames_of(src):
        if n == 0:
            Image.fromarray(fr).save(os.path.join(out, "poster.jpg"), quality=92)
        if card is not None and n >= f_on:
            a, x0, y0, col = card
            a = a * min(1.0, (n - f_on) / max(1.0, f_fade))
            fr = fr.copy(); reg = fr[y0:y0 + a.shape[0], x0:x0 + a.shape[1]].astype(np.float32)
            fr[y0:y0 + a.shape[0], x0:x0 + a.shape[1]] = (reg * (1 - a) + col * a + 0.5).astype(np.uint8)
            if n == int(f_on + f_fade) + 2:
                Image.fromarray(fr).save(os.path.join(out, "name-frame.jpg"), quality=90)
        enc.stdin.write(fr.tobytes()); n += 1
    enc.stdin.close(); enc.wait()
    if n == 0:
        sys.exit("no frames could be read from " + src)
    dur = n / FPS
    print("%d frames, %.3f s; the song's %d beats from beat %d run %.3f s" % (n, dur, nbeats, start, beat_s[-1]))

    body, sr = song_loop(os.path.join(ROOT, "music", song_file), t0, dur, tmp)
    wav1 = os.path.join(tmp, "one.wav"); wav3 = os.path.join(tmp, "three.wav")
    write_wav(wav1, body, sr); write_wav(wav3, np.concatenate([body, body, body]), sr)
    aac = ["-c:a", "aac", "-b:a", "192k"]
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", silent, "-i", wav1, "-map", "0:v", "-map", "1:a", "-c:v", "copy"] + aac +
                   ["-t", "%.4f" % dur, "-movflags", "+faststart", os.path.join(out, name + ".mp4")], check=True)
    subprocess.run([FF, "-y", "-loglevel", "error", "-stream_loop", "2", "-i", silent, "-i", wav3, "-map", "0:v", "-map", "1:a", "-c:v", "copy"] + aac +
                   ["-t", "%.4f" % (3 * dur), "-movflags", "+faststart", os.path.join(out, name + "-x3.mp4")], check=True)
    credit = opt("credit", "Rendered from Bower's own building model and its plant simulator; nothing AI-generated.")
    open(os.path.join(out, "caption-credits.txt"), "w", encoding="utf-8", newline="\n").write(
        credit + "\nSong: %s, from %.2f s (beat %d), %d beats; the end crossfades 12 ms into the start so the loop runs on.\n"
        % (os.path.splitext(song_file)[0], t0, start, nbeats))
    for f in (silent, wav1, wav3, os.path.join(tmp, "song.wav")):
        os.remove(f)
    os.rmdir(tmp)
    for f in (name + ".mp4", name + "-x3.mp4"):
        print("  %s  %.1f MB" % (f, os.path.getsize(os.path.join(out, f)) / 1e6))


if __name__ == "__main__":
    main()
