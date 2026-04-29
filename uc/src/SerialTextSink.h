#ifndef ADAPT_SERIAL_TEXT_SINK
#define ADAPT_SERIAL_TEXT_SINK

#include "TextSink.h"

#include "Hal.h"

namespace adapt
{

class SerialTextSink : public TextSink
{
public:
  SerialTextSink (Hal &hal);

  void put_char (char c) override;
  void put_str (const char *s) override;

private:
  Hal &hal;
};

} // namespace adapt

#endif
