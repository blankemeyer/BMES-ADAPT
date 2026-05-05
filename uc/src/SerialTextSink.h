/**
 * @file SerialTextSink.h
 */

#ifndef ADAPT_SERIAL_TEXT_SINK_H
#define ADAPT_SERIAL_TEXT_SINK_H

#include "TextSink.h"

#include "Hal.h"

namespace adapt
{

/**
 * @brief An implementation of the @e TextSink interface over the serial output
 *        facility of the hardware abstraction layer (HAL).
 */
template <typename Hal> class SerialTextSink
{
public:
  /**
   * @brief Constructs a @c SerialTextSink over the given HAL.
   */
  explicit SerialTextSink (Hal &hal) : hal{ hal } {}

  void
  put_char (char c)
  {
    static const unsigned char NEW_LINE[2] = { '\r', '\n' };

    if (c == '\n')
      // Convert LF to CR-LF.
      this->hal.transmit_serial (NEW_LINE, sizeof NEW_LINE);
    else
      {
        const auto *data = reinterpret_cast<const unsigned char *> (&c);
        this->hal.transmit_serial (data, 1);
      }
  }

  void
  put_str (const char *s)
  {
    size_t i = 0;
    char c;

    while ((c = s[i]) != 0)
      {
        this->put_char (c);
        i++;
      }
  }

private:
  Hal &hal;
};

} // namespace adapt

#endif
