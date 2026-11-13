#ifndef ADAPT_LSM6DSOX_IMU_H
#define ADAPT_LSM6DSOX_IMU_H

#include "Imu.h"

#include <Adafruit_LSM6DSOX.h>

namespace adapt
{

class Lsm6dsoxImu
{
public:
  bool begin ();
  void update (TimeMs dt_ms);
  float get_angle_rad () const;
  bool
  is_stale () const
  {
    return false;
  }

private:
  static float get_raw_gyro_rate (const sensors_event_t &gyro);

  void calibrate ();

  float angle_rad{ 0.f };
  float zero_rate_level_rad_per_s{ 0.f };
  Adafruit_LSM6DSOX imu;
};

} // namespace adapt

#endif
