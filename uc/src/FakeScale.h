#ifndef ADAPT_FAKE_SCALE_H
#define ADAPT_FAKE_SCALE_H

#include "Scale.h"

namespace adapt
{

class FakeScale : public Scale
{
public:
  bool
  begin () override
  {
    return true;
  }

  void
  tare () override
  {
  }

  void
  update () override
  {
  }

  float
  get_force_n () const override
  {
    return 0.f;
  }
};

} // namespace adapt

#endif
