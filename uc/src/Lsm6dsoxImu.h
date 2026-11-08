/**
 * @file Lsm6dsoxImu.h
 */

#ifndef ADAPT_LSM6DSOX_IMU_H
#define ADAPT_LSM6DSOX_IMU_H

#include "Imu.h"

#include <Adafruit_LSM6DSOX.h>

namespace adapt
{

/**
 * @brief An implementation of the @e Imu interface for the 6-axis LSM6DSOX
 *        inertial measurement unit (IMU) from STMicroelectronics.
 */
class Lsm6dsoxImu
{
public:
  bool begin ();
  void update (TimeMs dt_ms);
  float get_angle_rad () const;

private:
  /**
   * @brief Gets the angular rate (in radians per second) from the latest gyro
   *        measurement.
   */
  static float get_raw_gyro_rate (const sensors_event_t &gyro);

  /**
   * @brief Experimentally determines the zero-rate level by repeated
   *        measurements of the angular velocity while stationary.
   */
  void calibrate ();

  /**
   * @brief The current angle of deflection in radians.
   */
  float angle_rad{ 0.f };

  /**
   * @brief The estimated zero-rate level in radians per second.
   */
  float zero_rate_level_rad_per_s{ 0.f };

  Adafruit_LSM6DSOX imu;
};

} // namespace adapt

#endif
