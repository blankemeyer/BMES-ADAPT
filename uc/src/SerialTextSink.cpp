#include "SerialTextSink.h"

using namespace adapt;

static const unsigned char g_new_line[2] = { '\r', '\n' };

SerialTextSink::SerialTextSink (Hal &hal) : hal{ hal } {}

void
SerialTextSink::put_char (char c)
{
  if (c == '\n')
    this->hal.transmit_serial (g_new_line, sizeof g_new_line);
  else
    {
      const auto *data = reinterpret_cast<const unsigned char *> (&c);
      this->hal.transmit_serial (data, 1);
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
