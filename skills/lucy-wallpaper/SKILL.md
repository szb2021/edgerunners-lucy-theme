---
name: lucy-wallpaper
description: >-
  Swap, tune opacity, toggle HUD overlay, or restore wallpapers for the
  Lucy · Lunar Dream (edgerunners-lucy) theme plugin. Use whenever the user asks
  to change, swap, replace, brighten, dim, or restore wallpapers or HUD opacity
  on their Lucy / Cyberpunk Edgerunners theme.
---

# Lucy · Lunar Dream Wallpaper Swapper

Plugin directory: `~/.gemini/config/plugins/edgerunners-lucy/`
Theme manifests:
- Dark: `themes/lucy-lunar-dark.json`
- Light: `themes/lucy-lunar-light.json`

## Supported Formats & Limits
- Raster / Animated WebP: `.webp` (animated supported!), `.png`, `.jpg`, `.jpeg` (`<= 4 MiB`).
- Animated SVG: `.svg` (`<= 512 KiB`, well-formed UTF-8 XML, no DTD, inline CSS `@keyframes` only).
- `.gif` is NOT supported natively by Antigravity themes — if the user supplies a `.gif` or short `.mp4`, convert it to animated `.webp` (`<= 4 MiB`) if tooling is available, or inform them clearly.

## Swapping a Wallpaper
1. Determine target mode (`dark`, `light`, or both) and surface (`home`, `chat`, or `chatColumn`). Default to `dark` + `chat` if unspecified for a chat background request.
2. Validate format and byte size against the limits above; if a static raster exceeds 4 MiB, re-encode cleanly to JPEG/WebP under 4 MiB before copying.
3. Copy the image into `assets/custom-<mode>-<surface><ext>` inside `~/.gemini/config/plugins/edgerunners-lucy/`.
4. Update `wallpapers.<surface>` in `themes/lucy-lunar-<mode>.json` (`src` relative to plugin root, `rendering: "auto"`, recommended `opacity`: `0.95` for `home`, `0.55–0.65` for `chat`, `0.9` for `chatColumn`).
5. Validate JSON parses cleanly and link `[Lucy · Lunar Dream](customization://edgerunners-lucy)` so the user can re-apply or preview immediately.

## Restoring Defaults
- Dark defaults: `home: assets/lucy-home-dark-hud.svg (0.96)`, `chat: assets/lucy-chat-dark-live.svg (0.62)`, `chatColumn: assets/lucy-chat-hud-dark.svg (0.92)`.
- Light defaults: `home: assets/lucy-home-light-hud.svg (0.94)`, `chat: assets/lucy-chat-light-live.svg (0.65)`, `chatColumn: assets/lucy-chat-hud-light.svg (0.90)`.
