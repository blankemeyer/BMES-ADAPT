/**
 * @file LinearActuator.h
 */

#ifndef ADAPT_LINEAR_ACTUATOR_H
#define ADAPT_LINEAR_ACTUATOR_H

#include "Hal.h"

namespace adapt
{

namespace la
{

using Speed = uint8_t;

enum class Direction : uint8_t
{
  Backward = 0,
  Forward = 1,
};

struct Vector
{
  Direction direction;
  Speed speed;
};

template <typename Hal> class LinearActuator
{
public:
  LinearActuator (Hal &hal, typename Hal::Pin fwd_pin,
                  typename Hal::Pin bwd_pin)
      : hal{ hal }, pin_table{ bwd_pin, fwd_pin }
  {
  }

  void
  begin ()
  {
    this->hal.configure_pin (this->pin_table[0], Hal::PinMode::Output);
    this->hal.configure_pin (this->pin_table[1], Hal::PinMode::Output);
  }

  void
  move (Vector vector)
  {
    this->move (vector.direction, vector.speed);
  }

  void
  move (Direction direction, Speed speed)
  {
    auto active_idx = static_cast<uint8_t> (direction);
    auto inactive_idx = !active_idx;

    this->hal.pulse (this->pin_table[active_idx], speed);
    this->hal.write_digital (this->pin_table[inactive_idx], Hal::DigitalValue::Low);
  }

  void
  stop ()
  {
    this->hal.write_digital (this->pin_table[0], Hal::DigitalValue::Low);
    this->hal.write_digital (this->pin_table[1], Hal::DigitalValue::Low);
  }

private:
  Hal &hal;
  typename Hal::Pin pin_table[2];
};

} // namespace la

using la::LinearActuator;

} // namespace adapt

#endif
