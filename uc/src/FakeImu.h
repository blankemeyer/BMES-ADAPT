/**
 * @file FakeImu.h
 */

#ifndef ADAPT_FAKE_IMU_H
#define ADAPT_FAKE_IMU_H

#include "Imu.h"

namespace adapt
{

/**
 * @brief A fake, dummy implementation of the @e Imu interface.
 */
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
};

} // namespace adapt

#endif
