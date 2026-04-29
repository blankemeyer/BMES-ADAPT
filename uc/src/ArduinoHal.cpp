#include "ArduinoHal.h"

#include <Arduino.h>

using namespace adapt;

uint8_t
ArduinoHal::encode_pin (Pin pin)
{
  return static_cast<uint8_t> (pin);
}

uint8_t
ArduinoHal::encode_pin_mode (PinMode mode)
{
  switch (mode)
    {
    case PinMode::Input:
      return INPUT;
    case PinMode::Output:
      return OUTPUT;
    default:
      __builtin_unreachable ();
    }
}

uint8_t
ArduinoHal::encode_digital_value (DigitalValue value)
{
  return static_cast<uint8_t> (value);
}

uint8_t
ArduinoHal::encode_pwm_duty (PwmDuty duty)
{
  return static_cast<uint8_t> (duty);
}

long
ArduinoHal::encode_serial_baud (SerialBaud baud)
{
  return static_cast<long> (baud);
}

void
ArduinoHal::configure_pin (Pin pin, PinMode mode)
{
  auto enc_pin = encode_pin (pin);
  auto enc_mode = encode_pin_mode (mode);
  ::pinMode (enc_pin, enc_mode);
}

void
ArduinoHal::write_digital (Pin pin, DigitalValue value)
{
  auto enc_pin = encode_pin (pin);
  auto enc_value = encode_digital_value (value);
  ::digitalWrite (enc_pin, enc_value);
}

void
ArduinoHal::pulse (Pin pin, PwmDuty duty)
{
  auto enc_pin = encode_pin (pin);
  auto enc_duty = encode_pwm_duty (duty);
  ::analogWrite (enc_pin, enc_duty);
}

void
ArduinoHal::configure_serial (SerialBaud baud)
{
  auto enc_baud = encode_serial_baud (baud);
  ::Serial.begin (enc_baud);
}

void
ArduinoHal::transmit_serial (const unsigned char *data, size_t data_size)
{
  ::Serial.write (data, data_size);
}

TimeMs
ArduinoHal::get_time_ms ()
{
  return ::millis ();
}

TimeUs
ArduinoHal::get_time_us ()
{
  return ::micros ();
}
