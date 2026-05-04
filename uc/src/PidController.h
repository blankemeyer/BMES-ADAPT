/**
 * @file PidController.h
 */

#ifndef ADAPT_PID_CONTROLLER_H
#define ADAPT_PID_CONTROLLER_H

namespace adapt
{

using PidDuration = unsigned long;

class PidController
{
public:
  float
  get_setpoint () const
  {
    return this->setpoint;
  }

  float
  get_kp () const
  {
    return this->kp;
  }

  float
  get_ki () const
  {
    return this->ki;
  }

  float
  get_kd () const
  {
    return this->kd;
  }

  void
  set_setpoint (float new_setpoint)
  {
    this->setpoint = new_setpoint;
  }

  void
  set_kp (float new_kp)
  {
    this->kp = new_kp;
  }

  void
  set_ki (float new_ki)
  {
    this->ki = new_ki;
  }

  void
  set_kd (float new_kd)
  {
    this->kd = new_kd;
  }

  float update (PidDuration dt, float proc_var);

private:
  float setpoint{ 0.f };
  float kp{ 0.f };
  float ki{ 0.f };
  float kd{ 0.f };
  float integral{ 0.f };
  float prev_error{ 0.f };
};

} // namespace adapt

#endif
