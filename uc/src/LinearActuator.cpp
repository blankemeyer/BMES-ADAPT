#include "LinearActuator.h"

using namespace adapt::la;

LinearActuator::LinearActuator (Hal::Pin fwd_pin, Hal::Pin bwd_pin)
    : pin_table{ bwd_pin, fwd_pin }
{
}

void
LinearActuator::begin ()
{
  g_hal.configure_pin (this->pin_table[0], Hal::PinMode::Output);
  g_hal.configure_pin (this->pin_table[1], Hal::PinMode::Output);
}

void
LinearActuator::move (Vector vector)
{
  this->move (vector.direction, vector.speed);
}

void
LinearActuator::move (Direction direction, Speed speed)
{
  auto active_idx = static_cast<uint8_t> (direction);
  // The inactive pin is the pin that's not the active pin. So if the active
  // pin is index 0, the inactive pin is index 1, etc.
  auto inactive_idx = static_cast<uint8_t> (active_idx == 0);

  g_hal.pulse (this->pin_table[active_idx], speed);
  g_hal.write_digital (this->pin_table[inactive_idx], Hal::DigitalValue::Low);
}

void
LinearActuator::stop ()
{
  g_hal.write_digital (this->pin_table[0], Hal::DigitalValue::Low);
  g_hal.write_digital (this->pin_table[1], Hal::DigitalValue::Low);
}
