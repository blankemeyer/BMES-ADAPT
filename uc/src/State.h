/**
 * @file State.h
 */

#ifndef ADAPT_STATE_H
#define ADAPT_STATE_H

#include "Imu.h"
#include "LinearActuator.h"
#include "MotionLifetime.h"
#include "PidController.h"
#include "Scale.h"

namespace adapt
{

enum class StateKind : uint8_t
{
  Stopped,
  Manual,
  ForcePid,
  AnglePid,
};

/**
 * @brief A kind of PID control variable.
 */
enum class ControlVarKind : uint8_t
{
  Force,
  Angle,
};

template <typename Hal, typename Scale, typename Imu> struct Context
{
  LinearActuator<Hal> &lin_act;
  Scale &scale;
  Imu &imu;
};

template <typename Hal, typename Scale, typename Imu> class State
{
private:
  using Context = adapt::Context<Hal, Scale, Imu>;

public:
  State ()
  {
    this->force_pid_controller.set_kp (DEFAULT_FORCE_PID_KP);
    this->angle_pid_controller.set_kp (DEFAULT_ANGLE_PID_KP);
  }

  /**
   * @brief Starts manual control mode with a given motion.
   *
   * @param[in] vector The direction and speed with which to move the actuator.
   * @param[in] lifetime The lifetime of the motion.
   */
  void
  move (Context &ctx, la::Vector vector, MotionLifetime<Hal> &&lifetime)
  {
    ctx.lin_act.move (vector);
    lifetime.start ();

    this->kind = StateKind::Manual;
    this->motion_lifetime = lifetime;
  }

  /**
   * @brief Cancels any active motion.
   */
  void
  stop (Context &ctx)
  {
    ctx.lin_act.stop ();
    this->kind = StateKind::Stopped;
  }

  /**
   * @brief Starts PID control mode.
   *
   * @param[in] cv_kind The control variable.
   * @param[in] setpoint The PID setpoint.
   */
  void
  start_pid (Context &ctx, ControlVarKind cv_kind, float setpoint)
  {
    // TODO: zero integral

    switch (cv_kind)
      {
      case ControlVarKind::Force:
        this->force_pid_controller.set_setpoint (setpoint);
        this->kind = StateKind::ForcePid;
        break;

      case ControlVarKind::Angle:
        this->angle_pid_controller.set_setpoint (setpoint);
        this->kind = StateKind::AnglePid;
        break;
      }
  }

  /**
   * @brief Performs maintenance actions for the current control mode.
   *
   * This function should be called regularly in a loop.
   *
   * @param[in] dt_ms The time elapsed, in milliseconds, since the last update.
   */
  void
  update (Context &ctx, TimeMs dt_ms)
  {
    switch (this->kind)
      {
      case StateKind::Stopped:
        break;

      case StateKind::Manual:
        this->update_manual (ctx);
        break;

      case StateKind::ForcePid:
        this->update_force_pid (ctx, dt_ms);
        break;

      case StateKind::AnglePid:
        this->update_angle_pid (ctx, dt_ms);
        break;
      }
  }

private:
  static constexpr float DEFAULT_FORCE_PID_KP{ 1.f }; // TODO
  static constexpr float DEFAULT_ANGLE_PID_KP{ 30.f };

  void
  update_manual (Context &ctx)
  {
    if (this->motion_lifetime.is_expired ())
      this->stop (ctx);
  }

  void
  update_force_pid (Context &ctx, TimeMs dt_ms)
  {
    auto proc_var = ctx.scale.get_force_n ();
    auto output = this->force_pid_controller.update (dt_ms, proc_var);
    this->update_pid (ctx, output);
  }

  void
  update_angle_pid (Context &ctx, TimeMs dt_ms)
  {
    auto proc_var = ctx.imu.get_angle_rad ();
    auto output = this->angle_pid_controller.update (dt_ms, proc_var);
    this->update_pid (ctx, output);
  }

  void
  update_pid (Context &ctx, float output)
  {
    float abs_output = (output >= 0.f) ? output : -output;
    auto direction
        = (output >= 0.f) ? la::Direction::Forward : la::Direction::Backward;
    float desired_speed = 255.f * abs_output;

    la::Speed speed;
    if (desired_speed > 255.f)
      speed = 255;
    else if (desired_speed < 1.f)
      speed = 0;
    else if (desired_speed < 128.f)
      speed = 128;
    else
      speed = static_cast<la::Speed> (desired_speed);

    ctx.lin_act.move (direction, speed);
  }

  StateKind kind{ StateKind::Stopped };
  PidController force_pid_controller;
  PidController angle_pid_controller;
  MotionLifetime<Hal> motion_lifetime;
};

} // namespace adapt

#endif
