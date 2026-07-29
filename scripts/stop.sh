#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"
CONTAINER_NAME="project-management-mvp"

if command -v docker >/dev/null 2>&1; then
  DOCKER_BIN="docker"
elif [ -x "/Applications/Docker.app/Contents/Resources/bin/docker" ]; then
  DOCKER_BIN="/Applications/Docker.app/Contents/Resources/bin/docker"
else
  echo "Docker is not installed or not on PATH."
  exit 1
fi

if "$DOCKER_BIN" compose version >/dev/null 2>&1; then
  if ! "$DOCKER_BIN" info >/dev/null 2>&1; then
    echo "Docker is installed, but the daemon is not running."
    exit 1
  fi
  "$DOCKER_BIN" compose down
  exit 0
fi

if ! "$DOCKER_BIN" info >/dev/null 2>&1; then
  echo "Docker is installed, but the daemon is not running."
  exit 1
fi

"$DOCKER_BIN" rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true
