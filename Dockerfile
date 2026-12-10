# ROS 2 Jazzy (Ubuntu 24.04) + Gazebo Harmonic
FROM ros:jazzy-ros-base

ENV DEBIAN_FRONTEND=noninteractive

# Зависимости проекта (см. README)
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3-colcon-common-extensions \
    ros-jazzy-ros-gz \
    ros-jazzy-rtabmap-ros \
    ros-jazzy-teleop-twist-keyboard \
    ros-jazzy-nav2-map-server \
    ros-jazzy-realsense2-description \
    ros-jazzy-pcl-ros \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /ros2_ws

# Исходники пакетов
COPY src/ src/surfex_ml_internship/src/

# Остальные зависимости через rosdep
# (apt-get update обязателен: выше кэш apt очищен, а rosdep вызывает apt-get install без update)
RUN apt-get update \
    && rosdep update \
    && rosdep install --from-paths src --ignore-src -r -y \
    && rm -rf /var/lib/apt/lists/*

# Сборка workspace
RUN . /opt/ros/jazzy/setup.sh && \
    colcon build --symlink-install \
        --packages-select asump_description asump_sim asump_localization

# Вспомогательные скрипты (save_map.sh и др.)
COPY scripts/ src/surfex_ml_internship/scripts/

# Автоматический source ROS и workspace в каждом новом bash
RUN echo "source /opt/ros/jazzy/setup.bash" >> /root/.bashrc && \
    echo "source /ros2_ws/install/setup.bash" >> /root/.bashrc

CMD ["bash"]
