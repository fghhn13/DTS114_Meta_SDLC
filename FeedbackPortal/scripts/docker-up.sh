#!/usr/bin/env bash
# Docker：在 FeedbackPortal 根目录执行 compose（见 deploy/docker-compose.yml）
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
exec docker compose -f deploy/docker-compose.yml up --build "$@"
