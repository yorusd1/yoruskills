"""The Unreal side, from outside: finds the engine, builds the plugin once, and runs jobs in an editor nobody sees."""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
HOME = Path(os.environ.get("N2R_HOME", Path.home() / ".n2r"))
CONFIG = HOME / "config.json"
EXE = "Engine/Binaries/Win64/UnrealEditor.exe" if os.name == "nt" else "Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"


def config(**new):
    had = json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.exists() else {}
    if new:
        had.update({k: v for k, v in new.items() if v is not None})
        HOME.mkdir(parents=True, exist_ok=True)
        CONFIG.write_text(json.dumps(had, indent=1), encoding="utf-8")
    return had


def engines():
    """Every Unreal this computer's launcher knows, newest first: {version: folder}."""
    found = {}
    for note in (Path(os.environ.get("ProgramData", "C:/ProgramData")) / "Epic/UnrealEngineLauncher/LauncherInstalled.dat",
                 Path.home() / "Library/Application Support/Epic/UnrealEngineLauncher/LauncherInstalled.dat"):
        if note.exists():
            for item in json.loads(note.read_text(encoding="utf-8")).get("InstallationList", []):
                if item.get("AppName", "").startswith("UE_"):
                    found[item["AppName"][3:]] = item["InstallLocation"]
    for folder in Path("C:/Program Files/Epic Games").glob("UE_*") if os.name == "nt" else []:
        found.setdefault(folder.name[3:], str(folder))
    found = {v: f for v, f in found.items() if (Path(f) / EXE).exists()}
    return dict(sorted(found.items(), key=lambda p: [int(x) for x in p[0].split(".") if x.isdigit()], reverse=True))


def engine_of(project):
    """The engine a project asks for."""
    want = json.loads(Path(project).read_text(encoding="utf-8-sig")).get("EngineAssociation", "")
    have = engines()
    if want in have:
        return have[want], want
    if have:
        version = next(iter(have))
        return have[version], version
    raise SystemExit("No Unreal Engine was found. Say where it is: --engine \"<folder that holds Engine>\"")


def version_of(engine):
    """The version an engine's own folder says it is."""
    note = Path(engine) / "Engine/Build/Build.version"
    if not note.exists():
        raise SystemExit("%s doesn't hold an Unreal Engine (no Engine/Build/Build.version)" % engine)
    v = json.loads(note.read_text(encoding="utf-8"))
    return "%d.%d" % (v["MajorVersion"], v["MinorVersion"])


def no_spaces(path):
    """Unreal cuts a script's path at its first space, so what it runs stands in a folder without one."""
    return path if " " not in str(path) else Path(Path(path).anchor or "C:/") / "n2r" / Path(path).name


def build(engine, version):
    """Packages the plugin for this engine: needs Visual Studio's C++ tools, a few minutes, and only happens once for each version."""
    out = no_spaces(HOME / ("plugin-" + version))
    ready = out / "NiagaraToRoblox.uplugin"
    source = SKILL / "engine" / "NiagaraToRoblox"
    mark = out / "source.txt"
    stamp = str(sum(int(f.stat().st_mtime) for f in source.rglob("*") if f.is_file()))
    if ready.exists() and mark.exists() and mark.read_text() == stamp:
        return ready
    copy = no_spaces(HOME / "source") / "NiagaraToRoblox"
    shutil.rmtree(copy, ignore_errors=True)
    shutil.copytree(source, copy)
    tool = Path(engine) / ("Engine/Build/BatchFiles/RunUAT" + (".bat" if os.name == "nt" else ".sh"))
    print("building the plugin for Unreal %s (a few minutes, once)" % version, flush=True)
    log = HOME / "build.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "w", encoding="utf-8", errors="replace") as f:
        code = subprocess.run([str(tool), "BuildPlugin", "-Plugin=%s" % (copy / "NiagaraToRoblox.uplugin"), "-Package=%s" % out,
                               "-TargetPlatforms=" + ("Win64" if os.name == "nt" else "Mac"), "-Rocket"], stdout=f, stderr=subprocess.STDOUT).returncode
    if code or not ready.exists():
        tail = [l for l in log.read_text(encoding="utf-8", errors="replace").splitlines() if "error" in l.lower()][:12]
        raise SystemExit("The plugin didn't build (%s):\n%s" % (log, "\n".join(tail)))
    mark.write_text(stamp)
    return ready


def run(steps, name="job"):
    """Runs steps ([{do, system, settings}]) inside the editor, hidden, and gives back what it said. The project isn't changed."""
    c = config()
    if "project" not in c:
        raise SystemExit("First: python n2r.py setup --project \"<your project>.uproject\"")
    work = no_spaces(HOME / "jobs")
    work.mkdir(parents=True, exist_ok=True)
    job = work / ("%s.json" % name)
    said = job.with_suffix(".said.json")
    said.unlink(missing_ok=True)
    job.write_text(json.dumps({"steps": steps}, indent=1), encoding="utf-8")
    script = work / "in_unreal.py"
    shutil.copyfile(HERE / "in_unreal.py", script)
    started = time.time()
    extra = dict(creationflags=subprocess.CREATE_NO_WINDOW) if os.name == "nt" else {}
    code = subprocess.run([str(Path(c["engine"]) / EXE), c["project"], "-ExecutePythonScript=" + script.as_posix(), "-PLUGIN=" + str(c["plugin"]),
                           "-EnablePlugins=NiagaraToRoblox,PythonScriptPlugin,EditorScriptingUtilities", "-nosplash", "-unattended", "-nosound",
                           "-RenderOffscreen", "-NoCrashDialog", "-NoLiveCoding", "-NoTextureStreaming", "-NoAssetRegistryCacheWrite", "-NoScreenMessages",
                           "-NoShaderWorkerDebugInfo", "-NoLoadingScreen"] + (["-d3d12"] if os.name == "nt" else []),
                          env=dict(os.environ, N2R_JOB=str(job)), **extra).returncode
    if not said.exists():
        raise SystemExit("Unreal ended (code %s) before it ran the job. Its log: %s" % (code, Path(c["project"]).parent / "Saved/Logs"))
    out = json.loads(said.read_text(encoding="utf-8"))
    if not out["done"]:
        print(json.dumps(out, indent=1)[-4000:])
        raise SystemExit("The job stopped inside Unreal (exit code %s)." % code)
    print("Unreal finished in %d s" % (time.time() - started), flush=True)
    return out
