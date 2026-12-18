"""Runs INSIDE the Unreal editor, started by n2r.py. It reads the job the N2R_JOB environment variable points at, calls the plugin, and
writes what came of it beside the job. Nothing in the project is saved: the plugin works on a copy of the system, in memory."""
import json
import os
import traceback
from pathlib import Path

import unreal

JOB = Path(os.environ["N2R_JOB"])
job = json.loads(JOB.read_text(encoding="utf-8"))
said = {"done": False}


def load(path):
    system = unreal.load_asset(path)
    if not isinstance(system, unreal.NiagaraSystem):
        raise RuntimeError("%s is not a Niagara system of this project" % path)
    return system


try:
    tools = unreal.N2RLibrary
    for step in job["steps"]:
        do = step["do"]
        if do == "list":
            found = unreal.AssetRegistryHelpers.get_asset_registry().get_assets_by_class(
                unreal.TopLevelAssetPath("/Script/Niagara", "NiagaraSystem"), True)
            said["systems"] = sorted(str(a.package_name) for a in found if not str(a.package_name).startswith("/Niagara/"))
        elif do == "console":
            unreal.SystemLibrary.execute_console_command(None, step["line"])
        elif do == "describe":
            said["describe"] = json.loads(tools.describe(load(step["system"])))
        else:
            work = getattr(tools, do)  # film, bake
            said.setdefault(do, []).append(json.loads(work(load(step["system"]), step["settings"])))
        JOB.with_suffix(".said.json").write_text(json.dumps(said, indent=1), encoding="utf-8")
    said["done"] = True
except Exception:
    said["error"] = traceback.format_exc()
JOB.with_suffix(".said.json").write_text(json.dumps(said, indent=1), encoding="utf-8")
unreal.SystemLibrary.quit_editor()
