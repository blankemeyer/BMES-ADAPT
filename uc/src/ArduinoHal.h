/**
 * @file ArduinoHal.h
 */

#ifndef ADAPT_ARDUINO_HAL_H
#define ADAPT_ARDUINO_HAL_H

#include "Hal.h"

#include <Arduino.h>

#include <stddef.h>
#include <stdint.h>

namespace adapt
{

/**
 * @brief An implementation of the @e Hal interface for the Arduino platform.
 */
class ArduinoHal
{
public:
  using Pin = uint8_t;
  using AdcOutput = int;
  using PwmDuty = uint8_t;

  enum class PinMode : uint8_t
  {
    Input = 0,
    Output = 1,
    InputPullup = 2,
  };

  enum class DigitalValue : uint8_t
  {
    Low = 0,
    High = 1,
  };

  void
  configure_pin (Pin pin, PinMode mode)
  {
    ::pinMode (pin, static_cast<uint8_t> (mode));
  }

  void
  write_digital (Pin pin, DigitalValue value)
  {
    ::digitalWrite (pin, static_cast<uint8_t> (value));
  }

  void
  pulse (Pin pin, PwmDuty duty)
  {
    ::analogWrite (pin, duty);
  }

  void
  configure_serial (SerialBaud baud)
  {
    auto enc_baud = encode_serial_baud (baud);
    ::Serial.begin (enc_baud);
  }

  void
  transmit_serial (const unsigned char *data, size_t data_size)
  {
    ::Serial.write (data, data_size);
  }

  TimeMs
  get_time_ms ()
  {
    return ::millis ();
  }

  TimeUs
  get_time_us ()
  {
    return ::micros ();
  }

private:
  static long
  encode_serial_baud (SerialBaud baud)
  {
    return static_cast<long> (baud);
  }
};

} // namespace adapt

#endif
