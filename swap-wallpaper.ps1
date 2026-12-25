#Requires -Version 5.1
Add-Type -AssemblyName System.Windows.Forms

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$PluginRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$AssetsDir  = Join-Path $PluginRoot "assets"
$DarkJson   = Join-Path $PluginRoot "themes\lucy-lunar-dark.json"
$LightJson  = Join-Path $PluginRoot "themes\lucy-lunar-light.json"

function Save-JsonUtf8([string]$Path, $Object) {
    $json = $Object | ConvertTo-Json -Depth 10
    [System.IO.File]::WriteAllText($Path, $json + "`r`n", [System.Text.UTF8Encoding]::new($false))
}

function Pick-WallpaperFile {
    $dlg = New-Object System.Windows.Forms.OpenFileDialog
    $dlg.Title  = "选择要应用的壁纸（支持静态/动态 .webp、.png、.jpg、.svg）"
    $dlg.Filter = "支持的壁纸格式 (*.webp;*.png;*.jpg;*.jpeg;*.svg)|*.webp;*.png;*.jpg;*.jpeg;*.svg|动态/静态 WebP (*.webp)|*.webp|SVG 动态矢量 (*.svg)|*.svg|PNG/JPG 图片 (*.png;*.jpg;*.jpeg)|*.png;*.jpg;*.jpeg"
    $dlg.RestoreDirectory = $true
    if ($dlg.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
        return $dlg.FileName
    }
    return $null
}

function Apply-CustomWallpaper([string[]]$Modes, [string]$Surface, [double]$DefaultOpacity) {
    $file = Pick-WallpaperFile
    if (-not $file) {
        Write-Host "`n已取消选择。" -ForegroundColor Yellow
        return
    }
    $ext = ([System.IO.Path]::GetExtension($file)).ToLowerInvariant()
    if ($ext -notin @('.webp', '.png', '.jpg', '.jpeg', '.svg')) {
        Write-Host "`n[不支持的格式] 仅支持 .webp（含动态 WebP）、.png、.jpg、.jpeg、.svg（不支持 .gif）。" -ForegroundColor Red
        return
    }
    $sizeBytes = (Get-Item $file).Length
    $limitBytes = if ($ext -eq '.svg') { 512 * 1024 } else { 4 * 1024 * 1024 }
    if ($sizeBytes -gt $limitBytes) {
        $limLabel = if ($ext -eq '.svg') { "512 KiB" } else { "4 MiB" }
        Write-Host "`n[文件过大] 当前文件 $([math]::Round($sizeBytes/1KB,1)) KiB，超出上限 $limLabel。请先压缩或把文件发给 Antigravity 帮你压缩转换。" -ForegroundColor Red
        return
    }

    $opInput = Read-Host "请输入透明度 (0.1 ~ 1.0，直接回车使用推荐值 $DefaultOpacity)"
    $opacity = $DefaultOpacity
    if (-not [string]::IsNullOrWhiteSpace($opInput)) {
        $parsed = 0.0
        if ([double]::TryParse($opInput, [ref]$parsed) -and $parsed -gt 0 -and $parsed -le 1) {
            $opacity = [math]::Round($parsed, 2)
        } else {
            Write-Host "输入无效，已使用推荐透明度 $DefaultOpacity。" -ForegroundColor Yellow
        }
    }

    foreach ($m in $Modes) {
        $dstName = "custom-$m-$Surface$ext"
        $dstPath = Join-Path $AssetsDir $dstName
        Copy-Item -Path $file -Destination $dstPath -Force

        $themePath = if ($m -eq 'dark') { $DarkJson } else { $LightJson }
        $theme = Get-Content $themePath -Raw -Encoding UTF8 | ConvertFrom-Json
        $theme.wallpapers.$Surface = [pscustomobject]@{
            src       = "assets/$dstName"
            rendering = "auto"
            opacity   = $opacity
        }
        Save-JsonUtf8 $themePath $theme
        Write-Host "[已更新] $m 模式 -> $Surface = assets/$dstName (opacity=$opacity)" -ForegroundColor Green
    }
    Write-Host "`n完成！在 Antigravity 插件页重新点击一次 Apply 或切换页面即可生效。" -ForegroundColor Cyan
}

function Restore-Defaults {
    $dark = Get-Content $DarkJson -Raw -Encoding UTF8 | ConvertFrom-Json
    $dark.wallpapers.home       = [pscustomobject]@{ src = "assets/lucy-home-dark-hud.svg";  rendering = "auto"; opacity = 0.96 }
    $dark.wallpapers.chat       = [pscustomobject]@{ src = "assets/lucy-chat-dark-live.svg"; rendering = "auto"; opacity = 0.62 }
    $dark.wallpapers.chatColumn = [pscustomobject]@{ src = "assets/lucy-chat-hud-dark.svg";  rendering = "auto"; opacity = 0.92 }
    Save-JsonUtf8 $DarkJson $dark

    $light = Get-Content $LightJson -Raw -Encoding UTF8 | ConvertFrom-Json
    $light.wallpapers.home       = [pscustomobject]@{ src = "assets/lucy-home-light-hud.svg";  rendering = "auto"; opacity = 0.94 }
    $light.wallpapers.chat       = [pscustomobject]@{ src = "assets/lucy-chat-light-live.svg"; rendering = "auto"; opacity = 0.65 }
    $light.wallpapers.chatColumn = [pscustomobject]@{ src = "assets/lucy-chat-hud-light.svg";  rendering = "auto"; opacity = 0.9 }
    Save-JsonUtf8 $LightJson $light

    Write-Host "`n[已恢复] 深浅双模式已全部恢复为默认「露西 · 动态月面孤光 + 2077 神经义体 HUD」。" -ForegroundColor Green
}

function Adjust-Opacity {
    Write-Host "`n选择要调透明度的层级："
    Write-Host "  1) 深色 - 对话背景 (chat)"
    Write-Host "  2) 深色 - 神经义体边框 (chatColumn)"
    Write-Host "  3) 深色 - 首页壁纸 (home)"
    Write-Host "  4) 浅色 - 对话背景 (chat)"
    Write-Host "  5) 浅色 - 神经义体边框 (chatColumn)"
    Write-Host "  6) 浅色 - 首页壁纸 (home)"
    $c = Read-Host "请输入编号 (1-6)"
    $map = @{
        "1" = @($DarkJson,  "chat")
        "2" = @($DarkJson,  "chatColumn")
        "3" = @($DarkJson,  "home")
        "4" = @($LightJson, "chat")
        "5" = @($LightJson, "chatColumn")
        "6" = @($LightJson, "home")
    }
    if (-not $map.ContainsKey($c)) { Write-Host "无效选项。" -ForegroundColor Yellow; return }
    $tp, $surf = $map[$c]
    $theme = Get-Content $tp -Raw -Encoding UTF8 | ConvertFrom-Json
    $cur = $theme.wallpapers.$surf.opacity
    $val = Read-Host "当前透明度为 $cur，请输入新值 (0.05 ~ 1.0)"
    $parsed = 0.0
    if ([double]::TryParse($val, [ref]$parsed) -and $parsed -gt 0 -and $parsed -le 1) {
        $theme.wallpapers.$surf.opacity = [math]::Round($parsed, 2)
        Save-JsonUtf8 $tp $theme
        Write-Host "[已更新] $surf 透明度 -> $([math]::Round($parsed, 2))" -ForegroundColor Green
    } else {
        Write-Host "输入无效，未修改。" -ForegroundColor Red
    }
}

Clear-Host
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host "   Lucy · Lunar Dream  2077 主题自助换壁纸工具" -ForegroundColor Cyan
Write-Host "   支持动态/静态 .webp (<=4MB)、.png、.jpg、.svg (<=512KB)" -ForegroundColor DarkCyan
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  [1] 更换 深色模式 · 对话页壁纸 (Chat)"
Write-Host "  [2] 更换 深色模式 · 首页壁纸 (Home)"
Write-Host "  [3] 更换 浅色模式 · 对话页壁纸 (Chat)"
Write-Host "  [4] 更换 浅色模式 · 首页壁纸 (Home)"
Write-Host "  [5] 同时更换 深+浅双模式 · 对话页壁纸"
Write-Host "  [6] 微调现有壁纸 / 义体 HUD 透明度"
Write-Host "  [7] 一键恢复默认「露西动态月面孤光」全部壁纸"
Write-Host "  [0] 退出"
Write-Host ""

$choice = Read-Host "请选择操作编号"
switch ($choice) {
    "1" { Apply-CustomWallpaper @("dark")  "chat" 0.60 }
    "2" { Apply-CustomWallpaper @("dark")  "home" 0.95 }
    "3" { Apply-CustomWallpaper @("light") "chat" 0.60 }
    "4" { Apply-CustomWallpaper @("light") "home" 0.94 }
    "5" { Apply-CustomWallpaper @("dark", "light") "chat" 0.60 }
    "6" { Adjust-Opacity }
    "7" { Restore-Defaults }
    default { Write-Host "已退出。" }
}
Write-Host ""
Pause
