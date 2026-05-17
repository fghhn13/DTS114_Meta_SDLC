#Requires -Version 5.1
<#
.SYNOPSIS
  在运行 docker compose up --build 等命令之后，清理 Docker 资源并可选清理本地生成文件。

.DESCRIPTION
  说明（重要）：
  - Docker 构建/运行默认不会修改你仓库里的源代码；本脚本主要做「环境回撤」：
    停止并删除由本项目的 compose 创建的容器、网络，并可按需删除卷、本地构建镜像。
  - 会默认删除 App 目录下 Python 产生的 __pycache__ / *.pyc（若存在）。
  - 若你确实在运行前后改动了工作区文件，并希望回到 Git 最后一次提交状态，请使用
    -RestoreGitWorktree 开关（会要求输入 YES 确认），将执行 git restore 与 git clean -fd。

.PARAMETER AppDir
  存放 docker-compose.yml 的目录，默认为本仓库的 App 文件夹。

.PARAMETER RemoveVolumes
  等价于 docker compose down -v，删除 compose 声明的卷（若有）。

.PARAMETER RemoveBuiltImages
  等价于 docker compose down --rmi local，删除 compose 构建产生的本地镜像。

.PARAMETER SkipPythonCache
  不删除 App 下的 __pycache__ / *.pyc。

.PARAMETER RestoreGitWorktree
  在确认后执行 git restore / git clean，丢弃未提交更改（危险操作）。

.EXAMPLE
  .\scripts\rollback-after-docker.ps1

.EXAMPLE
  .\scripts\rollback-after-docker.ps1 -RemoveVolumes -RemoveBuiltImages
#>

[CmdletBinding()]
param(
    [Parameter()]
    [string] $AppDir = "",

    [Parameter()]
    [switch] $RemoveVolumes,

    [Parameter()]
    [switch] $RemoveBuiltImages,

    [Parameter()]
    [switch] $SkipPythonCache,

    [Parameter()]
    [switch] $RestoreGitWorktree
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
if (-not $AppDir) {
    $AppDir = Join-Path $RepoRoot "App"
}
$AppDir = (Resolve-Path -LiteralPath $AppDir).Path

if (-not (Test-Path -LiteralPath (Join-Path $AppDir "docker-compose.yml"))) {
    Write-Error "未找到 docker-compose.yml：$AppDir"
}

Write-Host "==> 工作目录（compose）: $AppDir" -ForegroundColor Cyan

Push-Location $AppDir
try {
    $downArgs = @("compose", "down", "--remove-orphans")
    if ($RemoveVolumes) { $downArgs += "-v" }
    if ($RemoveBuiltImages) { $downArgs += "--rmi", "local" }

    Write-Host "==> docker $($downArgs -join ' ')" -ForegroundColor Cyan
    & docker @downArgs
    if ($LASTEXITCODE -ne 0) {
        throw "docker compose down 退出码: $LASTEXITCODE"
    }
}
finally {
    Pop-Location
}

if (-not $SkipPythonCache) {
    Write-Host "==> 清理 App 内 Python 缓存 (__pycache__, *.pyc)..." -ForegroundColor Cyan
    Get-ChildItem -LiteralPath $AppDir -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue |
        Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    Get-ChildItem -LiteralPath $AppDir -Recurse -File -Filter "*.pyc" -ErrorAction SilentlyContinue |
        Remove-Item -Force -ErrorAction SilentlyContinue
}

if ($RestoreGitWorktree) {
    Write-Host ""
    Write-Host "警告：即将在仓库根目录执行 git restore 与 git clean -fd，所有未提交的修改与未跟踪文件将丢失。" -ForegroundColor Red
    $confirm = Read-Host "请输入大写 YES 以继续，其它任意键取消"
    if ($confirm -ne "YES") {
        Write-Host "已跳过 Git 回撤。" -ForegroundColor Yellow
        exit 0
    }
    Push-Location $RepoRoot
    try {
        git restore --staged --worktree .
        if ($LASTEXITCODE -ne 0) { throw "git restore 失败" }
        git clean -fd
        if ($LASTEXITCODE -ne 0) { throw "git clean 失败" }
        Write-Host "==> Git 工作区已恢复到当前分支最后一次提交（含删除未跟踪文件）。" -ForegroundColor Green
    }
    finally {
        Pop-Location
    }
}

Write-Host "==> 完成。" -ForegroundColor Green
