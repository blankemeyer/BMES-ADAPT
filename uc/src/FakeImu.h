#ifndef ADAPT_FAKE_IMU_H
#define ADAPT_FAKE_IMU_H

#include "Imu.h"

namespace adapt
{

class FakeImu
{
public:
  bool
  begin ()
  {
    return true;
  }

  void
  update (TimeMs dt_ms)
  {
  }

  float
  get_angle_rad () const
  {
    return 0.f;
  }

  bool
  is_stale () const
  {
    return false;
  }
};

} // namespace adapt

#endif
