#include "LinearActuator.h"

#include "Hal.h"
#include "config.h"

using namespace adapt;

LinearActuator::LinearActuator (Hal &hal) : hal{ hal } {}

void
LinearActuator::begin ()
{
  this->configure_pins ();
}

void
LinearActuator::configure_pins ()
{
  this->hal.configure_pin (LIN_ACT_RPWM_PIN, PinMode::Output);
  this->hal.configure_pin (LIN_ACT_LPWM_PIN, PinMode::Output);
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
      && (this->hal.get_time_ms () - this->motion_start_time
          > this->motion_duration_ms))
    this->stop ();
}

void
LinearActuator::start_pid ()
{
  this->in_pid = true;
  this->actuate (1);
}

void
LinearActuator::move (TimeMs duration_ms, int dir)
{
  this->actuate (dir);
  this->motion_start_time = this->hal.get_time_ms ();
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
  this->hal.write_digital (this->active_pwm_pin, DigitalValue::High);
  this->hal.write_digital (this->inactive_pwm_pin, DigitalValue::Low);
}

void
LinearActuator::stop ()
{
  this->hal.write_digital (LIN_ACT_RPWM_PIN, DigitalValue::Low);
  this->hal.write_digital (LIN_ACT_LPWM_PIN, DigitalValue::Low);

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

  auto vel_quant = static_cast<int> (256.f * velocity);
  auto speed_quant = (vel_quant >= 0) ? vel_quant : -vel_quant;
  auto pwm_duty
      = (speed_quant <= 255) ? static_cast<PwmDuty> (speed_quant) : 255;

  if (vel_quant >= 0)
    {
      this->hal.write_pwm (LIN_ACT_RPWM_PIN, pwm_duty);
      this->hal.write_digital (LIN_ACT_LPWM_PIN, DigitalValue::Low);
    }
  else
    {
      this->hal.write_digital (LIN_ACT_RPWM_PIN, DigitalValue::Low);
      this->hal.write_pwm (LIN_ACT_LPWM_PIN, pwm_duty);
    }
}
