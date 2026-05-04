#include "PidController.h"

using namespace adapt;

float
PidController::update (PidDuration dt, float proc_var)
{
  if (dt == 0)
    dt = 1;

  float error = this->setpoint - proc_var;
  float deriv = (error - this->prev_error) / static_cast<float> (dt);

  this->integral += error * static_cast<float> (dt);
  this->prev_error = error;

  return (kp * error) + (ki * this->integral) + (kd * deriv);
}
