/**
 * @file TextPrinter.h
 */

#ifndef ADAPT_TEXT_PRINTER_H
#define ADAPT_TEXT_PRINTER_H

#include "TextSink.h"

namespace adapt
{

template <typename Sink> class TextPrinter
{
public:
  explicit TextPrinter (Sink &sink) : sink{ sink } {}

  void
  print (char c)
  {
    this->sink.put_char (c);
  }

  void
  print (const char *s)
  {
    this->sink.put_str (s);
  }

  void
  println ()
  {
    this->sink.put_char ('\n');
  }

  void
  println (char c)
  {
    this->print (c);
    this->println ();
  }

  void
  println (const char *s)
  {
    this->print (s);
    this->println ();
  }

private:
  Sink &sink;
};

} // namespace adapt

#endif
