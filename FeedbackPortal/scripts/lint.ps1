#Requires -Version 5.1
<#
.SYNOPSIS
  对 FeedbackPortal 下 Python 源码运行 flake8（需已 pip install flake8）。
#>
$ErrorActionPreference = "Stop"
$PortalRoot = Split-Path -Parent $PSScriptRoot
Set-Location $PortalRoot

$targets = @(
    "app",
    "configs",
    "pkg",
    "src/feedback_portal",
    "scripts/smoke_test.py",
    "tests"
)
& python -m flake8 @targets
