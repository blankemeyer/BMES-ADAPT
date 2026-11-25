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

class LinearActuator
{
public:
  explicit LinearActuator (Hal::Pin fwd_pin, Hal::Pin bwd_pin);

  LinearActuator () = delete;

  void begin ();
  void move (Vector vector);
  void move (Direction direction, Speed speed);
  void stop ();

private:
  Hal::Pin pin_table[2];
};

} // namespace la

using la::LinearActuator;

} // namespace adapt

#endif
