#Requires -Version 5.1
<#
.SYNOPSIS
  调用 test_app_external.py 快速检验 FeedbackPortal_Skeleton（可指定目录与 URL）。

.PARAMETER SkeletonDir
  含 app.py 的脚手架根目录；默认为本仓库 FeedbackPortal_Skeleton。

.PARAMETER BaseUrl
  已启动服务的根 URL，默认 http://127.0.0.1:5010

.PARAMETER SkipHttp
  不探测 HTTP

.PARAMETER SkipFlake8
  不运行 flake8

.EXAMPLE
  .\scripts\test-app-external.ps1

.EXAMPLE
  .\scripts\test-app-external.ps1 -SkeletonDir "result\20260517_120000\FeedbackPortal_Skeleton" -BaseUrl "http://127.0.0.1:5010"
#>
[CmdletBinding()]
param(
    [string] $SkeletonDir = "",
    [string] $BaseUrl = "http://127.0.0.1:5010",
    [switch] $SkipHttp,
    [switch] $SkipFlake8
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Py = Join-Path $RepoRoot "scripts\test_app_external.py"

$args = @($Py)
if ($SkeletonDir) { $args += @("--skeleton-dir", $SkeletonDir) }
if ($BaseUrl) { $args += @("--base-url", $BaseUrl) }
if ($SkipHttp) { $args += "--skip-http" }
if ($SkipFlake8) { $args += "--skip-flake8" }

& python @args
exit $LASTEXITCODE
