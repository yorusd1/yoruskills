"""The Studio side, from outside: where Studio reads files from, and filming its window as it is drawn (no click, no focus)."""
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

CELL, BITS = 4, 14  # Stage.luau's number: squares of 4 pixels; one white, one black, then 12 bits


def content():
    """<Studio>/content/n2r: what lies there Studio reads as rbxasset://n2r/... (nothing is uploaded; a Studio update clears it)."""
    if os.name != "nt":
        base = Path("/Applications/RobloxStudio.app/Contents/Resources/content")
    else:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process RobloxStudioBeta -ErrorAction SilentlyContinue | Select-Object -First 1).Path"],
                           capture_output=True, text=True).stdout.strip()
        if not r:
            found = list((Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local")) / "Roblox/Versions").glob("*/RobloxStudioBeta.exe"))
            if not found:
                raise SystemExit("Roblox Studio wasn't found on this computer")
            r = str(max(found, key=lambda p: p.stat().st_mtime))
        base = Path(r).parent / "content"
    out = base / "n2r"
    out.mkdir(exist_ok=True)
    return out


def as_picture(text, path):
    """Studio opens no text files, but it opens pictures: the text's bytes as the colours of one."""
    raw = text.encode("utf-8")
    raw = len(raw).to_bytes(4, "little") + raw
    side = 1
    while side * side * 3 < len(raw):
        side *= 2
    if side > 1024:
        raise ValueError("too long for one picture")
    raw += bytes(side * side * 3 - len(raw))
    Image.fromarray(np.frombuffer(raw, np.uint8).reshape(side, side, 3)).save(path)


def window(title):
    import ctypes
    from ctypes import wintypes
    user = ctypes.windll.user32
    user.SetProcessDPIAware()
    out = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(h, _):
        if user.IsWindowVisible(h):
            n = user.GetWindowTextLengthW(h)
            b = ctypes.create_unicode_buffer(n + 1)
            user.GetWindowTextW(h, b, n + 1)
            if "roblox studio" in b.value.lower() and title.lower() in b.value.lower():
                out.append((h, b.value))
        return True

    user.EnumWindows(each, 0)
    if not out:
        raise SystemExit("No Roblox Studio window%s is open" % (" called " + title if title else ""))
    if len(out) > 1:
        raise SystemExit("Several Studio windows are open, say which with --window: " + " | ".join(t for _, t in out))
    return out[0][0]


def awake(on=True):
    """Studio draws nothing while the screen is asleep (behind other windows it goes on drawing): holds the screen awake while this runs."""
    import ctypes
    ctypes.windll.kernel32.SetThreadExecutionState(ctypes.c_uint32(0x80000003 if on else 0x80000000))


def view_of(raw):
    """The viewport's rectangle: the stage fills it with pure magenta for a moment."""
    hit = (raw[:, :, 2] > 250) & (raw[:, :, 1] < 5) & (raw[:, :, 0] > 250)
    if hit.mean() < .05:
        return None
    rows, cols = np.nonzero(hit.mean(1) > .2)[0], np.nonzero(hit.mean(0) > .2)[0]
    return int(cols[0]), int(rows[0]), int(cols[-1] - cols[0] + 1), int(rows[-1] - rows[0] + 1)


def grab(folder, count, title="", seconds=600):
    """Saves every moment Stage:film shows once, by its own number. Run again for the same folder, it fills in what is missing."""
    try:
        from windows_capture import WindowsCapture
    except ImportError:
        raise SystemExit("Filming Studio's window needs one package: pip install windows-capture")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    kept = {int(p.stem[1:]) for p in folder.glob("f*.png")}
    seen, state, done = {}, {"view": None, "armed": False}, threading.Event()
    handle = window(title)
    import ctypes
    if ctypes.windll.user32.IsIconic(ctypes.c_void_p(handle)):
        ctypes.windll.user32.ShowWindow(ctypes.c_void_p(handle), 4)     # (minimised it draws nothing: shown again, without taking the keyboard)
    awake()
    with ThreadPoolExecutor(8) as pool:
        cap = WindowsCapture(cursor_capture=False, draw_border=False, window_hwnd=handle, minimum_update_interval=4)

        @cap.event
        def on_frame_arrived(frame, control):
            if done.is_set():
                return
            raw = frame.frame_buffer
            found = view_of(raw[::1]) if not state["armed"] else None
            if found:
                state["view"] = found
                return
            if not state["view"]:
                return
            x, y, w, h = state["view"]
            c = [int(raw[y + CELL // 2, x + CELL * i + CELL // 2, :3].mean()) for i in range(BITS)]
            if c[0] < 200 or c[1] > 55:
                return
            n = sum((v > 127) << i for i, v in enumerate(c[2:]))
            if n == 4095:
                if state["armed"] and seen:
                    done.set()
                return
            state["armed"] = True
            if n >= count or n in kept:
                return
            seen[n] = seen.get(n, 0) + 1
            if seen[n] >= 2:   # (the second time it is drawn: the first can still be half the moment before)
                kept.add(n)
                picture = np.ascontiguousarray(raw[y:y + h, x:x + w, 2::-1]).copy()
                picture[:CELL + 2, :CELL * BITS + 4] = picture[CELL + 2:2 * CELL + 4, :CELL * BITS + 4][::-1]
                pool.submit(lambda a, p: Image.fromarray(a).save(p, compress_level=1), picture, folder / ("f%05d.png" % n))

        @cap.event
        def on_closed():
            done.set()

        control = cap.start_free_threaded()
        print("ready: now run shared.N2R.Film in Studio", flush=True)
        done.wait(seconds)
        control.stop()
    awake(False)
    missing = [n for n in range(count) if n not in kept]
    if not state["view"]:
        print("Studio's window never showed the stage. Did shared.N2R.Film run while this was waiting? If it did, Studio isn't "
              "drawing: the screen is asleep (move the mouse) or the window is minimised.")
    print("%d of %d moments%s" % (count - len(missing), count, "" if not missing else "; missing %s: film again, it fills them in" % missing[:20]))
    return missing
