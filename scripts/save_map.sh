#!/bin/bash

# Сохранение 2D карты из топика /map (RTAB-Map должен быть запущен):
#   src/asump_localization/maps/asump_map.pgm   — occupancy grid
#   src/asump_localization/maps/asump_map.yaml  — метаданные карты

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MAP_DIR="$SCRIPT_DIR/../src/asump_localization/maps"

mkdir -p "$MAP_DIR"

ros2 run nav2_map_server map_saver_cli \
    -f "$MAP_DIR/asump_map" \
    --ros-args \
    -p save_map_timeout:=10.0 \
    -p free_thresh:=0.25 \
    -p occupied_thresh:=0.65

echo "✓ Карта сохранена в $MAP_DIR (asump_map.pgm, asump_map.yaml)"
echo "Пересоберите пакет, чтобы файлы попали в install:"
echo "  colcon build --symlink-install --packages-select asump_localization"
