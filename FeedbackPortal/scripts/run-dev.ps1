#Requires -Version 5.1
<#
.SYNOPSIS
  在 FeedbackPortal 根目录启动本地开发服务（python -m app）。

.DESCRIPTION
  自动切换到 FeedbackPortal 根目录。若未设置 ADMIN_TOKEN，则使用占位默认值（请改为 ASCII）。
#>
$ErrorActionPreference = "Stop"
$PortalRoot = Split-Path -Parent $PSScriptRoot
Set-Location $PortalRoot

if (-not $env:ADMIN_TOKEN) {
    $env:ADMIN_TOKEN = "change-me-admin-token-ascii-only"
}
if (-not $env:SECRET_KEY) {
    $env:SECRET_KEY = "dev-secret-change-me"
}

Write-Host "WorkingDirectory: $PortalRoot" -ForegroundColor Cyan
Write-Host "Starting: python -m app (http://127.0.0.1:5010)" -ForegroundColor Cyan
& python -m app
