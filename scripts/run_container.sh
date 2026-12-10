#!/bin/bash

# Запуск контейнера с пробросом GUI (Gazebo, RViz):
#   scripts/run_container.sh            — интерактивный bash
#   scripts/run_container.sh <команда>  — выполнить команду в контейнере
#
# src/ и scripts/ монтируются с хоста, поэтому изменения исходников
# и сохранённые карты (src/asump_localization/maps/) видны сразу.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
IMAGE_NAME="surfex_ml_internship:latest"
CONTAINER_NAME="surfex_sim"

if ! docker image inspect "$IMAGE_NAME" >/dev/null 2>&1; then
    echo "Образ $IMAGE_NAME не найден. Сначала выполните: scripts/build_image.sh" >&2
    exit 1
fi

if docker ps -q -f "name=^/${CONTAINER_NAME}$" | grep -q .; then
    echo "Контейнер $CONTAINER_NAME уже запущен." >&2
    echo "Откройте в нём окно: scripts/exec_container.sh" >&2
    exit 1
fi

# Разрешаем root из контейнера подключаться к X-серверу (GUI)
xhost +local:root >/dev/null

# Аппаратное ускорение графики, если доступно
GPU_ARGS=()
if [ -d /dev/dri ]; then
    GPU_ARGS+=(--device=/dev/dri)
fi

docker run -it --rm \
    --name "$CONTAINER_NAME" \
    --network host \
    -e DISPLAY="${DISPLAY:-:0}" \
    -e QT_X11_NO_MITSHM=1 \
    -v /tmp/.X11-unix:/tmp/.X11-unix:rw \
    "${GPU_ARGS[@]}" \
    -v "$REPO_ROOT/src":/ros2_ws/src/surfex_ml_internship/src \
    -v "$REPO_ROOT/scripts":/ros2_ws/src/surfex_ml_internship/scripts \
    "$IMAGE_NAME" "${@:-bash}"
