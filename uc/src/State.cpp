#include "State.h"
#include "LinearActuator.h"

using namespace adapt;

State::State ()
{
  // TODO
  this->force_pid_controller.set_kp (1.f);
  this->angle_pid_controller.set_kp (1.f);
}

void
State::move (Context &ctx, la::Vector vector, MotionLifetime &&lifetime)
{
  ctx.lin_act.move (vector);
  motion_lifetime.start ();

  this->kind = StateKind::Manual;
  this->motion_lifetime = lifetime;
}

void
State::stop (Context &ctx)
{
  ctx.lin_act.stop ();
  this->kind = StateKind::Stopped;
}

void
State::start_pid (Context &ctx, ControlVarKind cv_kind, float setpoint)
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

void
State::update (Context &ctx, TimeMs dt_ms)
{
  float pid_proc_var;
  float pid_output;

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

    default:
      __builtin_unreachable ();
    }
}

void
State::update_manual (Context &ctx)
{
  if (this->motion_lifetime.is_expired ())
    this->stop (ctx);
}

void
State::update_force_pid (Context &ctx, TimeMs dt_ms)
{
  auto proc_var = ctx.scale.get_force_n ();
  auto output = this->force_pid_controller.update (dt_ms, proc_var);
  this->update_pid (ctx, dt_ms, output);
}

void
State::update_angle_pid (Context &ctx, TimeMs dt_ms)
{
  auto proc_var = ctx.imu.get_angle_rad ();
  auto output = this->angle_pid_controller.update (dt_ms, proc_var);
  this->update_pid (ctx, dt_ms, output);
}

void
State::update_pid (Context &ctx, TimeMs dt_ms, float output)
{
  float abs_output = (output >= 0.f) ? output : -output;
  auto direction
      = (output >= 0.f) ? la::Direction::Forward : la::Direction::Backward;

  auto speed = static_cast<la::Speed> (255.f * abs_output);
  if (speed > 255)
    speed = 255;

  ctx.lin_act.move (direction, speed);
}
