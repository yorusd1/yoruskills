"""video-to-roblox-mocap: one video in; Roblox R15 and R6 (and Epic's UE5 mannequin) animation out.

    python mocap.py setup                                   what is installed and what is missing
    python mocap.py init <ws>                               lay out a workspace and build the plain rigs
    python mocap.py capture <ws> <video> <take> [--model exmr|flowhmr] [--camera static|moving] [--person N]
                                                [--tracker sam31|default] [--prompt person]
    python mocap.py bake <ws> <take> [--r6 follow|share] [--much 0.8] [--straight 35,45] [--over 0.35] [--lying none|legs|arms] [--tilt 35,60]
    python mocap.py mannequin <ws> <take>
    python mocap.py figures <ws> <take> [--follow] [--test]
    python mocap.py weapon <ws> <take> --weapon <model.blend> --paint <texture.png|#rrggbb> --kind blade|gun
                           --length <metres> [--keys "frame:deg,..."] [--test] [-- <weapon_apply.py options>]
    python mocap.py check <ws> <take>
    python mocap.py clean <ws> <take> --rig R15|R6|MANNY [--from figures|weapon|take] [--view chapter|three-quarter|look:x,y,z]
                          [--follow] [--keep-frames]

<ws> is a workspace folder this script lays out (`init`); keep it off a synced drive (renders are big). <take> is a
short name you give the clip ("sword-combo"); every output lands in <ws>/out/Kling-cinematic/<take>/.
Settings from the environment: RGBMOCAP (RGB MoCap's folder, default C:\\RGBMoCap), BLENDER (blender.exe; default
on PATH, else Blender 5.2's Windows folder). ffmpeg must be on PATH.
The pipeline scripts in <ws> are this skill's exact copies of what made the reference results; see SKILL.md.
"""
import json, os, shutil, subprocess as sp, sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):  # RGB MoCap prints progress bars and arrows; Windows' console code page can't
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
SKILL = Path(__file__).resolve().parents[1]
RGB = Path(os.environ.get("RGBMOCAP", r"C:\RGBMoCap"))
BLENDER = (os.environ.get("BLENDER") or shutil.which("blender")
           or r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
KC_HOME = Path.home() / ".claude" / "skills" / "keyframe-coach"


def say(*a):
    print(*a, flush=True)


def run(cmd, cwd=None, env=None, check=True, quiet=False):
    cmd = [str(c) for c in cmd]
    r = sp.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = r.stdout + r.stderr
    if not quiet:
        keep = [l for l in out.splitlines() if not l.startswith("Fra:") and "Saved:" not in l and l.strip()]
        say("\n".join(keep[-25:]))
    if check and r.returncode != 0:
        raise SystemExit(f"failed ({r.returncode}): {' '.join(cmd[:4])} ...")
    return out


def blender(*args, cwd=None, check=True, quiet=False):
    return run([BLENDER, "-b", "--factory-startup", *args], cwd=cwd, check=check, quiet=quiet)


def cli(sub, args, check=False):
    """RGB MoCap's own command line, as its CLI documents (runtime Python, from its folder)."""
    env = dict(os.environ, TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL="1")  # AMD cards on AMD's PyTorch; harmless else
    return run([RGB / "runtime" / "python.exe", "-I", "-X", "utf8", "-u", "-B", "cli_boot.py", sub, *args],
               cwd=RGB, env=env, check=check)


def rd(f):
    return json.loads(Path(f).read_text(encoding="utf-8-sig"))


def take_dir(ws, take):
    return Path(ws) / "out" / "Kling-cinematic" / take


def opt(args, name, default=None):
    return args[args.index(name) + 1] if name in args else default


def scene_of(d):
    """The take's finished scene: with the follow rule's R6 when it was made, else the older 60/50 one."""
    found = list(d.glob("* - R6 follow.blend")) or list(d.glob("* - R6 L60 A50.blend"))
    if not found:
        raise SystemExit(f"no finished take in {d}: run bake first")
    return found[0]


# ---------------------------------------------------------------------------------------------------------------- setup
def setup(args):
    ok = True
    for what, found in (("Blender (BLENDER)", Path(BLENDER).exists()), ("ffmpeg on PATH", bool(shutil.which("ffmpeg"))),
                        ("ffprobe on PATH", bool(shutil.which("ffprobe"))),
                        ("RGB MoCap (RGBMOCAP)", (RGB / "cli_boot.py").exists()),
                        ("keyframe-coach in ~/.claude/skills", (KC_HOME / "scripts" / "audit.py").exists())):
        say(("OK      " if found else "MISSING ") + what)
        ok &= found
    try:
        import numpy, cv2, PIL  # noqa: F401
        say("OK      Python: numpy, opencv-python, Pillow")
    except ImportError as e:
        ok = False
        say(f"MISSING Python package for this script's Python: {e.name} (pip install numpy opencv-python pillow)")
    if (RGB / "cli_boot.py").exists():
        out = cli("models", ["list", "--json"])
        for key in ("exmr", "flowhmr", "sam31", "smplx", "mano"):
            say(f"        RGB MoCap models mentioning '{key}': {'yes' if key in out.lower() else 'none listed'}")
        cli("check", ["--model", "exmr", "--json"])
    say("\nAll set." if ok else "\nSee references/setup.md for each missing piece (installing RGB MoCap, its models, AMD cards).")
    if not (KC_HOME / "scripts" / "audit.py").exists():
        say("keyframe-coach isn't installed: `python mocap.py init <ws>` installs this skill's bundled copy (MIT).")


# ----------------------------------------------------------------------------------------------------------------- init
def init(args):
    ws = Path(args[0]).resolve()
    ws.mkdir(parents=True, exist_ok=True)
    src = SKILL / "workspace"
    for f in src.rglob("*"):
        if f.is_file():
            to = ws / f.relative_to(src)
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, to)
    for sub in ("work/mocap/clips", "work/mocap/projects", "out/Kling-cinematic", "art/motion/2026-12-01-rgbmocap"):
        (ws / sub).mkdir(parents=True, exist_ok=True)
    # keyframe-coach (bundled, MIT): the workspace's copy, and ~/.claude/skills where the polish scripts look for it
    for kc in (ws / ".claude" / "skills" / "keyframe-coach", KC_HOME):
        if not (kc / "scripts" / "audit.py").exists():
            shutil.copytree(SKILL / "keyframe-coach", kc, dirs_exist_ok=True)
            if (kc / "KEYFRAME-COACH.md").exists() and not (kc / "SKILL.md").exists():
                (kc / "KEYFRAME-COACH.md").rename(kc / "SKILL.md")
            say("keyframe-coach installed at", kc)
    rigs = ws / "art" / "motion" / "2026-12-01-parkour" / "plain-rigs.blend"
    rigs.parent.mkdir(parents=True, exist_ok=True)
    if not rigs.exists():
        blender("--python", SKILL / "scripts" / "make_rigs.py", "--", SKILL / "assets" / "rig_spec.json", rigs)
    say("workspace ready:", ws)


# -------------------------------------------------------------------------------------------------------------- capture
def capture(args):
    import numpy as np
    ws, video, take = Path(args[0]).resolve(), Path(args[1]).resolve(), args[2]
    model, camera = opt(args, "--model", "exmr"), opt(args, "--camera", "static")
    person, tracker, prompt = opt(args, "--person", "1"), opt(args, "--tracker", "sam31"), opt(args, "--prompt", "person")
    d = take_dir(ws, take)
    d.mkdir(parents=True, exist_ok=True)
    clip = ws / "work" / "mocap" / "clips" / f"{take}{video.suffix}"
    if clip != video:
        shutil.copy2(video, clip)
    proj = ws / "work" / "mocap" / "projects" / f"{take}-{model}"
    opts = [clip, "--model", model, "--project", proj, "--find-person", "--person", person, "--camera", camera,
            "--compute", "low_memory", "--mode", "flat", "--auto-floor", "--foot-lock", "--json"]
    if camera == "moving":
        opts += ["--camera-interval", "10"]
    if tracker == "sam31":  # SAM 3.1 holds a person through blur and flips; the prompt "mannequin" finds nobody
        opts += ["--tracker", "sam31", "--sam31-prompt", prompt]
    for attempt in range(3):  # Resource Safety stops a job when Windows runs low; finished stages are reused
        cli("reconstruct", opts)
        if list(proj.rglob("corrected_initial_motion.bvh")) or list(proj.rglob("initial_motion.bvh")):
            break
        say(f"reconstruct attempt {attempt + 1} left no motion: running it again")
    corrected = list(proj.rglob("corrected_initial_motion.bvh"))
    if not corrected and list(proj.rglob("initial_motion.bvh")):
        cli("correct", [proj, "--model", model, "--person", person, "--mode", "flat", "--auto-floor", "--foot-lock",
                        "--preset", "normal", "--json"])
        corrected = list(proj.rglob("corrected_initial_motion.bvh"))
    if not corrected:
        raise SystemExit("no take came out: see references/capture.md, 'When the capture fails'")
    b = max(corrected, key=lambda f: f.stat().st_size)
    t = b.parent
    lo, hi = map(int, t.name.split("_")[:2])
    obs = np.load(t / "tracking.npz")["observed"].astype(bool).ravel()
    inp = proj / model / "input.mp4"

    def probe(entry):
        return sp.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", f"stream={entry}",
                                "-of", "csv=p=0", str(inp)]).decode().strip()
    n = int(probe("nb_frames"))
    num, den = probe("r_frame_rate").split("/")
    rate = float(num) / float(den)
    srcinfo = rd(proj / "project.json")["source"]
    allobs = np.zeros(n, bool)
    allobs[lo:hi] = obs[lo:hi] if len(obs) == n else obs[:hi - lo]
    srcobs = allobs[np.minimum(n - 1, np.round(np.arange(srcinfo["frames"]) * rate / srcinfo["fps"]).astype(int))]
    gaps = np.diff(np.r_[0, ~srcobs, 0].astype(int))
    source_gaps = [[int(a), int(z) - 1] for a, z in zip(np.where(gaps == 1)[0], np.where(gaps == -1)[0])]
    cs = [[], [], [], []]
    for j, a, z in np.load(t / "corrected_initial_contacts.npz")["automatic"]:
        cs[int(j)].append([int(a), int(z)])
    (d / "contacts.json").write_text(json.dumps(dict(automatic=cs, fps=rate)))
    bvh = b
    if model == "exmr":  # its own BVH is in centimetres with its own joint names: RGB MoCap's export is the unified skeleton
        bvh = d / "exmr-motion.bvh"
        cli("export", [proj, "--model", "exmr", "--person", person, "--format", "bvh", "--overwrite", "--output", bvh,
                       "--json"])
        if not bvh.exists():
            raise SystemExit("RGB MoCap's BVH export of the ExMR take failed")
    meta = dict(name=take.replace("-", " ").replace("_", " ").title(), id=f"{take}-{model}", source=str(clip),
                mode=camera, project=str(proj), bvh=str(bvh), offset=lo / rate, duration=(hi - lo) / rate, rate=rate,
                srcinfo=srcinfo, source_gaps=source_gaps, observed=int(obs.sum()), total=len(obs), model=model)
    (d / "capture.json").write_text(json.dumps(meta, indent=2))
    say(f"CAPTURED {take}: capture frames {lo}-{hi} at {rate:g} fps, {int(obs.sum())} of {len(obs)} tracked; "
        f"untracked stretches of the video (its frames): {source_gaps or 'none'}")


# ----------------------------------------------------------------------------------------------------------------- bake
def bake(args):
    ws, take = Path(args[0]).resolve(), args[1]
    d = take_dir(ws, take)
    c = rd(d / "capture.json")
    raw = ws / "art" / "motion" / "2026-12-01-rgbmocap" / c["id"] / (c["id"] + ".blend")
    if not raw.exists():  # onto the plain R15 and R6 (the keyer), with RGB MoCap's foot contacts
        run([sys.executable, "-P", ws / "tools/motion/combos/rgbmocap.py", c["id"], c["bvh"], c["source"], c["offset"],
             c["offset"] + c["duration"], "--contacts", d / "contacts.json", "--no-render"], cwd=ws)
    if not (d / "qa.json").exists():  # R15 polish and planted soles, then the older R6 (legs 60%, arms 50%)
        blender("-P", ws / "work/mocap/kling/bake_cine.py", "--", take, cwd=ws)
    final = next(d.glob("* - R6 L60 A50.blend"), None)
    if final is None:
        raise SystemExit("the bake left no '<name> - R6 L60 A50.blend': see its output above")
    lying = opt(args, "--lying", "none")
    if lying != "none":  # bodies that tip over: R6 limbs back to plain R6 past the tilt
        t0, t1 = (opt(args, "--tilt", "35,60")).split(",")
        blender(final, "-P", ws / "work/mocap/kling/r6_lying_fix.py", "--", *(["--arms"] if lying == "arms" else []),
                "--tilt0", t0, "--tilt1", t1)
    follow = Path(str(final).replace(" - R6 L60 A50.blend", " - R6 follow.blend"))
    if opt(args, "--r6", "follow") == "follow":  # tops as elbows and knees, read from the finished R15 (needs no --lying)
        blender(final, "--python-exit-code", "1", "-P", ws / "work/r6_follow/r6_follow.py", "--", follow,
                "--much", opt(args, "--much", "0.8"), "--straight", opt(args, "--straight", "35,45"), "--over", opt(args, "--over", "0.35"))
        final = follow
    elif follow.exists():  # --r6 share: later steps take the older scene
        follow.unlink()
    say("BAKED", final)
    say((d / "qa.json").read_text())
    if human(final, d / "human-limits.json"):
        say("Not finished: a joint is past what a person can do. Fix it at its source (references/human-limits.md), then bake again.")


# ------------------------------------------------------------------------------------------------------------ mannequin
def mannequin(args):
    ws, take = Path(args[0]).resolve(), args[1]
    d = take_dir(ws, take)
    c = rd(d / "capture.json")
    fbx = d / "mannequin" / f"{c['name']} - Manny.fbx"
    if fbx.exists():
        say("MANNY", fbx)
        return fbx
    fbx.parent.mkdir(parents=True, exist_ok=True)
    model = c.get("model", "flowhmr")
    if model == "flowhmr":  # takes made before an RGB MoCap update have stale scene cameras: its own worker rebuilds them
        flow = Path(c["project"]) / "flowhmr"
        code = (f"import sys; sys.path.insert(0, r'{RGB}'); from pathlib import Path\n"
                f"from mocap.runtime_registry import activate; activate(Path(r'{RGB}'), 'flow')\n"
                "from mocap import flow_backend; flow_backend.activate()\n"
                f"from mocap import scene_camera; sys.argv = ['scene', r'{flow}']; sys.exit(scene_camera.main())")
        run([RGB / "runtime" / "python.exe", "-I", "-X", "utf8", "-B", "-c", code], cwd=RGB, check=False)
    cli("export", [c["project"], "--model", model, "--person", "1", "--format", "fbx", "--fbx-profile", "ue5_mannequin",
                   "--ue5-target", "manny", "--include-mesh", "--overwrite", "--output", fbx, "--json"])
    if not fbx.exists():
        raise SystemExit("RGB MoCap's mannequin export failed: see references/capture.md")
    say("MANNY", fbx)
    return fbx


AUDIT_EXPR = ("exec(open(r'{audit}').read())\n"
              "for arm, feet in (('R15', ['LeftFoot', 'RightFoot']), ('R6', ['Left Leg', 'Right Leg'])):\n"
              "    print('=== ' + arm)\n"
              "    try:\n"
              "        audit(arm, engine='roblox', loop=False, feet=feet)\n"
              "    except Exception as e:\n"
              "        print('audit failed:', e)\n")


def coach(blend, out_txt):
    audit = SKILL / "keyframe-coach" / "scripts" / "audit.py"
    out = blender(blend, "--python-expr", AUDIT_EXPR.format(audit=audit), quiet=True, check=False)
    keep = [l for l in out.splitlines() if l.startswith(("===", "Audit", "INTERPOLATION", "OVERLAP", "FOOT", "FEET",
                                                          "SCALE", "LOOP", "TWIN", "audit failed", "No ", "OK"))]
    Path(out_txt).write_text("\n".join(keep), encoding="utf-8")
    say("\n".join(keep))


def human(blend, out_json):
    """Is every joint, in every frame, somewhere a person could hold it? On by default: after the bake, the figures, the weapon and in check.
    Gives back how many joints are broken; a take with one isn't finished (references/human-limits.md)."""
    out = blender(blend, "-P", SKILL / "scripts" / "human_limits.py", "--", "--only-print", "--json", out_json, quiet=True, check=False)
    lines = [l for l in out.splitlines() if l.startswith("HUMAN")]
    say("\n".join(lines) or "HUMAN: the check itself failed:\n" + out[-800:])
    if not lines:
        return 1
    return sum(x["broken"] for r in rd(out_json).values() for x in r.get("findings", []))


def twitches(blend, out_json):
    """Limbs that snap, flick aside for one frame or run wild between two: told, not judged, since a capture's quick moves can look like one
    (references/twitches.md)."""
    out = blender(blend, "-P", SKILL / "scripts" / "twitch_check.py", "--", "--only-print", "--json", out_json, quiet=True, check=False)
    lines = [l for l in out.splitlines() if l.startswith(("TWITCH", "  snap", "  flick", "  between", "  and "))]
    say("\n".join(lines) or "TWITCH: the check itself failed:\n" + out[-800:])


# -------------------------------------------------------------------------------------------------------------- figures
def figures(args):
    ws, take = Path(args[0]).resolve(), args[1]
    d = take_dir(ws, take)
    c = rd(d / "capture.json")
    fbx = mannequin([ws, take])
    mode = "test" if "--test" in args else "full"
    out = d / "figures"
    final = scene_of(d)
    log = blender(final, "-P", ws / "work/mocap/kling/figures_apply.py", "--", fbx, out, mode,
                  *(["--follow"] if "--follow" in args else []), cwd=ws, quiet=True)
    (out / "figures.log").write_text(log, encoding="utf-8")
    say("\n".join(l for l in log.splitlines() if any(k in l for k in ("MANNY", "SAVED", "RENDERED", "DONE", "Error", "Traceback"))))
    if mode == "full":
        run([sys.executable, "-P", ws / "work/mocap/kling/compose_weapon.py", out, c["source"], c["name"], ""], cwd=ws)
        blend = next(out.glob("* - with Unreal mannequin.blend"))
        coach(blend, out / "coach-audit.txt")
        human(blend, out / "human-limits.json")


# --------------------------------------------------------------------------------------------------------------- weapon
def weapon(args):
    ws, take = Path(args[0]).resolve(), args[1]
    extra = args[args.index("--") + 1:] if "--" in args else []
    args = args[:args.index("--")] if "--" in args else args
    d = take_dir(ws, take)
    c = rd(d / "capture.json")
    out = d / "weapon"
    out.mkdir(parents=True, exist_ok=True)
    K = ws / "work/mocap/kling"
    sam = ws / "work/mocap/kling/keypoints" / f"{take}.npz"
    if not sam.exists():  # RGB MoCap's SAM 3D Body over every frame: both hands' 2D and 3D keypoints
        sam.parent.mkdir(parents=True, exist_ok=True)
        run([RGB / "runtime" / "python.exe", "-I", "-X", "utf8", K / "sam_keypoints.py", c["source"], c["project"], sam],
            cwd=K)
    fit = out / "weapon-fit.json"
    if not fit.exists():  # the weapon's direction in every frame of the video
        run([sys.executable, "-P", K / "weapon_fit.py", c["project"], c["source"], out, "--sam", sam,
             "--kind", opt(args, "--kind", "blade"), "--length", opt(args, "--length", "1.0"),
             "--keys", opt(args, "--keys", ""), "--check", "0,24,48,72,96,120,144,168,192,216"], cwd=K)
    fbx = mannequin([ws, take])
    mode = "test" if "--test" in args else "full"
    final = scene_of(d)
    label = opt(args, "--label", Path(opt(args, "--weapon")).stem.replace("_", " ").title())
    log = blender(final, "-P", K / "weapon_apply.py", "--", opt(args, "--weapon"), opt(args, "--paint"), fit, out, label,
                  mode, *extra, "--manny", fbx, cwd=ws, quiet=True, check=False)
    (out / "apply.log").write_text(log, encoding="utf-8")
    say("\n".join(l for l in log.splitlines() if any(k in l for k in ("APPLY", "EDGE", "CLEAR", "FINAL", "MAGAZINE", "STEADY", "POLISH", "SAVED", "DONE", "Error", "Traceback"))))
    if "DONE" not in log:
        raise SystemExit("the weapon pass failed: see apply.log")
    if mode == "full":
        run([sys.executable, "-P", K / "compose_weapon.py", out, c["source"], c["name"], label], cwd=ws)
        blend = next(out.glob("* - with *.blend"))
        coach(blend, out / "coach-audit.txt")
        human(blend, out / "human-limits.json")
        grip = [] if "--grip-at" not in extra else ["--grip-at", extra[extra.index("--grip-at") + 1]]
        say(blender(blend, "-P", K / "stab_check.py", "--", *grip, "--json", out / "stab-check.json", quiet=True,
                    check=False).split("STAB", 1)[-1][:900])
        say(blender(blend, "-P", K / "shake_check.py", "--", "--json", out / "shake-check.json", quiet=True, check=False)[-1500:])


# ---------------------------------------------------------------------------------------------------------------- check
def check(args):
    ws, take = Path(args[0]).resolve(), args[1]
    d = take_dir(ws, take)
    c = rd(d / "capture.json")
    raw = ws / "art" / "motion" / "2026-12-01-rgbmocap" / c["id"] / (c["id"] + ".blend")
    C = ws / "tools/motion/combos"
    if raw.exists():  # teleports, frame-to-frame jumps and parts through each other, on the keyed rigs
        say(blender(raw, "-P", C / "clip_check.py", quiet=True, check=False)[-1200:])
        say("\n".join(l for l in blender(raw, "-P", C / "jump_check.py", quiet=True, check=False).splitlines() if l.startswith("JUMP")))
    broken = 0
    for blend in [scene_of(d)] + list(d.glob("*/* - with *.blend")):
        say("== keyframe-coach audit:", blend.name)
        coach(blend, blend.parent / "coach-audit.txt")
        say("== human limits:", blend.name)
        broken += human(blend, blend.parent / "human-limits.json")
        say("== twitches:", blend.name)
        twitches(blend, blend.parent / "twitches.json")
    if broken:
        raise SystemExit(f"{broken} broken: no person could hold that. The take isn't finished (references/human-limits.md)")


# ---------------------------------------------------------------------------------------------------------------- clean
def clean(args):
    """One figure alone, transparent, 1080 x 1080 at 30 fps: PNG frames, then a VP9 WebM with alpha (checked)."""
    ws, take = Path(args[0]).resolve(), args[1]
    d = take_dir(ws, take)
    rig = opt(args, "--rig", "R15")
    src = opt(args, "--from", "figures")
    blend = (scene_of(d) if src == "take" else next((d / src).glob("* - with *.blend")))
    out = d / "clean"
    frames = out / f"{rig}-frames"
    view = opt(args, "--view", "chapter")
    blender(blend, "-P", ws / "work/mocap/kling/video_render.py", "--", "--rig", rig, "--out", frames, "--view", view,
            "--cam-json", out / "camera.json", *(["--follow"] if "--follow" in args else []), cwd=ws)
    webm = out / f"{rig}.webm"
    run(["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-i", frames / "%04d.png", "-c:v", "libvpx-vp9", "-pix_fmt",
         "yuva420p", "-crf", "18", "-b:v", "0", "-row-mt", "1", "-cpu-used", "4", "-auto-alt-ref", "0", webm])
    check_png = out / f"{rig}-alpha-check.png"  # decoded with libvpx-vp9: ffmpeg's own VP9 decoder drops the alpha
    run(["ffmpeg", "-v", "error", "-y", "-c:v", "libvpx-vp9", "-i", webm, "-frames:v", "1", check_png])
    from PIL import Image
    a = Image.open(check_png)
    ok = a.mode == "RGBA" and a.getchannel("A").getextrema()[0] < 10
    a.close()
    check_png.unlink()
    if not ok:
        raise SystemExit(f"{webm} lost its alpha")
    if "--keep-frames" not in args:
        shutil.rmtree(frames)
    say("CLEAN", webm)


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        raise SystemExit(__doc__)
    cmds = dict(setup=setup, init=init, capture=capture, bake=bake, mannequin=mannequin, figures=figures, weapon=weapon,
                check=check, clean=clean)
    cmds[sys.argv[1]](sys.argv[2:])
