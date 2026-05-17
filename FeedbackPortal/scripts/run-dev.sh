#!/usr/bin/env bash
# 本地开发：在 FeedbackPortal 根目录运行 python -m app
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export ADMIN_TOKEN="${ADMIN_TOKEN:-change-me-admin-token-ascii-only}"
export SECRET_KEY="${SECRET_KEY:-dev-secret-change-me}"
echo "WorkingDirectory: $ROOT"
exec python -m app
