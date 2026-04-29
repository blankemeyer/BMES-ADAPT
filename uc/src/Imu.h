#ifndef ADAPT_IMU_H
#define ADAPT_IMU_H

#include <Adafruit_LSM6DSOX.h>

class Imu {
public:
  bool begin();
  void update(unsigned long dt_ms);
  float get_angle_rad() { return this->angle_rad; }

private:
  static float get_raw_gyro_rate(sensors_event_t &gyro) { return gyro.gyro.x; }

  float angle_rad{0.f};
  Adafruit_LSM6DSOX imu;
};

#endif
