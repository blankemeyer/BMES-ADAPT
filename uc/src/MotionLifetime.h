/**
 * @file MotionLifetime.h
 */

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

template <typename Hal> class MotionLifetime
{
public:
  MotionLifetime () : kind{ MotionLifetimeKind::Indefinite } {}

  MotionLifetime (Hal &hal, TimeMs duration_ms)
      : hal{ &hal }, kind{ MotionLifetimeKind::Definite },
        duration_ms{ duration_ms }
  {
  }

  void
  start ()
  {
    if (this->kind == MotionLifetimeKind::Definite)
      this->start_ms = this->hal->get_time_ms ();
  }

  bool
  is_expired ()
  {
    return this->kind == MotionLifetimeKind::Definite
           && this->hal->get_time_ms () - this->start_ms >= this->duration_ms;
  }

private:
  Hal *hal;
  MotionLifetimeKind kind;
  TimeMs duration_ms;
  TimeMs start_ms;
};

} // namespace adapt

#endif
