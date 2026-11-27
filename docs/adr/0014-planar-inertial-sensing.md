# ADR 0014: planar IMU and calibrated relative yaw (TRA-45)

Status: proposed; commit and publish before any IMU benchmark outcomes.
Dependency TRA-44 accepted at b5a6e42/PR9 with CI138 passed. No benchmark before
this protocol is frozen. Scope: inertial surrogate for the current planar body,
not 3D attitude/flight stabilization or a model of real contact impulses.

## Sensor and frame decision

Use body FLU (x forward, y left, z up), positive yaw counterclockwise in the
mathematical simulator plane. The SVG rendering's screen y direction must not
define sensor axes. [REP103](https://raw.githubusercontent.com/ros-infrastructure/rep/master/rep-0103.rst)
documents this convention; [Imu.msg](https://raw.githubusercontent.com/ros/common_msgs/noetic-devel/sensor_msgs/msg/Imu.msg)
documents rad/s and m/s^2 units. No ROS dependency is added.

The simulated transducer alone may access pose/time truth. At each actual step,
compute angular rate from shortest signed heading difference / elapsed time;
require the configured maximum step rotation <pi to prevent wrap aliasing.
Average world velocity = position difference / dt; acceleration proxy = change
in that average velocity / dt, rotated into current body axes. Specific-force
z=+g on this level planar body. This endpoint finite difference cannot resolve
within-step impacts/3D dynamics. Initial velocity is zero at reset. Captures
represent interval averages/differences ending at their timestamp.

Add independent per-axis Gaussian noise and constant biases from TOML. Standard
deviations are per discrete sample, NOT continuous noise densities; no datasheet
or hardware calibration claim. [Kalibr's original documentation](https://github.com/ethz-asl/kalibr/wiki/IMU-Noise-Model)
distinguishes sampled noise and time-varying bias. Here bias random walk,
temperature drift, saturation, vibration and correlation are explicitly absent.

## Calibration and estimation

Fit one stationary calibration per noise seed (five fits), before all motion:
200 independent samples of nominal angular rate(0,0,0) and specific force(0,0,g).
Estimate gyro bias as sample mean; estimate accel bias as mean minus nominal
gravity. The fitter receives measured vectors and nominal gravity only, never
the injected bias, simulator pose or future motion. Save samples, fitted biases
and content-derived calibration IDs before evaluating any moving episode.
Reuse the same fitted device calibration across scenes and policies.

Motion RNG domain `d4x-imu-motion-v1:<noise_seed>:<scene>:<policy>` is independent
of `d4x-imu-calibration-v1:<noise_seed>`, scene generation and policy RNG.
At every sample draw gyro xyz noise first, then accel xyz noise. Existing
RandomPolicy uses its own scene seed; heuristic remains unchanged.

Relative yaw starts at zero with no global heading input. Integrate measured
gyro z minus the fitted bias using actual timestamp differences. Compare to the
same raw-gyro integration without bias removal, and a command-only diagnostic
integrating executed differential wheel rates. Command odometry may be exact
in ideal no-contact motion and wrong when the simulator rolls back contact;
do not require or claim calibrated gyro always beats it.

Package raw gyro3(rad/s), raw accelerometer3(m/s^2) and estimated relative yaw1
(rad, episode-heading frame) with current range/energy channels under TRA-44.
Attach calibration ID, keep confidence unknown. Pose/true yaw/true inertial
quantities belong only to separate audit records. Estimator inputs are timestamp,
gyro measurement and fitted bias; no environment argument. Neither scripted
control gains new IMU features, and no learned-policy improvement is claimed.

## Frozen experiment and gate

TOML is authoritative: five noise seeds x20 new scenes20000--20019 x existing
random/heuristic controls x200 maximum motion steps =200 episodes/40,000 steps.
Calibration1000 stationary samples is separate and does not consume motion or
claim a measured real calibration energy cost. Default GroundEnv parameters
otherwise unchanged; all actuation remains through its independent supervisor.

Per seed/policy compute RMS of wrapped endpoint yaw error across20 scenes, then
average five noise-seed RMS values per policy. Gate for EACH policy: corrected
mean endpoint RMS<=0.1rad, >=50% reduction versus raw gyro, and improvement in
>=4/5 noise seeds. Report all seeds, raw/command estimates, angular trajectories,
contact counts, durations and measured-versus-truth gyro/accel RMSE. Report bias
estimation errors separately, never provide true bias to the estimator. No
selection or tuning on motion outcomes. Failure keeps TRA-45 In Progress.

## Evidence and limits

Run full protocol twice with sockets/connection/DNS denied; all raw artifacts
byte-identical within a locked platform. Version compact results/manifest/
verification in `experiments/session-12-imu/`; raw calibration samples and40,000
sensor/audit records ignored under runs. Hash consumed source, protocol, runtime,
geometries, calibrations and raw files. No overwrite. Test known noiseless rate,
gravity and acceleration, bias fitting without truth, timestamp rejection,
contact versus command odometry, frame/feature separation and complete replay.

This can accept a bounded planar IMU/relative-orientation simulation deliverable,
not absolute yaw observability, drift-free localization, roll/pitch estimation,
flight attitude, real sensor/energy calibration or physical safety. New sensors
do not retroactively repair failed world-model or skill-transfer gates.
Evaluation20000--20019 becomes spent; reserve100--104 stays untouched.
