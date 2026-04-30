#ifndef ADAPT_HAL_H
#define ADAPT_HAL_H

#define ADAPT_TIME_MS_CONV "lu"
#define ADAPT_TIME_US_CONV "lu"

#include <stddef.h>
#include <stdint.h>

namespace adapt
{

using SerialBaud = unsigned long;

using TimeMs = unsigned long;
using TimeUs = unsigned long;

using AdcOutput = unsigned int;
using PwmDuty = uint8_t;

enum class PinMode : uint8_t
{
  Input,
  Output,
};

enum class DigitalValue : uint8_t
{
  Low = 0,
  High = 1,
};

// class Hal
// {
// public:
//   virtual ~Hal() = default;

//   virtual void configure_pin (Pin pin, PinMode mode) = 0;

//   virtual void write_digital (Pin pin, DigitalValue value) = 0;
//   virtual void pulse (Pin pin, PwmDuty duty) = 0;

//   virtual void configure_serial (SerialBaud baud) = 0;
//   virtual void transmit_serial (const unsigned char *data, size_t data_size)
//       = 0;

//   virtual TimeMs get_time_ms () = 0;
//   virtual TimeUs get_time_us () = 0;
// };

} // namespace adapt

#endif
