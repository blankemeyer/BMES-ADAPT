#ifndef ADAPT_LSM6DSOX_IMU_H
#define ADAPT_LSM6DSOX_IMU_H

#include "Imu.h"

#include <Adafruit_LSM6DSOX.h>

class Lsm6dsoxImu : public Imu
{
public:
  bool begin () override;
  void update (unsigned long dt_ms) override;
  float get_angle_rad () const override;

private:
  float angle_rad{ 0.f };
  Adafruit_LSM6DSOX imu;
};

#endif
