#!/bin/bash

# Сборка Docker-образа с ROS 2 Jazzy и собранным workspace:
#   scripts/build_image.sh
# Дополнительные аргументы пробрасываются в docker build,
# например: scripts/build_image.sh --no-cache

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
IMAGE_NAME="surfex_ml_internship:latest"

docker build -t "$IMAGE_NAME" "$@" "$REPO_ROOT"

echo "✓ Образ собран: $IMAGE_NAME"
echo "Запуск контейнера: scripts/run_container.sh"
