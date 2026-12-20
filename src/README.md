# `src/` — pinned upstream ROS 2 packages

This directory is intentionally **not** populated in Git. Fetch the two upstream
packages at the exact pinned commits with:

```bash
bash scripts/fetch_sources.sh
```

| Folder | Upstream repository | Branch / pinned commit | Package |
|---|---|---|---|
| `src/FAST_LIO_ROS2/` | <https://github.com/SaxionMechatronics/FAST_LIO_ROS2.git> | `ros2` @ `60c76192e83c078e5817f57aed05af2e2edfa23d` | `fast_lio` |
| `src/point_lio_ros2/` | <https://github.com/dfloreaa/point_lio_ros2.git> | `main` @ `a8e2d0d5090af97ead8dd4fac3d37cf3dbb33ff7` | `point_lio` |

> **Correction:** the assignment sheet lists `dfloraaa/point_lio_ros2`; that
> URL returns "repository not found". The actual upstream repository is
> `dfloreaa/point_lio_ros2` (Daniel Florea). Verified on 2026-12-20.

Additional dependency required by **both** packages at build time (per their
READMEs): `livox_ros_driver2` must be installed and sourced before building.
See `README.md` and `docs/error_log.md`.

The `src/` folder itself and this README are tracked so the pinned commits are
recorded in the repository; the cloned folders are ignored by `.gitignore`.
