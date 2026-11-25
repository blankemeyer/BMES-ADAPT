#include "MotionLifetime.h"
#include "Hal.h"

using namespace adapt;

MotionLifetime::MotionLifetime () : kind{ Kind::Indefinite } {}

MotionLifetime::MotionLifetime (TimeMs duration_ms)
    : kind{ Kind::Definite }, duration_ms{ duration_ms }
{
}

void
MotionLifetime::start ()
{
  if (this->kind == Kind::Definite)
    this->start_ms = g_hal.get_time_ms ();
}

bool
MotionLifetime::is_expired ()
{
  return this->kind == Kind::Definite
         && g_hal.get_time_ms () - this->start_ms >= this->duration_ms;
}
