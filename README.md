# 🌙 Lucy · Lunar Dream (`edgerunners-lucy`)

> **《赛博朋克：边缘行者》露西主题 Antigravity 全套 UI 插件**  
> 深浅双模式配色 · 夜之城雨夜动态壁纸 · 2077 岐路司神经义体 HUD · 交互音效钩子 · 侧边栏可视化义体控制台 · 自助换壁纸

---

## ✨ 功能亮点

1. **双模式同源配色（通过 WCAG AA 对比度检验）**
   - **Dark · 夜之城月影（`lucy-lunar-dark`）**：深空蓝黑底色 `#080B16`、深空靛紫侧边栏 `#0E132BF2`、电青光学分割线 `#7CE8F95E`、微透全息输入框 `#141B38E8` 配露西霓虹洋红描边 `#FF2E8882`，支持 Strong Contrast 强化模式。
   - **Light · 月白晨曦（`lucy-lunar-light`）**：清冷月瓷底色 `#F4F7FC`、深月青主色 `#0E7490`、虹彩品红行内代码 `#BE185D`。
   - 深浅模式共用预设名 `Lucy · Lunar Dream`，随系统明暗自动无缝切换。

2. **动态壁纸与自适应 2077 岐路司（Kiroshi）HUD**
   - **深色首页**：扳机社风格夜之城雨夜天台露西 + 三层斜落赛博雨丝 + 弯月锁定环 + 霓虹雾光呼吸。
   - **深色对话页**：专为阅读调校的同源雨夜背景（左/中雾幕压暗保可读性）+ 细雨与微光烟雾动效。
   - **浅色首页 / 对话页**：月白晨曦露西 + 动态新月光晕与棱镜微粒。
   - **自适应 `chatColumn` 义体轨道**：双向脉冲神经总线、防遮挡的**输入框底光轨（Underglow）**与左右加高 `182px` 三段式神经插槽，支持窗口缩放与侧边栏开关零变形贴合。

3. **真实人机交互反馈（官方 `hooks.json` 生命周期钩子）**
   - 发送消息 → 播放 `jack_in.wav` 神经接入音，并将 HUD 自动切换为**洋红 + 荧黄 3 倍速超频态**；
   - AI 调用工具 → 播放轻柔 `ice_pulse.wav`（自带 1.8 秒防刷屏冷却）；
   - AI 回复完成 → 播放 `sync_complete.wav` 月面同步和弦音，并自动切回**冰青待机态**。

4. **侧边栏交互式「Lucy 2077 义体控制台」（零依赖 Python MCP App）**
   - **活体神经示波器画布**：鼠标追踪准星、波形共振、点击触发波纹脉冲与 Web Audio 悬停/点击微音效；
   - **音效与超频开关**：随时静音、开关自动超频、试听三段音效、手动切换超频/待机态；
   - **可视化自助换壁纸**：支持**拖拽图片 / 动态 `.webp`（≤ 4 MiB）**或点击弹出系统文件选择窗，实时拖动滑块调整首页 / 对话页 / 义体边框三层透明度，以及一键恢复默认动态露西壁纸。

5. **两种自助换壁纸方式**
   - 在 **Lucy 2077 义体控制台** 中拖拽或选文件；
   - 双击插件目录下的 **`换壁纸.bat`**（原生 Windows 弹窗工具）。
   - 插件亦内置 `lucy-wallpaper` 技能，可直接把图发给 Antigravity 说「帮我换成露西主题对话页壁纸」。

---

## 🚀 安装指南

### 方式一：Windows 一键安装（推荐）

```powershell
git clone https://github.com/szb2021/edgerunners-lucy-theme.git
cd edgerunners-lucy-theme
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

脚本会自动将插件复制到 `%USERPROFILE%\.gemini\config\plugins\edgerunners-lucy`，并自动检测你的本机 Python 3 路径写入 `hooks.json` 与 `mcp_config.json`。

### 方式二：手动安装

1. 将本仓库内容复制至 `~/.gemini/config/plugins/edgerunners-lucy/`（Windows 为 `%USERPROFILE%\.gemini\config\plugins\edgerunners-lucy\`）。
2. 确保系统 `PATH` 中有可用的 `python`（Python 3.10+），或手动将 `hooks.json` 与 `mcp_config.json` 中的 `python` 替换为你的 Python 可执行文件绝对路径。
3. （可选）macOS / Linux 用户注意：音效播放使用 Windows 内置 `winsound`，非 Windows 平台会自动静默跳过音效，但配色、动态壁纸、超频 HUD 切换与侧边栏控制台均可正常运行。

### 启用主题

1. 在 Antigravity 中打开 **插件（Plugins） → Lucy · Lunar Dream**，在 **Themes** 卡片上点击 **Apply**。
2. 如需打开侧边栏交互控制台：点击对话右侧面板顶部的 **`+`** 菜单或左侧全局栏中的 **`Lucy 2077 义体控制台`**。
3. 随时可在 **Settings → Appearance → Preset** 中切换其他主题或恢复 `Default`。

---

## 📁 目录结构

```text
edgerunners-lucy-theme/
├── plugin.json                        # 插件清单
├── hooks.json                         # 生命周期钩子（音效 + 超频切换）
├── mcp_config.json                    # 侧边栏控制台 MCP 服务配置
├── install.ps1                        # Windows 一键安装脚本
├── swap-wallpaper.ps1 / 换壁纸.bat     # 独立双击换壁纸工具
├── themes/
│   ├── lucy-lunar-dark.json           # 深色主题种子与壁纸配置
│   └── lucy-lunar-light.json          # 浅色主题种子与壁纸配置
├── assets/
│   ├── logo.svg                       # 插件图标
│   ├── lucy-home-*-hud.svg            # 动态首页壁纸 + 岐路司光学 HUD
│   ├── lucy-chat-*-live.svg           # 动态对话页壁纸
│   ├── lucy-chat-hud-*.svg            # 待机 / 超频自适应对话轨道 HUD
│   ├── lucy-*.jpg                     # 静态原图备份
│   └── sfx/*.wav                      # 合成 2077 神经义体音效
├── hooks/neural_hook.py               # 异步音效与超频态切换钩子
├── mcp/
│   ├── cyberdeck_server.py            # 零依赖 Python MCP App 服务
│   ├── cyberdeck_ui.html              # 交互控制台前端
│   └── ext-apps.bundle.mjs            # 内联 MCP Apps SDK 单文件包
└── skills/lucy-wallpaper/SKILL.md     # 对话内自助换壁纸技能
```

---

## ⚠️ 说明与免责声明

- 本项目为非官方粉丝自制 UI 主题插件，仅供个人学习与交流使用。
- 灵感致敬《赛博朋克：边缘行者》（*Cyberpunk: Edgerunners*）；代码与工具脚本以 [MIT License](LICENSE) 开源。
- 主题内壁纸遵循 Antigravity 安全图像沙盒规范（无外部网络请求、无恶意脚本注入），并完整支持系统的 `prefers-reduced-motion`（减弱动态效果）。
