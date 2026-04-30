#ifndef ADAPT_ARDUINO_HAL_H
#define ADAPT_ARDUINO_HAL_H

#include "Hal.h"

#include <stddef.h>
#include <stdint.h>

namespace adapt
{

class ArduinoHal
{
public:
  using Pin = uint8_t;

  void configure_pin (Pin pin, PinMode mode);

  void write_digital (Pin pin, DigitalValue value);
  void pulse (Pin pin, PwmDuty duty);

  void configure_serial (SerialBaud baud);
  void transmit_serial (const unsigned char *data, size_t data_size);

  TimeMs get_time_ms ();
  TimeUs get_time_us ();

private:
  static uint8_t encode_pin (Pin pin);
  static uint8_t encode_pin_mode (PinMode mode);
  static uint8_t encode_digital_value (DigitalValue value);
  static uint8_t encode_pwm_duty (PwmDuty duty);
  static long encode_serial_baud (SerialBaud baud);
};

} // namespace adapt

#endif
