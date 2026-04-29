#ifndef ADAPT_HX711_SCALE_H
#define ADAPT_HX711_SCALE_H

#include "Scale.h"

#include <HX711.h>

namespace adapt
{

enum class Hx711Gain : unsigned char
{
  ThirtyTwo = 32,
  SixtyFour = 64,
  OneTwentyEight = 128,
};

class Hx711Scale : public Scale
{
public:
  Hx711Scale (int dout_pin, int sck_pin,
              Hx711Gain gain = Hx711Gain::OneTwentyEight);

  bool begin () override;
  void tare () override;
  void update () override;
  float get_force_n () const override;

private:
  HX711 adc;
  int dout_pin;
  int sck_pin;
  Hx711Gain gain;
  float force_n{ 0.f };
};

} // namespace adapt

#endif
