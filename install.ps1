#Requires -Version 5.1
<#
.SYNOPSIS
    One-click installer for the Lucy · Lunar Dream Antigravity theme plugin.
#>
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = "Stop"

$RepoRoot  = Split-Path -Parent $MyInvocation.MyCommand.Path
$TargetDir = Join-Path $env:USERPROFILE ".gemini\config\plugins\edgerunners-lucy"

# Locate Python 3 executable
$PythonExe = $null
foreach ($cmdName in @("python3", "python")) {
    $cmd = Get-Command $cmdName -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source -notmatch "WindowsApps\\python") {
        $PythonExe = $cmd.Source
        break
    }
}
if (-not $PythonExe) {
    $candidates = Get-ChildItem "$env:LOCALAPPDATA\Programs\Python" -Recurse -Filter "python.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending
    if ($candidates) { $PythonExe = $candidates[0].FullName }
}
if (-not $PythonExe) {
    Write-Host "[警告] 未自动检测到 Python 3。主题配色和动态壁纸仍可正常使用，但 2077 音效钩子与侧边栏义体控制台需要安装 Python 3。" -ForegroundColor Yellow
    $PythonExe = "python"
} else {
    Write-Host "[OK] 检测到 Python: $PythonExe" -ForegroundColor Cyan
}

New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null

# Copy plugin bundle (excluding .git, README, LICENSE, install.ps1)
foreach ($f in @("plugin.json", "hooks.json", "mcp_config.json", "swap-wallpaper.ps1", "换壁纸.bat")) {
    $srcFile = Join-Path $RepoRoot $f
    if (Test-Path $srcFile) { Copy-Item $srcFile (Join-Path $TargetDir $f) -Force }
}
foreach ($d in @("assets", "hooks", "mcp", "skills", "state", "themes")) {
    $srcDir = Join-Path $RepoRoot $d
    $dstDir = Join-Path $TargetDir $d
    if (Test-Path $srcDir) {
        if (Test-Path $dstDir) { Remove-Item $dstDir -Recurse -Force }
        Copy-Item $srcDir $dstDir -Recurse -Force
    }
}

# Patch hooks.json and mcp_config.json with detected Python path
$hooksPath = Join-Path $TargetDir "hooks.json"
$hooksObj  = Get-Content $hooksPath -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($ev in @("SessionStart", "PreInvocation", "Stop")) {
    foreach ($h in $hooksObj.'lucy-cyberdeck-neural-feedback'.$ev) {
        $h.command = $h.command -replace '^python\s+', "$PythonExe "
    }
}
foreach ($grp in $hooksObj.'lucy-cyberdeck-neural-feedback'.PreToolUse) {
    foreach ($h in $grp.hooks) {
        $h.command = $h.command -replace '^python\s+', "$PythonExe "
    }
}
[System.IO.File]::WriteAllText($hooksPath, ($hooksObj | ConvertTo-Json -Depth 10) + "`r`n", [System.Text.UTF8Encoding]::new($false))

$mcpPath = Join-Path $TargetDir "mcp_config.json"
$mcpObj  = Get-Content $mcpPath -Raw -Encoding UTF8 | ConvertFrom-Json
$mcpObj.mcpServers.cyberdeck.command = $PythonExe
[System.IO.File]::WriteAllText($mcpPath, ($mcpObj | ConvertTo-Json -Depth 10) + "`r`n", [System.Text.UTF8Encoding]::new($false))

Write-Host ""
Write-Host "=====================================================" -ForegroundColor Green
Write-Host "  安装成功！插件已安装到：" -ForegroundColor Green
Write-Host "  $TargetDir" -ForegroundColor White
Write-Host "=====================================================" -ForegroundColor Green
Write-Host "下一步："
Write-Host "  1. 打开 Antigravity -> 插件 (Plugins) -> Lucy · Lunar Dream -> 点击 Apply"
Write-Host "  2. 在右侧面板 + 菜单或左侧全局栏打开「Lucy 2077 义体控制台」"
Write-Host "  3. 如需换壁纸，也可直接双击插件目录下的「换壁纸.bat」"
