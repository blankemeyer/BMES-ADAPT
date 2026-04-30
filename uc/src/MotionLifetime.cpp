#include "MotionLifetime.h"

using namespace adapt;

MotionLifetime::MotionLifetime () : kind{ MotionLifetimeKind::Indefinite } {}

MotionLifetime::MotionLifetime (Hal &hal, TimeMs duration_ms)
    : hal{ &hal }, kind{ MotionLifetimeKind::Definite },
      duration_ms{ duration_ms }
{
}

void
MotionLifetime::start ()
{
  if (this->kind == MotionLifetimeKind::Definite)
    this->start_ms = this->hal->get_time_ms ();
}

bool
MotionLifetime::is_expired ()
{
  return this->kind == MotionLifetimeKind::Definite
         && this->hal->get_time_ms () - this->start_ms > this->duration_ms;
}
