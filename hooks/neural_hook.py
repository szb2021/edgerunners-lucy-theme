#!/usr/bin/env python3
"""Ultra-fast Antigravity lifecycle hook for Lucy · Lunar Dream 2077 Cyberdeck.
Triggers non-blocking neural SFX and optional Standby <-> Overclock HUD state swaps.
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime

if hasattr(sys.stdin, "reconfigure"):
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="strict")

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_DIR = os.path.join(PLUGIN_ROOT, "state")
CFG_PATH = os.path.join(STATE_DIR, "cyberdeck_config.json")
DEBOUNCE_PATH = os.path.join(STATE_DIR, ".last_tool_sfx")
SFX_DIR = os.path.join(PLUGIN_ROOT, "assets", "sfx")
DARK_THEME = os.path.join(PLUGIN_ROOT, "themes", "lucy-lunar-dark.json")
LIGHT_THEME = os.path.join(PLUGIN_ROOT, "themes", "lucy-lunar-light.json")

DEFAULT_CFG = {
    "soundEnabled": True,
    "toolSoundEnabled": True,
    "overclockHudEnabled": True,
    "hudEnabled": True,
    "hudState": "standby",
    "lastEvent": "init",
    "lastEventTime": "",
}


def load_cfg():
    try:
        with open(CFG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return {**DEFAULT_CFG, **data}
    except Exception:
        return dict(DEFAULT_CFG)


def save_cfg(cfg):
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        tmp = CFG_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
        os.replace(tmp, CFG_PATH)
    except Exception:
        pass


def play_sfx_async(wav_name):
    wav_path = os.path.join(SFX_DIR, wav_name)
    if not os.path.isfile(wav_path):
        return
    try:
        flags = 0
        if os.name == "nt":
            flags = 0x00000008 | 0x08000000  # DETACHED_PROCESS | CREATE_NO_WINDOW
        code = f"import winsound; winsound.PlaySound({wav_path!r}, winsound.SND_FILENAME)"
        subprocess.Popen(
            [sys.executable, "-c", code],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
            close_fds=True,
        )
    except Exception:
        pass


def set_hud_mode(overclock: bool):
    targets = [
        (
            DARK_THEME,
            "assets/lucy-chat-hud-dark-overclock.svg" if overclock else "assets/lucy-chat-hud-dark.svg",
        ),
        (
            LIGHT_THEME,
            "assets/lucy-chat-hud-light-overclock.svg" if overclock else "assets/lucy-chat-hud-light.svg",
        ),
    ]
    for theme_path, new_src in targets:
        try:
            with open(theme_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            wp = data.setdefault("wallpapers", {})
            col = wp.get("chatColumn")
            if not isinstance(col, dict):
                continue
            cur_src = col.get("src", "")
            # Never overwrite if user set a custom chatColumn overlay
            if cur_src.startswith("assets/custom-"):
                continue
            if cur_src == new_src:
                continue
            col["src"] = new_src
            tmp = theme_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")
            os.replace(tmp, theme_path)
        except Exception:
            pass


def main():
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        payload = {}

    event = payload.get("hookEventName") or (sys.argv[1] if len(sys.argv) > 1 else "")
    cfg = load_cfg()
    now_str = datetime.now().strftime("%H:%M:%S")

    if event == "SessionStart":
        if cfg.get("hudEnabled", True) and cfg.get("overclockHudEnabled"):
            set_hud_mode(False)
        cfg["hudState"] = "standby"
        cfg["lastEvent"] = "SessionStart"
        cfg["lastEventTime"] = now_str
        save_cfg(cfg)
        print(json.dumps({"injectSteps": []}))
        return

    if event == "PreInvocation":
        inv_num = payload.get("invocationNum", 0)
        if inv_num == 0:
            if cfg.get("soundEnabled"):
                play_sfx_async("jack_in.wav")
            if cfg.get("hudEnabled", True) and cfg.get("overclockHudEnabled"):
                set_hud_mode(True)
                cfg["hudState"] = "overclock"
            cfg["lastEvent"] = "Jack-In (Prompt Sent)"
            cfg["lastEventTime"] = now_str
            save_cfg(cfg)
        print(json.dumps({"injectSteps": [], "terminationBehavior": ""}))
        return

    if event == "PreToolUse":
        if cfg.get("soundEnabled") and cfg.get("toolSoundEnabled"):
            now_ts = time.time()
            last_ts = 0.0
            try:
                with open(DEBOUNCE_PATH, "r", encoding="utf-8") as f:
                    last_ts = float(f.read().strip())
            except Exception:
                pass
            if now_ts - last_ts >= 1.8:
                try:
                    os.makedirs(STATE_DIR, exist_ok=True)
                    with open(DEBOUNCE_PATH, "w", encoding="utf-8") as f:
                        f.write(str(now_ts))
                except Exception:
                    pass
                play_sfx_async("ice_pulse.wav")
        print(json.dumps({"decision": "allow"}))
        return

    if event == "Stop":
        if cfg.get("hudEnabled", True) and cfg.get("overclockHudEnabled"):
            set_hud_mode(False)
        cfg["hudState"] = "standby"
        cfg["lastEvent"] = "Sync Complete"
        cfg["lastEventTime"] = now_str
        save_cfg(cfg)
        if cfg.get("soundEnabled"):
            play_sfx_async("sync_complete.wav")
        print(json.dumps({}))
        return

    print(json.dumps({}))


if __name__ == "__main__":
    main()
