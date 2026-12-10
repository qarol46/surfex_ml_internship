#!/bin/bash

# Открытие нового терминала (bash) в уже запущенном контейнере:
#   scripts/exec_container.sh
# Можно вызывать несколько раз — каждый вызов открывает новое окно.

set -e

CONTAINER_NAME="surfex_sim"

if ! docker ps -q -f "name=^/${CONTAINER_NAME}$" | grep -q .; then
    echo "Контейнер $CONTAINER_NAME не запущен. Сначала выполните: scripts/run_container.sh" >&2
    exit 1
fi

docker exec -it "$CONTAINER_NAME" bash
