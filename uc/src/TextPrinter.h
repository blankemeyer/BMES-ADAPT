/**
 * @file TextPrinter.h
 */

#ifndef ADAPT_TEXT_PRINTER_H
#define ADAPT_TEXT_PRINTER_H

#include "TextSink.h"

namespace adapt
{

/**
 * @brief High-level text printing facilities over a @e TextSink.
 */
template <typename Sink> class TextPrinter
{
public:
  /**
   * @brief Constructs a @c TextPrinter over the given text sink.
   */
  explicit TextPrinter (Sink &sink) : sink{ sink } {}

  /**
   * @brief Prints a single character.
   */
  void
  print (char c)
  {
    this->sink.put_char (c);
  }

  /**
   * @brief Prints a NUL-terminated string.
   */
  void
  print (const char *s)
  {
    this->sink.put_str (s);
  }

  /**
   * @brief Prints a new-line character.
   */
  void
  println ()
  {
    this->sink.put_char ('\n');
  }

  /**
   * @brief Prints a single character followed by a new-line.
   */
  void
  println (char c)
  {
    this->print (c);
    this->println ();
  }

  /**
   * @brief Prints a NUL-terminated string followed by a new-line.
   */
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
