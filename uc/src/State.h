#ifndef ADAPT_STATE_H
#define ADAPT_STATE_H

#include "Imu.h"
#include "LinearActuator.h"
#include "MotionLifetime.h"
#include "PidController.h"
#include "Scale.h"

#include <stdint.h>

namespace adapt
{

enum class StateKind : uint8_t
{
  Stopped,
  Manual,
  ForcePid,
  AnglePid,
};

enum class ControlVarKind : uint8_t
{
  Force,
  Angle,
};

struct Context
{
  LinearActuator &lin_act;
  Scale &scale;
  Imu &imu;
};

class State
{
public:
  State ();

  void move (Context &ctx, la::Vector vector, MotionLifetime &&lifetime);
  void stop (Context &ctx);
  void start_pid (Context &ctx, ControlVarKind cv_kind, float setpoint);
  void update (Context &ctx, TimeMs dt_ms);

private:
  void update_manual (Context &ctx);
  void update_force_pid (Context &ctx, TimeMs dt_ms);
  void update_angle_pid (Context &ctx, TimeMs dt_ms);
  void update_pid (Context &ctx, TimeMs dt_ms, float proc_var);

  StateKind kind{ StateKind::Stopped };
  PidController force_pid_controller;
  PidController angle_pid_controller;
  MotionLifetime motion_lifetime;
};

} // namespace adapt

#endif
