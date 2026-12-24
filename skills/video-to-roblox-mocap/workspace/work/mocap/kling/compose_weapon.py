"""Lay the source video beside the renders of weapon_apply.py (main session, Dec 2).

    python compose_weapon.py <weapon out dir> <source video> "<title>" "<weapon name>" [--take "01 / 07"]

With an Unreal mannequin render (frames_MANNY), for the owner's video:
  grid.mp4        1920 x 1080: the source video and Manny on top, R15 and R6 below, small labels in the corners
  R15.mp4, R6.mp4, Manny.mp4   each rig alone, 960 x 540, no labels, for editing
Without it: comparison.mp4, 1920 x 624 (header, the source at half size, R15, R6).
Each also gets a sheet (one frame a second).
"""
import argparse, pathlib, subprocess as sp
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("video")
ap.add_argument("title")
ap.add_argument("weapon")
ap.add_argument("--take", default="")
a = ap.parse_args()
out = pathlib.Path(a.out)
W_ = f" + {a.weapon}" if a.weapon else ""
def font(n, bold=True):
    for f in (("C:/Windows/Fonts/arialbd.ttf", "DejaVuSans-Bold.ttf") if bold else ("C:/Windows/Fonts/arial.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            pass
    return ImageFont.load_default()
fps = sp.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of",
                       "csv=p=0", a.video]).decode().strip()
n = len(list((out / "frames_R15").glob("[0-9]*.png")))
enc = ["-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
run = lambda cmd: sp.run([str(c) for c in cmd], check=True)


def label(draw, x, y, text, col, size=26):
    f = font(size)
    w = draw.textlength(text, font=f)
    draw.rounded_rectangle((x - 10, y - 6, x + w + 10, y + size + 8), 8, fill=(12, 18, 26, 170))
    draw.text((x, y), text, font=f, fill=col)


if (out / "frames_MANNY").exists():
    ov = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    g = ImageDraw.Draw(ov)
    label(g, 24, 20, "Source video", (225, 232, 240))
    label(g, 984, 20, f"Unreal mannequin{W_}", (226, 228, 232))
    label(g, 24, 560, f"Roblox R15{W_}", (142, 219, 213))
    label(g, 984, 560, f"Roblox R6{W_}", (255, 187, 121))
    label(g, 24, 1080 - 48, (f"{a.title}  ·  motion from one video  ·  {a.weapon} turned to the video's direction every frame" if a.weapon else f"{a.title}  ·  motion from one video"),
          (200, 210, 222), 20)
    for x in (958, 959, 960, 961):
        g.line((x, 0, x, 1080), fill=(10, 14, 20, 255))
    for y in (538, 539, 540, 541):
        g.line((0, y, 1920, y), fill=(10, 14, 20, 255))
    ov.save(out / "grid-labels.png")
    run(["ffmpeg", "-v", "error", "-y", "-i", a.video,
         "-framerate", fps, "-i", out / "frames_MANNY" / "%04d.png", "-framerate", fps, "-i", out / "frames_R15" / "%04d.png",
         "-framerate", fps, "-i", out / "frames_R6" / "%04d.png", "-loop", "1", "-i", out / "grid-labels.png",
         "-filter_complex",
         "[0:v]scale=960:540:force_original_aspect_ratio=decrease,pad=960:540:(ow-iw)/2:(oh-ih)/2:color=0x111a24,setsar=1[s];"
         "[1:v]setsar=1[m];[2:v]setsar=1[a];[3:v]setsar=1[b];[s][m]hstack[top];[a][b]hstack[bot];[top][bot]vstack[g];"
         "[g][4:v]overlay=0:0:shortest=1,format=yuv420p[v]",
         "-map", "[v]", "-frames:v", n, "-r", fps, *enc, out / "grid.mp4"])
    for key, name in (("R15", "R15"), ("R6", "R6"), ("MANNY", "Manny")):
        run(["ffmpeg", "-v", "error", "-y", "-framerate", fps, "-i", out / f"frames_{key}" / "%04d.png", "-frames:v", n,
             *enc, out / f"{name}.mp4"])
    run(["ffmpeg", "-v", "error", "-xerror", "-i", out / "grid.mp4", "-f", "null", "-"])
    run(["ffmpeg", "-v", "error", "-y", "-i", out / "grid.mp4", "-vf", "fps=1,scale=640:-2,tile=2x5", "-frames:v", "1",
         out / "sheet.jpg"])
    print("COMPOSED", out / "grid.mp4", n, "frames")
else:
    W, H, BAR = 1920, 624, 96
    im = Image.new("RGB", (W, BAR), (17, 25, 35))
    g = ImageDraw.Draw(im)
    g.text((18, 10), a.title, font=font(30), fill=(240, 244, 248))
    if a.take:
        g.text((W - 190, 18), f"TAKE  {a.take}", font=font(20), fill=(200, 210, 220))
    for x, w, txt, col in [(0, 960, "Source video", (180, 193, 205)), (960, 480, f"R15 + {a.weapon}", (142, 219, 213)),
                           (1440, 480, f"Roblox R6 + {a.weapon}", (255, 187, 121))]:
        f = font(21)
        while g.textlength(txt, font=f) > w - 30 and f.size > 12:
            f = font(f.size - 1)
        g.text((x + 18, 55), txt, font=f, fill=col)
        g.rectangle((x + 1, BAR - 4, x + w - 1, BAR - 1), fill=col)
    im.save(out / "header.png")
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", out / "header.png", "-i", a.video,
         "-framerate", fps, "-i", out / "frames_R15" / "%04d.png", "-framerate", fps, "-i", out / "frames_R6" / "%04d.png",
         "-filter_complex",
         "[1:v]scale=960:-2,crop=960:528:0:(ih-528)/2,setsar=1[s];[2:v]scale=480:528,setsar=1[a];[3:v]scale=480:528,setsar=1[b];"
         "[s][a][b]hstack=3[row];[0:v][row]vstack,format=yuv420p[v]",
         "-map", "[v]", "-frames:v", n, "-r", fps, *enc, out / "comparison.mp4"])
    run(["ffmpeg", "-v", "error", "-y", "-i", out / "comparison.mp4", "-vf", "fps=1,scale=640:-2,tile=2x5", "-frames:v", "1",
         out / "sheet.jpg"])
    print("COMPOSED", out / "comparison.mp4", n, "frames")
