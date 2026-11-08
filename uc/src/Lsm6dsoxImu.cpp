#include "Lsm6dsoxImu.h"

#include <Adafruit_LSM6DSOX.h>

using namespace adapt;

static constexpr int NUM_CALIBRATION_ITERS{ 10 };
static constexpr int CALIBRATION_ITER_DELAY_MS{ 250 };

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
  this->calibrate ();

  return true;
}

void
Lsm6dsoxImu::calibrate ()
{
  sensors_event_t accel, gyro, temp;
  float sum = 0.f;

  // Take the average of 'n' measurements of angular velocity.
  for (int i = 0; i < NUM_CALIBRATION_ITERS; i++)
    {
      delay (CALIBRATION_ITER_DELAY_MS);
      this->imu.getEvent (&accel, &gyro, &temp);
      sum += get_raw_gyro_rate (gyro);
    }

  this->zero_rate_level_rad_per_s
      = sum / static_cast<float> (NUM_CALIBRATION_ITERS);
}

void
Lsm6dsoxImu::update (TimeMs dt_ms)
{
  sensors_event_t accel, gyro, temp;

  this->imu.getEvent (&accel, &gyro, &temp);
  float ang_rate_rad_per_ms
      = (get_raw_gyro_rate (gyro) - this->zero_rate_level_rad_per_s) / 1000.f;
  this->angle_rad += ang_rate_rad_per_ms * static_cast<float> (dt_ms);
}

float
Lsm6dsoxImu::get_angle_rad () const
{
  return this->angle_rad;
}
