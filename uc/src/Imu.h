#ifndef ADAPT_IMU_H
#define ADAPT_IMU_H

class Imu
{
public:
  virtual ~Imu() = default;

  virtual bool begin () = 0;
  virtual void update (unsigned long dt_ms) = 0;
  virtual float get_angle_rad () const = 0;
};

#endif
