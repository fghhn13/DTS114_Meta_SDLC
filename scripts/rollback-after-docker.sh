#!/usr/bin/env bash
# 在运行 docker compose up --build 等命令之后，清理 Docker 资源并可选清理本地生成文件。
# 用法（在仓库根目录）：
#   bash scripts/rollback-after-docker.sh
#   bash scripts/rollback-after-docker.sh --volumes --rmi-local
#   bash scripts/rollback-after-docker.sh --restore-git   # 危险：需输入 YES
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
APP_DIR="${REPO_ROOT}/App"

REMOVE_VOLUMES=0
REMOVE_RMI_LOCAL=0
SKIP_PY_CACHE=0
RESTORE_GIT=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --volumes) REMOVE_VOLUMES=1 ;;
    --rmi-local) REMOVE_RMI_LOCAL=1 ;;
    --skip-python-cache) SKIP_PY_CACHE=1 ;;
    --restore-git) RESTORE_GIT=1 ;;
    -h|--help)
      echo "用法: $0 [--volumes] [--rmi-local] [--skip-python-cache] [--restore-git]"
      exit 0
      ;;
    *) echo "未知参数: $1" >&2; exit 1 ;;
  esac
  shift
done

if [[ ! -f "${APP_DIR}/docker-compose.yml" ]]; then
  echo "未找到 docker-compose.yml: ${APP_DIR}" >&2
  exit 1
fi

echo "==> compose 目录: ${APP_DIR}"
cd "${APP_DIR}"

DOWN=(docker compose down --remove-orphans)
[[ "${REMOVE_VOLUMES}" -eq 1 ]] && DOWN+=(-v)
[[ "${REMOVE_RMI_LOCAL}" -eq 1 ]] && DOWN+=(--rmi local)

echo "==> ${DOWN[*]}"
"${DOWN[@]}"

if [[ "${SKIP_PY_CACHE}" -eq 0 ]]; then
  echo "==> 清理 App 内 __pycache__ / *.pyc ..."
  find "${APP_DIR}" -type d -name '__pycache__' -print0 2>/dev/null |
    while IFS= read -r -d '' d; do rm -rf "${d}"; done || true
  find "${APP_DIR}" -type f -name '*.pyc' -delete 2>/dev/null || true
fi

if [[ "${RESTORE_GIT}" -eq 1 ]]; then
  echo ""
  echo "警告：将在 ${REPO_ROOT} 执行 git restore 与 git clean -fd，未提交更改将丢失。"
  read -r -p "请输入大写 YES 继续: " confirm
  if [[ "${confirm}" != "YES" ]]; then
    echo "已跳过 Git 回撤。"
    exit 0
  fi
  cd "${REPO_ROOT}"
  git restore --staged --worktree .
  git clean -fd
  echo "==> Git 工作区已恢复。"
fi

echo "==> 完成。"
