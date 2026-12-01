# Credits

`unitree_rl_gym/` is vendored from
[github.com/unitreerobotics/unitree_rl_gym](https://github.com/unitreerobotics/unitree_rl_gym)
(BSD 3-Clause License, © Unitree Robotics; see `unitree_rl_gym/LICENSE`).

Local modifications are limited to `unitree_rl_gym/deploy/deploy_mujoco/deploy_mujoco.py`:

- Removed the Isaac Gym / `legged_gym` dependency (repo root is resolved from the script's path) so it runs with MuJoCo only.
- Added a spacebar pause/resume toggle via the passive viewer's `key_callback`.
