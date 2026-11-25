#include "State.h"

using namespace adapt;

static constexpr float DEFAULT_FORCE_PID_KP = 1.f; // TODO
static constexpr float DEFAULT_ANGLE_PID_KP = 30.f;

State::State ()
{
  this->force_pid_controller.set_kp (DEFAULT_FORCE_PID_KP);
  this->angle_pid_controller.set_kp (DEFAULT_ANGLE_PID_KP);
}

void
State::move (Context &ctx, la::Vector vector, MotionLifetime &&lifetime)
{
  ctx.lin_act.move (vector);
  lifetime.start ();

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
