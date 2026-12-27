# RViz Run Checklist (Part 3 / Part 6)

Completed for the recorded FAST-LIO2 and Point-LIO runs of 2026-12-27 (`results/demo/`).

## Before launching

- [x] ROS 2 Humble and `install/setup.bash` sourced (`livox_ros_driver2` is built in the same workspace).
- [x] `configs/fastlio2_override.yaml` and `configs/pointlio_override.yaml` checked against the bag.
- [x] Bag contains the LiDAR topic `/velodyne_points_0` (3178 scans) and the IMU topic `/imu/data`
      (31808 messages).
- [x] Bags and videos are ignored by Git.

## Launch and visual checks

- [x] The run scripts start without fatal errors.
- [x] RViz opens with `configs/fastlio2.rviz` or `configs/pointlio.rviz`.
- [x] Fixed frame is `camera_init`.
- [x] The registered cloud `/cloud_registered` is visible for both methods. `/Laser_map` is not used,
      because FAST-LIO2 publishes it only when `map_en` is true.
- [x] The trajectory `/path` and the odometry (`/Odometry` or `/aft_mapped_to_init`) are visible.
- [x] No transform errors in the saved logs.
- [x] The motion follows the bag. The car is parked for the first 84 s.
- [x] The recording shows the terminal and RViz.

## After the run

- [x] Logs and the odometry bag are saved in the run folder.
- [x] Point-LIO evaluated with `scripts/eval_evo.py`. For FAST-LIO2, the evaluated run is
      `results/part3/fastlio2_part3`.
- [x] Real errors added to `docs/error_log.md`.

## Expected odometry topics from pinned source (verified 2026-12-20)

| Package | Odometry topic | Path topic | Notes |
|---|---|---|---|
| `fast_lio` | `/Odometry` | `/path` | `src/laserMapping.cpp` publisher |
| `point_lio` | `/aft_mapped_to_init` | `/path` | `/odom_corrected` used only by the corrected-odom launch files |
