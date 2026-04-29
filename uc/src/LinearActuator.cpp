#include "LinearActuator.h"

#include "config.h"

#include <Arduino.h>

void
LinearActuator::begin ()
{
  this->configure_pins ();
}

void
LinearActuator::configure_pins ()
{
  pinMode (LIN_ACT_RPWM_PIN, OUTPUT);
  pinMode (LIN_ACT_LPWM_PIN, OUTPUT);
}

bool
LinearActuator::is_moving () const
{
  return this->in_pid || this->motion_duration_ms > 0;
}

void
LinearActuator::update ()
{
  if (this->is_moving () && !this->in_pid
      && (millis () - this->motion_start_time > this->motion_duration_ms))
    this->stop ();
}

void
LinearActuator::start_pid ()
{
  this->in_pid = true;
  this->actuate (1);
}

void
LinearActuator::move (unsigned int duration_ms, int dir)
{
  this->actuate (dir);
  this->motion_start_time = millis ();
  this->motion_duration_ms = duration_ms;
}

void
LinearActuator::actuate (int dir)
{
  switch (dir)
    {
    case 0:
      this->active_pwm_pin = LIN_ACT_LPWM_PIN;
      this->inactive_pwm_pin = LIN_ACT_RPWM_PIN;
      break;
    case 1:
      this->active_pwm_pin = LIN_ACT_RPWM_PIN;
      this->inactive_pwm_pin = LIN_ACT_LPWM_PIN;
      break;
    }
  digitalWrite (this->active_pwm_pin, HIGH);
  digitalWrite (this->inactive_pwm_pin, LOW);
}

void
LinearActuator::stop ()
{
  digitalWrite (LIN_ACT_RPWM_PIN, LOW);
  digitalWrite (LIN_ACT_LPWM_PIN, LOW);

  this->motion_duration_ms = 0;
  this->in_pid = false;
}

void
LinearActuator::continuous (int dir)
{
  this->actuate (dir);
  this->motion_duration_ms = 0; // no timeout
}

void
LinearActuator::set_pid_velocity (float velocity)
{
  if (!this->in_pid)
    return;

  int vel_quant = static_cast<int> (256.f * velocity);
  int speed_quant = (vel_quant >= 0) ? vel_quant : -vel_quant;
  int sat_speed_quant = constrain (speed_quant, 0, 255);

  if (vel_quant >= 0)
    {
      analogWrite (LIN_ACT_RPWM_PIN, sat_speed_quant);
      digitalWrite (LIN_ACT_LPWM_PIN, LOW);
    }
  else
    {
      digitalWrite (LIN_ACT_RPWM_PIN, LOW);
      analogWrite (LIN_ACT_LPWM_PIN, sat_speed_quant);
    }
}
