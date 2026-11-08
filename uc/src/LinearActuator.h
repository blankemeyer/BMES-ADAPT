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

/**
 * @brief The PWM duty cycle.
 */
using Speed = uint8_t;

/**
 * @brief A direction in which the linear actuator can move: forwards or
 *        backwards.
 */
enum class Direction : uint8_t
{
  Backward = 0,
  Forward = 1,
};

/**
 * @brief The direction and speed with which to move the actuator.
 */
struct Vector
{
  /**
   * @brief The direction to move the actuator in: forwards or backwards.
   */
  Direction direction;

  Speed speed;
};

/**
 * @brief Low-level control of the linear actuator.
 */
template <typename Hal> class LinearActuator
{
public:
  /**
   * @param[in] hal The hardware abstraction layer (HAL).
   * @param[in] fwd_pin The PWM pin that controls forward movement.
   * @param[in] bwd_pin The PWM pin that controls backward movement.
   */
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

  /**
   * @brief Starts moving the actuator according to the given direction and
   *        speed.
   *
   * @param[in] vector Specifies the direction and speed.
   */
  void
  move (Vector vector)
  {
    this->move (vector.direction, vector.speed);
  }

  /**
   * @brief Starts moving the actuator according to the given direction and
   *        speed.
   */
  void
  move (Direction direction, Speed speed)
  {
    auto active_idx = static_cast<uint8_t> (direction);
    auto inactive_idx = !active_idx;

    this->hal.pulse (this->pin_table[active_idx], speed);
    this->hal.write_digital (this->pin_table[inactive_idx],
                             Hal::DigitalValue::Low);
  }

  /**
   * @brief Stops the actuator, cancelling any active motion.
   */
  void
  stop ()
  {
    this->hal.write_digital (this->pin_table[0], Hal::DigitalValue::Low);
    this->hal.write_digital (this->pin_table[1], Hal::DigitalValue::Low);
  }

private:
  Hal &hal;

  /**
   * @brief A look-up table that maps a movement direction to the pin
   *        controlling movement in that direction.
   */
  typename Hal::Pin pin_table[2];
};

} // namespace la

using la::LinearActuator;

} // namespace adapt

#endif
