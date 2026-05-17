#Requires -Version 5.1
<#
.SYNOPSIS
  在 FeedbackPortal 根目录执行 docker compose -f deploy/docker-compose.yml up --build。

.PARAMETER Detach
  后台运行（追加 -d）。

.PARAMETER Args
  透传给 docker compose 的额外参数，例如：-Args "--force-recreate"
#>
param(
    [switch] $Detach,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]] $Args
)

$ErrorActionPreference = "Stop"
$PortalRoot = Split-Path -Parent $PSScriptRoot
Set-Location $PortalRoot

$cmd = @("compose", "-f", "deploy/docker-compose.yml", "up", "--build")
if ($Detach) { $cmd += "-d" }
if ($Args -and $Args.Count -gt 0) { $cmd += $Args }

Write-Host "WorkingDirectory: $PortalRoot" -ForegroundColor Cyan
Write-Host ("docker " + ($cmd -join " ")) -ForegroundColor Cyan
& docker @cmd
