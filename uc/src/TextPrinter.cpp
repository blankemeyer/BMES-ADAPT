#include "TextPrinter.h"

using namespace adapt;

TextPrinter::TextPrinter (TextSink &sink) : sink{ sink } {}

void
TextPrinter::print (char c)
{
  this->sink.put_char (c);
}

void
TextPrinter::print (const char *s)
{
  this->sink.put_str (s);
}

void
TextPrinter::println ()
{
  this->sink.put_char ('\n');
}

void
TextPrinter::println (char c)
{
  this->print (c);
  this->println ();
}

void
TextPrinter::println (const char *s)
{
  this->print (s);
  this->println ();
}
