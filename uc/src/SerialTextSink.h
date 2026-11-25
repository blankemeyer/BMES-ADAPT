#ifndef ADAPT_SERIAL_TEXT_SINK
#define ADAPT_SERIAL_TEXT_SINK

namespace adapt
{

class SerialTextSink
{
public:
  void put_char (char c);
  void put_str (const char *s);
};

} // namespace adapt

#endif
