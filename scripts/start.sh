#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"
CONTAINER_NAME="project-management-mvp"
IMAGE_NAME="project-management-mvp"
USE_COMPOSE="false"

if command -v docker >/dev/null 2>&1; then
  DOCKER_BIN="docker"
elif [ -x "/Applications/Docker.app/Contents/Resources/bin/docker" ]; then
  DOCKER_BIN="/Applications/Docker.app/Contents/Resources/bin/docker"
else
  echo "Docker is not installed or not on PATH. Start Docker Desktop, then try again."
  exit 1
fi

if "$DOCKER_BIN" compose version >/dev/null 2>&1; then
  COMPOSE_CMD=("$DOCKER_BIN" compose)
  USE_COMPOSE="true"
elif command -v docker-compose >/dev/null 2>&1; then
  COMPOSE_CMD=("docker-compose")
  USE_COMPOSE="true"
else
  echo "Docker Compose is not available. Install the Compose plugin and try again."
  echo "Falling back to docker run."
fi

if ! "$DOCKER_BIN" info >/dev/null 2>&1; then
  echo "Docker is installed, but the daemon is not running."
  echo "Start Docker Desktop, then try again."
  exit 1
fi

if [ "$USE_COMPOSE" = "true" ]; then
  "${COMPOSE_CMD[@]}" up --build
  exit 0
fi

"$DOCKER_BIN" build -t "$IMAGE_NAME" .
"$DOCKER_BIN" rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true
"$DOCKER_BIN" run -d \
  --name "$CONTAINER_NAME" \
  --env-file .env \
  -p 8000:8000 \
  "$IMAGE_NAME"
