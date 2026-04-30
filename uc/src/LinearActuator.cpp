#include "LinearActuator.h"

#include "Hal.h"

using namespace adapt;
using namespace adapt::la;

LinearActuator::LinearActuator (Hal &hal, Pin fwd_pin, Pin bwd_pin)
    : hal{ hal }, pin_table{ bwd_pin, fwd_pin }
{
}

void
LinearActuator::begin ()
{
  this->hal.configure_pin (this->pin_table[0], PinMode::Output);
  this->hal.configure_pin (this->pin_table[1], PinMode::Output);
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
  auto inactive_idx = !active_idx;

  this->hal.pulse (this->pin_table[active_idx], speed);
  this->hal.write_digital (this->pin_table[inactive_idx], DigitalValue::Low);
}

void
LinearActuator::stop ()
{
  this->hal.write_digital (this->pin_table[0], DigitalValue::Low);
  this->hal.write_digital (this->pin_table[1], DigitalValue::Low);
}
