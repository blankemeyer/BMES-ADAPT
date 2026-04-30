#ifndef ADAPT_MOTION_LIFETIME_H
#define ADAPT_MOTION_LIFETIME_H

#include "Hal.h"

#include <stdint.h>

namespace adapt
{

enum class MotionLifetimeKind : uint8_t
{
  Definite,
  Indefinite,
};

class MotionLifetime
{
public:
  MotionLifetime ();
  MotionLifetime (Hal &hal, TimeMs duration_ms);

  void start ();
  bool is_expired ();

private:
  Hal *hal;
  MotionLifetimeKind kind;
  TimeMs duration_ms;
  TimeMs start_ms;
};

} // namespace adapt

#endif
