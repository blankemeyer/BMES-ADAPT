#include "Lsm6dsoxImu.h"

#include <Adafruit_LSM6DSOX.h>

#define GYRO_ZERO_RATE_LEVEL_RAD_PER_S -0.009843656981f

using namespace adapt;

float
Lsm6dsoxImu::get_raw_gyro_rate (const sensors_event_t &gyro)
{
  return gyro.gyro.y;
}

bool
Lsm6dsoxImu::begin ()
{
  if (!this->imu.begin_I2C ())
    return false;

  this->imu.setGyroRange (LSM6DS_GYRO_RANGE_250_DPS);

  return true;
}

void
Lsm6dsoxImu::update (TimeMs dt_ms)
{
  sensors_event_t accel, gyro, temp;

  this->imu.getEvent (&accel, &gyro, &temp);
  float ang_rate_rad_per_ms
      = (get_raw_gyro_rate (gyro) - GYRO_ZERO_RATE_LEVEL_RAD_PER_S) / 1000.f;
  this->angle_rad += ang_rate_rad_per_ms * dt_ms;
}

float
Lsm6dsoxImu::get_angle_rad () const
{
  return this->angle_rad;
}
