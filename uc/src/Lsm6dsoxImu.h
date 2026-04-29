#ifndef ADAPT_LSM6DSOX_IMU_H
#define ADAPT_LSM6DSOX_IMU_H

#include "Imu.h"

#include <Adafruit_LSM6DSOX.h>

namespace adapt
{

class Lsm6dsoxImu : public Imu
{
public:
  bool begin () override;
  void update (TimeMs dt_ms) override;
  float get_angle_rad () const override;

private:
  static float get_raw_gyro_rate (const sensors_event_t &gyro);

  float angle_rad{ 0.f };
  Adafruit_LSM6DSOX imu;
};

} // namespace adapt

#endif
