#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [ -f ".venv/bin/activate" ]; then
  # shellcheck disable=SC1091
  source ".venv/bin/activate"
fi

if [ -f ".env" ]; then
  set -a
  # shellcheck disable=SC1091
  source ".env"
  set +a
fi

if [ -z "${GEMINI_API_KEY:-}" ]; then
  echo "Warning: GEMINI_API_KEY is not set. Create a .env file from .env.example before generating AI content."
fi

if [ ! -d "frontend/dist" ] && command -v npm >/dev/null 2>&1; then
  echo "Building frontend bundle..."
  (cd frontend && npm ci && npm run build)
fi

PORT="${PORT:-5000}"
cd "Flask Apps"
exec hypercorn flask_master:app --bind "0.0.0.0:${PORT}"
