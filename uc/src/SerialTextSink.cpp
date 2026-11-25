#include "SerialTextSink.h"
#include "Hal.h"

using namespace adapt;

void
SerialTextSink::put_char (char c)
{
  static const unsigned char NEW_LINE[2] = { '\r', '\n' };

  if (c == '\n')
    g_hal.transmit_serial (NEW_LINE, sizeof NEW_LINE);
  else
    {
      const auto *data = reinterpret_cast<const unsigned char *> (&c);
      g_hal.transmit_serial (data, 1);
    }
}

void
SerialTextSink::put_str (const char *s)
{
  size_t i = 0;
  char c;

  while ((c = s[i]) != 0)
    {
      this->put_char (c);
      i++;
    }
}
