#ifndef ADAPT_LINEAR_ACTUATOR_H
#define ADAPT_LINEAR_ACTUATOR_H

#include "Hal.h"

namespace adapt
{

class LinearActuator
{
public:
  LinearActuator (Hal &hal);

  void begin ();
  bool is_moving () const;
  void update ();
  void start_pid ();
  void move (TimeMs duration_ms, int dir);
  void stop ();
  void continuous (int dir);
  void set_pid_velocity (float velocity);

private:
  Hal &hal;
  TimeMs motion_start_time{ 0 };
  TimeMs motion_duration_ms{ 0 };
  int active_pwm_pin;
  int inactive_pwm_pin;
  bool in_pid{ false };

  void configure_pins ();
  void actuate (int dir);
};

} // namespace adapt

#endif
