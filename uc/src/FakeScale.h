/**
 * @file FakeScale.h
 */

#ifndef ADAPT_FAKE_SCALE_H
#define ADAPT_FAKE_SCALE_H

#include "Scale.h"

namespace adapt
{

/**
 * @brief A fake, dummy implementation of the @e Scale interface.
 */
class FakeScale
{
public:
  bool
  begin ()
  {
    return true;
  }

  void
  tare ()
  {
  }

  void
  update ()
  {
  }

  float
  get_force_n () const
  {
    return 0.f;
  }
};

} // namespace adapt

#endif
