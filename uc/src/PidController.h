/**
 * @file PidController.h
 */

#ifndef ADAPT_PID_CONTROLLER_H
#define ADAPT_PID_CONTROLLER_H

namespace adapt
{

/**
 * @brief A span of time, used for integrating error within the PID loop.
 *
 * This quantity has arbitrary units.
 */
using PidDuration = unsigned long;

/**
 * @brief A simple PID controller with configurable parameters.
 */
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

  /**
   * @brief Performs an iteration of the PID loop.
   *
   * @param[in] dt The time (in arbitrary units) since the last PID update.
   * @param[in] proc_var The current value of the process variable.
   * @return The suggested value of the control variable.
   */
  float update (PidDuration dt, float proc_var);

private:
  float setpoint{ 0.f };
  float kp{ 0.f };
  float ki{ 0.f };
  float kd{ 0.f };

  /**
   * @brief The error accumulated over time.
   */
  float integral{ 0.f };

  /**
   * @brief The error from the previous iteration.
   */
  float prev_error{ 0.f };
};

} // namespace adapt

#endif
