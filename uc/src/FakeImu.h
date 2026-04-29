#ifndef ADAPT_FAKE_IMU_H
#define ADAPT_FAKE_IMU_H

#include "Imu.h"

class FakeImu : public Imu
{
public:
  bool
  begin () override
  {
    return true;
  }

  void
  update (unsigned long dt_ms) override
  {
  }

  float
  get_angle_rad () const override
  {
    return 0.f;
  }
};

#endif
