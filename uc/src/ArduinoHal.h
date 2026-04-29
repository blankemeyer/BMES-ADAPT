#ifndef ADAPT_ARDUINO_HAL_H
#define ADAPT_ARDUINO_HAL_H

#include "Hal.h"

namespace adapt
{

class ArduinoHal : public Hal
{
public:
  void configure_pin (Pin pin, PinMode mode) override;

  void write_digital (Pin pin, DigitalValue value) override;
  void write_pwm (Pin pin, PwmDuty duty) override;

  TimeMs get_time_ms () override;
  TimeUs get_time_us () override;

private:
  static uint8_t encode_pin (Pin pin);
  static uint8_t encode_pin_mode (PinMode mode);
  static uint8_t encode_digital_value (DigitalValue value);
  static uint8_t encode_pwm_duty (PwmDuty duty);
};

} // namespace adapt

#endif
