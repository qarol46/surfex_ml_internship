# surfex_ml_internship

Учебный workspace для стажировки: симуляция робота surfexunit в Gazebo, ручное
управление и построение карты склада с помощью RTAB-Map.

## Структура

```
src/
├── asump_description/    # URDF/xacro модель робота, меши
├── asump_sim/            # мир Gazebo (склад), модели, мост ros_gz, launch симуляции
├── asump_localization/   # RTAB-Map SLAM: launch, параметры, ноды lidar_odometry и pose_initializer
└── asump_teleop/         # клавиатурное управление: движение + синхронное поднятие/опускание щёток
scripts/
├── save_map.sh           # сохранение построенной карты
├── build_image.sh        # сборка Docker-образа
├── run_container.sh      # запуск контейнера (с пробросом GUI)
└── exec_container.sh     # новый терминал в запущенном контейнере
Dockerfile                # образ: ROS 2 Jazzy + зависимости + собранный workspace
```

## Требования

- Ubuntu 24.04
- ROS 2 Jazzy
- Gazebo Harmonic (ставится вместе с `ros-jazzy-ros-gz`)

## Установка зависимостей

```bash
sudo apt update
sudo apt install -y \
  python3-colcon-common-extensions \
  ros-jazzy-ros-gz \
  ros-jazzy-rtabmap-ros \
  ros-jazzy-nav2-map-server \
  ros-jazzy-realsense2-description \
  ros-jazzy-pcl-ros
```

Либо через rosdep из корня workspace:

```bash
cd ~/ros2_ws
rosdep install --from-paths src/surfex_ml_internship/src --ignore-src -r -y
```

## Сборка

```bash
cd ~/ros2_ws
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-select asump_description asump_sim asump_localization asump_teleop
source install/setup.bash
```

`source install/setup.bash` нужно выполнять в каждом новом терминале
(или добавьте строку в `~/.bashrc`).

## Запуск в Docker

Вместо установки ROS на хост можно собрать образ на базе `ros:jazzy-ros-base`
со всеми зависимостями и уже собранным workspace. Требуется только Docker.

1. Сборка образа (выполняется один раз, занимает продолжительное время):

   ```bash
   scripts/build_image.sh
   ```

2. Запуск контейнера `surfex_sim` с пробросом GUI (Gazebo, RViz отображаются
   на хосте через X11):

   ```bash
   scripts/run_container.sh
   ```

   Внутри контейнера ROS и workspace уже прописаны в `.bashrc`, можно сразу:

   ```bash
   ros2 launch asump_sim launch_sim.launch.py
   ```

3. Дополнительные терминалы в том же контейнере (для SLAM, телеуправления,
   сохранения карты):

   ```bash
   scripts/exec_container.sh
   ```

Каталоги `src/` и `scripts/` монтируются с хоста, поэтому правки исходников и
сохранённые карты (`src/asump_localization/maps/`) доступны на хосте сразу.
После изменения C++-кода или ресурсов пакета пересоберите его внутри
контейнера:

```bash
cd /ros2_ws && colcon build --symlink-install --packages-select <пакет>
```

> При первом запуске симуляции в контейнере Gazebo скачивает модели с
> Gazebo Fuel — контейнеру нужен интернет (используется `--network host`).

## Запуск симуляции

```bash
ros2 launch asump_sim launch_sim.launch.py
```

Запускаются Gazebo с миром склада, робот, robot_state_publisher и мост
`ros_gz_bridge` (топики `/cmd_vel`, `/scan`, `/odom`, камеры, ультразвук).

> При первом запуске Gazebo скачивает модели стеллажей и паллет с
> Gazebo Fuel — нужен интернет, загрузка может занять несколько минут.

Аргументы launch-файла:
- `use_rviz_arg:=true` — дополнительно открыть RViz с конфигом симуляции
  (по умолчанию `false`).

## Ручное управление

В отдельном терминале:

```bash
source ~/ros2_ws/install/setup.bash
ros2 run asump_teleop teleop_keyboard
```

Нода публикует в `/cmd_vel`, мост передаёт команды в Gazebo. Управление —
клавиши `i`/`j`/`l`/`,` (вперёд/влево/вправо/назад, также диагонали
`u`/`o`/`m`/`.`), `k` — стоп, скорость — `q`/`z` (обе), `w`/`x` (линейная),
`e`/`c` (угловая).

Щётки управляются синхронно позиционными контроллерами
(`gz-sim-joint-position-controller-system`, топики `/left_brush_cmd` и
`/right_brush_cmd` типа `std_msgs/Float64`):
- `b` — опустить щётки в рабочее положение (нижний предел `-1.855` рад);
- `n` — поднять щётки в транспортное положение (`0` рад).

Пределы соответствуют ограничениям `left_brush_joint`/`right_brush_joint`
в URDF; их можно переопределить параметрами ноды `brush_down_position` и
`brush_up_position`.

## Построение карты (RTAB-Map)

1. Запустите симуляцию (см. выше).
2. Во втором терминале запустите SLAM:

   ```bash
   ros2 launch asump_localization rtabmap_slam_multicam.launch.py
   ```

   Поднимаются: синхронизация RGB-D камер, ICP-одометрия по лидару
   (`lidar_odometry_node`, TF `odom -> base_footprint`), нода `rtabmap`
   и RViz с картой.

3. В третьем терминале запустите телеуправление и объезжайте склад,
   пока карта в RViz не перестанет пополняться.

Аргументы:
- `use_rear_camera:=false` — SLAM только по фронтальной камере
  (по умолчанию используются обе: фронтальная и задняя);
- `database_path:=/path/to/rtabmap.db` — куда писать базу
  (по умолчанию `~/.ros/rtabmap.db`).

> **Важно:** в режиме маппинга RTAB-Map стартует с флагом `-d`, т.е.
> **удаляет базу по `database_path` при запуске**. Если база вам нужна —
> сохраните её заранее или укажите другой путь.

## Сохранение карты

Не останавливая маппинг (нода `rtabmap` должна публиковать топик `/map`),
выполните:

```bash
~/ros2_ws/src/surfex_ml_internship/scripts/save_map.sh
```

Скрипт сохраняет 2D-карту в `src/asump_localization/maps/`:
`asump_map.pgm` (occupancy grid) и `asump_map.yaml` (метаданные).

После этого пересоберите пакет, чтобы файлы попали в `install`:

```bash
colcon build --symlink-install --packages-select asump_localization
```