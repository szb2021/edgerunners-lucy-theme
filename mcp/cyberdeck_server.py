#!/usr/bin/env python3
"""Zero-dependency Python 3.13 MCP App Server for Lucy · Lunar Dream 2077 Cyberdeck."""
import base64
import json
import os
import re
import shutil
import subprocess
import sys

if hasattr(sys.stdin, "reconfigure"):
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="strict")

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(PLUGIN_ROOT, "assets")
SFX_DIR = os.path.join(ASSETS_DIR, "sfx")
STATE_DIR = os.path.join(PLUGIN_ROOT, "state")
CFG_PATH = os.path.join(STATE_DIR, "cyberdeck_config.json")
DARK_THEME = os.path.join(PLUGIN_ROOT, "themes", "lucy-lunar-dark.json")
LIGHT_THEME = os.path.join(PLUGIN_ROOT, "themes", "lucy-lunar-light.json")
UI_HTML_PATH = os.path.join(PLUGIN_ROOT, "mcp", "cyberdeck_ui.html")
SDK_BUNDLE_PATH = os.path.join(PLUGIN_ROOT, "mcp", "ext-apps.bundle.mjs")

APP_URI = "ui://lucy-cyberdeck/app.html"
ALLOWED_EXTS = {".webp", ".png", ".jpg", ".jpeg", ".svg"}

DEFAULT_CFG = {
    "soundEnabled": True,
    "toolSoundEnabled": True,
    "overclockHudEnabled": True,
    "hudEnabled": True,
    "hudState": "standby",
    "lastEvent": "init",
    "lastEventTime": "",
    "savedHud": {},
}


def load_cfg():
    try:
        with open(CFG_PATH, "r", encoding="utf-8") as f:
            return {**DEFAULT_CFG, **json.load(f)}
    except Exception:
        return dict(DEFAULT_CFG)


def save_cfg(cfg):
    os.makedirs(STATE_DIR, exist_ok=True)
    tmp = CFG_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, CFG_PATH)


def load_theme(mode):
    path = DARK_THEME if mode == "dark" else LIGHT_THEME
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_theme(mode, data):
    path = DARK_THEME if mode == "dark" else LIGHT_THEME
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def play_sfx_async(wav_name):
    wav_path = os.path.join(SFX_DIR, wav_name)
    if not os.path.isfile(wav_path):
        return False
    flags = 0x00000008 | 0x08000000 if os.name == "nt" else 0
    code = f"import winsound; winsound.PlaySound({wav_path!r}, winsound.SND_FILENAME)"
    subprocess.Popen(
        [sys.executable, "-c", code],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=flags,
        close_fds=True,
    )
    return True


def set_hud_enabled(enabled: bool, cfg: dict):
    saved = cfg.setdefault("savedHud", {})
    oc = cfg.get("hudState") == "overclock"
    defaults = {
        "dark": {
            "src": "assets/lucy-chat-hud-dark-overclock.svg" if oc else "assets/lucy-chat-hud-dark.svg",
            "rendering": "auto",
            "opacity": 0.92,
        },
        "light": {
            "src": "assets/lucy-chat-hud-light-overclock.svg" if oc else "assets/lucy-chat-hud-light.svg",
            "rendering": "auto",
            "opacity": 0.90,
        },
    }
    for mode in ("dark", "light"):
        data = load_theme(mode)
        wp = data.setdefault("wallpapers", {})
        if not enabled:
            if "chatColumn" in wp:
                saved[mode] = wp.pop("chatColumn")
                save_theme(mode, data)
        else:
            prev = saved.get(mode) or defaults[mode]
            # Keep non-custom src synced with current standby/overclock state
            src = str(prev.get("src", defaults[mode]["src"]))
            if not src.startswith("assets/custom-"):
                src = defaults[mode]["src"]
            wp["chatColumn"] = {
                "src": src,
                "rendering": prev.get("rendering", "auto"),
                "opacity": prev.get("opacity", defaults[mode]["opacity"]),
            }
            save_theme(mode, data)
    cfg["hudEnabled"] = enabled


def set_hud_mode(overclock: bool):
    for mode, standby_src, oc_src in [
        ("dark", "assets/lucy-chat-hud-dark.svg", "assets/lucy-chat-hud-dark-overclock.svg"),
        ("light", "assets/lucy-chat-hud-light.svg", "assets/lucy-chat-hud-light-overclock.svg"),
    ]:
        data = load_theme(mode)
        col = data.setdefault("wallpapers", {}).get("chatColumn")
        if isinstance(col, dict) and not str(col.get("src", "")).startswith("assets/custom-"):
            col["src"] = oc_src if overclock else standby_src
            save_theme(mode, data)


def get_full_state():
    cfg = load_cfg()
    dark = load_theme("dark")
    light = load_theme("light")

    def summarize_wallpapers(wp):
        out = {}
        for k in ("home", "chat", "chatColumn"):
            item = wp.get(k, {})
            src = item.get("src", "")
            ap = os.path.join(PLUGIN_ROOT, src) if src else ""
            size_kb = round(os.path.getsize(ap) / 1024, 1) if ap and os.path.isfile(ap) else 0
            out[k] = {
                "src": src,
                "opacity": item.get("opacity", 1),
                "sizeKb": size_kb,
                "isCustom": src.startswith("assets/custom-"),
            }
        return out

    return {
        "config": cfg,
        "themes": {
            "dark": summarize_wallpapers(dark.get("wallpapers", {})),
            "light": summarize_wallpapers(light.get("wallpapers", {})),
        },
        "pluginDir": PLUGIN_ROOT,
    }


def apply_wallpaper_bytes(mode, surface, filename, raw_bytes, opacity=None):
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTS:
        raise ValueError(f"不支持的文件格式 {ext}（仅支持 .webp/.png/.jpg/.jpeg/.svg）")
    limit = 512 * 1024 if ext == ".svg" else 4 * 1024 * 1024
    if len(raw_bytes) > limit:
        lim_lbl = "512 KiB" if ext == ".svg" else "4 MiB"
        raise ValueError(f"文件大小 {len(raw_bytes)/1024:.1f} KiB 超过上限 {lim_lbl}")
    if ext == ".svg":
        txt = raw_bytes.decode("utf-8", errors="strict")
        if "<!DOCTYPE" in txt or "<!ENTITY" in txt:
            raise ValueError("SVG 不允许包含 DTD 声明")
        if "<svg" not in txt:
            raise ValueError("无效的 SVG 文件")

    modes = ["dark", "light"] if mode == "both" else [mode]
    defaults = {"home": 0.95, "chat": 0.60, "chatColumn": 0.90}
    for m in modes:
        dst_name = f"custom-{m}-{surface}{ext}"
        dst_path = os.path.join(ASSETS_DIR, dst_name)
        with open(dst_path, "wb") as f:
            f.write(raw_bytes)
        data = load_theme(m)
        wp = data.setdefault("wallpapers", {})
        cur_op = wp.get(surface, {}).get("opacity", defaults.get(surface, 0.8))
        new_op = round(float(opacity), 2) if opacity is not None else cur_op
        new_op = max(0.05, min(1.0, new_op))
        wp[surface] = {"src": f"assets/{dst_name}", "rendering": "auto", "opacity": new_op}
        save_theme(m, data)


def build_ui_html():
    with open(UI_HTML_PATH, "r", encoding="utf-8") as f:
        html = f.read()
    with open(SDK_BUNDLE_PATH, "r", encoding="utf-8") as f:
        sdk = f.read()

    # Strip sourceMappingURL and turn ESM export{...}; into inline bindings inside <script type="module">
    sdk = re.sub(r"//#\s*sourceMappingURL=.*$", "", sdk, flags=re.MULTILINE).strip()
    m = re.search(r"export\s*\{([^}]+)\}\s*;\s*$", sdk)
    if not m:
        raise RuntimeError("Could not parse export block in ext-apps.bundle.mjs")
    exports_raw = m.group(1)
    mapping = {}
    for pair in exports_raw.split(","):
        parts = [p.strip() for p in pair.strip().split(" as ")]
        if len(parts) == 2:
            mapping[parts[1]] = parts[0]
        elif len(parts) == 1 and parts[0]:
            mapping[parts[0]] = parts[0]
    sdk_body = sdk[: m.start()].rstrip()
    bind_line = (
        f"const App = {mapping['App']};\n"
        f"const applyDocumentTheme = {mapping['applyDocumentTheme']};\n"
        f"const applyHostStyleVariables = {mapping['applyHostStyleVariables']};\n"
    )
    inlined_sdk = sdk_body + "\n" + bind_line
    return html.replace("/*__INLINE_MCP_EXT_APPS_SDK__*/", inlined_sdk)


TOOLS = [
    {
        "name": "open_cyberdeck",
        "title": "Lucy 2077 义体控制台",
        "description": "Open the interactive Cyberpunk 2077 Lucy Neural Cyberdeck console in the side pane to control neural SFX, toggle Standby/Overclock HUD mode, tune wallpaper opacities, and swap custom/animated wallpapers.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        "_meta": {
            "ui": {"resourceUri": APP_URI},
            "com.google.antigravity/ui": {
                "entrypoints": [
                    {
                        "type": "aux_pane",
                        "title": "Lucy 2077 义体控制台",
                        "hideFloatingComposer": True,
                    },
                    {
                        "type": "global",
                        "title": "Lucy 2077 义体控制台",
                    },
                ]
            },
        },
    },
    {
        "name": "cyberdeck_get_state",
        "title": "Get Cyberdeck State",
        "description": "Read current Lucy Cyberdeck settings and wallpaper states.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "_meta": {"ui": {"visibility": ["app"]}},
    },
    {
        "name": "cyberdeck_update_settings",
        "title": "Update Cyberdeck Settings",
        "description": "Toggle neural SFX, tool ICE pulses, overclock HUD auto-switch, manual HUD state, or audition SFX.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "soundEnabled": {"type": "boolean"},
                "toolSoundEnabled": {"type": "boolean"},
                "overclockHudEnabled": {"type": "boolean"},
                "hudEnabled": {"type": "boolean"},
                "hudState": {"type": "string", "enum": ["standby", "overclock"]},
                "testSfx": {"type": "string", "enum": ["jack_in.wav", "ice_pulse.wav", "sync_complete.wav"]},
            },
            "additionalProperties": False,
        },
        "_meta": {"ui": {"visibility": ["app"]}},
    },
    {
        "name": "cyberdeck_set_opacity",
        "title": "Set Wallpaper Opacity",
        "description": "Adjust opacity of a wallpaper surface (home, chat, chatColumn) for dark or light mode.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {"type": "string", "enum": ["dark", "light"]},
                "surface": {"type": "string", "enum": ["home", "chat", "chatColumn"]},
                "opacity": {"type": "number", "minimum": 0.05, "maximum": 1.0},
            },
            "required": ["mode", "surface", "opacity"],
            "additionalProperties": False,
        },
        "_meta": {"ui": {"visibility": ["app"]}},
    },
    {
        "name": "cyberdeck_pick_wallpaper",
        "title": "Pick Local Wallpaper via Windows Dialog",
        "description": "Open native Windows file picker to select and apply a custom wallpaper (.webp/.png/.jpg/.svg).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {"type": "string", "enum": ["dark", "light", "both"]},
                "surface": {"type": "string", "enum": ["home", "chat", "chatColumn"]},
                "opacity": {"type": "number", "minimum": 0.05, "maximum": 1.0},
            },
            "required": ["mode", "surface"],
            "additionalProperties": False,
        },
        "_meta": {"ui": {"visibility": ["app"]}},
    },
    {
        "name": "cyberdeck_upload_wallpaper",
        "title": "Apply Dropped Wallpaper",
        "description": "Save a base64-encoded wallpaper dropped into the Cyberdeck console.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {"type": "string", "enum": ["dark", "light", "both"]},
                "surface": {"type": "string", "enum": ["home", "chat", "chatColumn"]},
                "filename": {"type": "string"},
                "dataBase64": {"type": "string"},
                "opacity": {"type": "number", "minimum": 0.05, "maximum": 1.0},
            },
            "required": ["mode", "surface", "filename", "dataBase64"],
            "additionalProperties": False,
        },
        "_meta": {"ui": {"visibility": ["app"]}},
    },
    {
        "name": "cyberdeck_restore_defaults",
        "title": "Restore Default Lucy Wallpapers",
        "description": "Restore all default animated Lucy wallpapers and Kiroshi HUD overlays for both Dark and Light modes.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "_meta": {"ui": {"visibility": ["app"]}},
    },
]


def handle_tool_call(name, args):
    args = args or {}

    if name == "open_cyberdeck" or name == "cyberdeck_get_state":
        st = get_full_state()
        return {
            "content": [{"type": "text", "text": f"Lucy 2077 Cyberdeck online (HUD: {st['config']['hudState']}, SFX: {st['config']['soundEnabled']})."}],
            "structuredContent": st,
        }

    if name == "cyberdeck_update_settings":
        cfg = load_cfg()
        for k in ("soundEnabled", "toolSoundEnabled", "overclockHudEnabled"):
            if k in args:
                cfg[k] = bool(args[k])
        if "hudEnabled" in args:
            en = bool(args["hudEnabled"])
            set_hud_enabled(en, cfg)
            cfg["lastEvent"] = "HUD Enabled" if en else "HUD Hidden"
        if "hudState" in args:
            oc = args["hudState"] == "overclock"
            cfg["hudState"] = "overclock" if oc else "standby"
            if cfg.get("hudEnabled", True):
                set_hud_mode(oc)
            cfg["lastEvent"] = "Manual Overclock" if oc else "Manual Standby"
        save_cfg(cfg)
        if "testSfx" in args:
            play_sfx_async(args["testSfx"])
        st = get_full_state()
        if "hudEnabled" in args:
            st["notice"] = "已开启义体边框 (HUD)。" if args["hudEnabled"] else "已关闭义体边框 (HUD)，对话区保持纯净。"
        return {
            "content": [{"type": "text", "text": "Cyberdeck settings updated."}],
            "structuredContent": st,
        }

    if name == "cyberdeck_set_opacity":
        mode = args["mode"]
        surface = args["surface"]
        op = max(0.05, min(1.0, round(float(args["opacity"]), 2)))
        data = load_theme(mode)
        if surface in data.get("wallpapers", {}):
            data["wallpapers"][surface]["opacity"] = op
            save_theme(mode, data)
        st = get_full_state()
        return {
            "content": [{"type": "text", "text": f"Updated {mode}/{surface} opacity to {op}."}],
            "structuredContent": st,
        }

    if name == "cyberdeck_pick_wallpaper":
        mode = args["mode"]
        surface = args["surface"]
        op = args.get("opacity")
        ps = (
            "Add-Type -AssemblyName System.Windows.Forms; "
            "$d = New-Object System.Windows.Forms.OpenFileDialog; "
            "$d.Title = '选择壁纸（支持静态/动态 .webp、.png、.jpg、.svg）'; "
            "$d.Filter = '壁纸文件 (*.webp;*.png;*.jpg;*.jpeg;*.svg)|*.webp;*.png;*.jpg;*.jpeg;*.svg'; "
            "$d.RestoreDirectory = $true; "
            "if ($d.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) { [Console]::Out.Write($d.FileName) }"
        )
        res = subprocess.run(
            ["powershell.exe", "-NoProfile", "-STA", "-Command", ps],
            capture_output=True,
            text=True,
            timeout=120,
        )
        picked = res.stdout.strip()
        if not picked:
            st = get_full_state()
            st["notice"] = "已取消选择壁纸。"
            return {"content": [{"type": "text", "text": "Cancelled."}], "structuredContent": st}
        with open(picked, "rb") as f:
            raw = f.read()
        apply_wallpaper_bytes(mode, surface, os.path.basename(picked), raw, op)
        st = get_full_state()
        st["notice"] = f"已替换为 {os.path.basename(picked)}（{mode}/{surface}）"
        return {"content": [{"type": "text", "text": st["notice"]}], "structuredContent": st}

    if name == "cyberdeck_upload_wallpaper":
        raw = base64.b64decode(args["dataBase64"])
        apply_wallpaper_bytes(args["mode"], args["surface"], args["filename"], raw, args.get("opacity"))
        st = get_full_state()
        st["notice"] = f"已通过拖拽应用 {args['filename']}（{args['mode']}/{args['surface']}）"
        return {"content": [{"type": "text", "text": st["notice"]}], "structuredContent": st}

    if name == "cyberdeck_restore_defaults":
        dark = load_theme("dark")
        dark["wallpapers"] = {
            "home": {"src": "assets/lucy-home-dark-hud.svg", "rendering": "auto", "opacity": 0.96},
            "chat": {"src": "assets/lucy-chat-dark-live.svg", "rendering": "auto", "opacity": 0.68},
            "chatColumn": {"src": "assets/lucy-chat-hud-dark.svg", "rendering": "auto", "opacity": 0.92},
        }
        save_theme("dark", dark)

        light = load_theme("light")
        light["wallpapers"] = {
            "home": {"src": "assets/lucy-home-light-hud.svg", "rendering": "auto", "opacity": 0.94},
            "chat": {"src": "assets/lucy-chat-light-live.svg", "rendering": "auto", "opacity": 0.65},
            "chatColumn": {"src": "assets/lucy-chat-hud-light.svg", "rendering": "auto", "opacity": 0.90},
        }
        save_theme("light", light)

        cfg = load_cfg()
        cfg["hudEnabled"] = True
        cfg["savedHud"] = {}
        cfg["hudState"] = "standby"
        cfg["lastEvent"] = "Restored Defaults"
        save_cfg(cfg)

        st = get_full_state()
        st["notice"] = "已恢复全部默认「露西 · 动态月面孤光」壁纸与 HUD！"
        return {"content": [{"type": "text", "text": st["notice"]}], "structuredContent": st}

    raise ValueError(f"Unknown tool: {name}")


def send(obj):
    # Pure ASCII JSON (\uXXXX escapes) is 100% immune to Windows cp936/GBK stdout issues
    sys.stdout.write(json.dumps(obj, ensure_ascii=True) + "\n")
    sys.stdout.flush()


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:
            continue

        req_id = req.get("id")
        method = req.get("method", "")
        params = req.get("params") or {}

        # Notifications have no id -> no response
        if req_id is None:
            continue

        try:
            if method == "initialize":
                proto = params.get("protocolVersion") or "2024-11-05"
                result = {
                    "protocolVersion": proto,
                    "capabilities": {
                        "tools": {"listChanged": False},
                        "resources": {"subscribe": False, "listChanged": False},
                    },
                    "serverInfo": {"name": "edgerunners-lucy-cyberdeck", "version": "1.3.0"},
                }
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": TOOLS}
            elif method == "tools/call":
                result = handle_tool_call(params.get("name", ""), params.get("arguments") or {})
            elif method == "resources/list":
                result = {
                    "resources": [
                        {
                            "uri": APP_URI,
                            "name": "Lucy 2077 Cyberdeck Console",
                            "description": "Interactive Cyberpunk 2077 Kiroshi neural cyberdeck & wallpaper control console.",
                            "mimeType": "text/html;profile=mcp-app",
                            "_meta": {"ui": {"prefersBorder": False}},
                        }
                    ]
                }
            elif method == "resources/read":
                uri = params.get("uri", "")
                if uri != APP_URI:
                    raise ValueError(f"Unknown resource URI: {uri}")
                html = build_ui_html()
                result = {
                    "contents": [
                        {
                            "uri": APP_URI,
                            "mimeType": "text/html;profile=mcp-app",
                            "text": html,
                            "_meta": {"ui": {"prefersBorder": False}},
                        }
                    ]
                }
            else:
                send({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"},
                })
                continue

            send({"jsonrpc": "2.0", "id": req_id, "result": result})
        except Exception as exc:
            if method == "tools/call":
                send({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "isError": True,
                        "content": [{"type": "text", "text": str(exc)}],
                    },
                })
            else:
                send({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32000, "message": str(exc)},
                })


if __name__ == "__main__":
    main()
