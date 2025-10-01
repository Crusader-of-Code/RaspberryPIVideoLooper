#!/usr/bin/env python3
"""
autoplay.py — Raspberry Pi video kiosk
- Autoplays one file or all videos in a folder using cvlc (fullscreen, loop, no OSD)
- Runs for DURATION_SECONDS, then optionally shuts down or reboots.

Tested on Raspberry Pi OS with VLC installed: sudo apt-get install -y vlc
NOTE: this was made originally for a Raspberry PI zero 2w. works, but a bit slow due to hardware.
"""

import os
import sys
import time
import glob
import signal
import subprocess
from pathlib import Path

# === CONFIG ===
# Path to a single file OR a directory containing videos
MEDIA_PATH = Path("/home/pi/Videos")   # e.g., "/home/pi/Videos" or "/home/pi/Videos/intro.mp4"
DURATION_SECONDS = 180                 # play window (e.g., 3 minutes)
ACTION_ON_END = "shutdown"             # "shutdown", "reboot", or "none"

CVLC = "/usr/bin/cvlc"                 # path to cvlc
CVLC_ARGS = [
    "--fullscreen",
    "--loop",
    "--no-osd",
    "--no-video-title-show",
    "--quiet",
]

# === HELPERS ===
def collect_media(path: Path):
    if path.is_dir():
        # common video extensions
        exts = ("*.mp4", "*.mkv", "*.mov", "*.avi", "*.webm")
        files = []
        for ext in exts:
            files.extend(sorted(path.glob(ext)))
        return [str(f) for f in files]
    elif path.is_file():
        return [str(path)]
    else:
        return []

def launch_vlc(playlist):
    cmd = [CVLC, *CVLC_ARGS, *playlist]
    return subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, preexec_fn=os.setsid)

def stop_vlc(proc):
    if proc and proc.poll() is None:
        # Send SIGTERM to the whole process group (clean exit)
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)

def final_action(action: str):
    if action == "shutdown":
        os.system("sudo /sbin/shutdown -h now")
    elif action == "reboot":
        os.system("sudo /sbin/shutdown -r now")

def main():
    playlist = collect_media(MEDIA_PATH)
    if not playlist:
        print(f"[autoplay] No media found at: {MEDIA_PATH}", file=sys.stderr)
        sys.exit(1)

    print(f"[autoplay] Starting VLC for {len(playlist)} item(s).")
    proc = launch_vlc(playlist)

    try:
        time.sleep(DURATION_SECONDS)
    except KeyboardInterrupt:
        pass
    finally:
        print("[autoplay] Stopping VLC…")
        stop_vlc(proc)
        if ACTION_ON_END in {"shutdown", "reboot"}:
            print(f"[autoplay] Performing: {ACTION_ON_END}")
            final_action(ACTION_ON_END)

if __name__ == "__main__":
    main()