#ifndef ADAPT_MOTION_LIFETIME_H
#define ADAPT_MOTION_LIFETIME_H

#include "types.h"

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
  using Kind = MotionLifetimeKind;

public:
  explicit MotionLifetime ();
  explicit MotionLifetime (TimeMs duration_ms);

  void start ();
  bool is_expired ();

private:
  Kind kind;
  TimeMs duration_ms;
  TimeMs start_ms;
};

} // namespace adapt

#endif
