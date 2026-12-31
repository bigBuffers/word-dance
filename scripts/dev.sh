#!/usr/bin/env bash
# The launcher runs npm run dev and implements --reload itself so that the
# backend keeps its private API socket while Python code changes.
set -euo pipefail
umask 077
cd -P "$(dirname "$0")/.."
if [[ ${WD_DEV_REAL_CLAUDE:-0} != 0 ]]; then
  echo "隔离开发环境不支持 WD_DEV_REAL_CLAUDE，请取消该设置。" >&2
  exit 2
fi
if [[ ! -x .venv/bin/python || ! -x frontend/node_modules/.bin/vite ]]; then
  echo "请先运行 make setup 安装项目依赖。" >&2
  exit 2
fi
exec env -i PATH="$PATH" LANG="${LANG:-en_US.UTF-8}" \
  WD_DEV=1 WD_REGISTRATION_MODE=open WD_CLAUDE_BIN="$PWD/backend/tests/fake_claude.py" \
  DEV_PORT="${DEV_PORT:-8011}" DEV_FRONTEND_PORT="${DEV_FRONTEND_PORT:-5173}" \
  DEV_PREVIEW_PORT="${DEV_PREVIEW_PORT:-4173}" DEV_DATA_DIR="${DEV_DATA_DIR:-.dev-data}" \
  .venv/bin/python -IB scripts/dev_server.py "$@"
