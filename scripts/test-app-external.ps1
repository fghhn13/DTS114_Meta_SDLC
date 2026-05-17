#Requires -Version 5.1
<#
.SYNOPSIS
  调用 test_app_external.py 快速检验 App 脚手架（可指定目录与 URL）。

.PARAMETER AppDir
  含 app.py 的 App 根目录；默认为本仓库 App。

.PARAMETER BaseUrl
  已启动服务的根 URL，默认 http://127.0.0.1:5005（Docker 默认映射多为 5006）

.PARAMETER SkipHttp
  不探测 HTTP

.PARAMETER SkipFlake8
  不运行 flake8

.EXAMPLE
  .\scripts\test-app-external.ps1

.EXAMPLE
  .\scripts\test-app-external.ps1 -AppDir "D:\other\App" -BaseUrl "http://127.0.0.1:5006"
#>
[CmdletBinding()]
param(
    [string] $AppDir = "",
    [string] $BaseUrl = "http://127.0.0.1:5005",
    [switch] $SkipHttp,
    [switch] $SkipFlake8
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Py = Join-Path $RepoRoot "scripts\test_app_external.py"

$args = @($Py)
if ($AppDir) { $args += @("--app-dir", $AppDir) }
if ($BaseUrl) { $args += @("--base-url", $BaseUrl) }
if ($SkipHttp) { $args += "--skip-http" }
if ($SkipFlake8) { $args += "--skip-flake8" }

& python @args
exit $LASTEXITCODE
