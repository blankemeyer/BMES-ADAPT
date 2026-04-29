#ifndef ADAPT_TEXT_PRINTER_H
#define ADAPT_TEXT_PRINTER_H

#include "TextSink.h"

namespace adapt
{

class TextPrinter
{
public:
  TextPrinter (TextSink &sink);

  void print (char c);
  void print (const char *s);

  void println ();
  void println (char c);
  void println (const char *s);

private:
  TextSink &sink;
};

} // namespace adapt

#endif
