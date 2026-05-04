#include "Hx711Scale.h"

#include "config.h"

using namespace adapt;

Hx711Scale::Hx711Scale (int dout_pin, int sck_pin, Hx711Gain gain)
    : dout_pin{ dout_pin }, sck_pin{ sck_pin }, gain{ gain }
{
}

bool
Hx711Scale::begin ()
{
  auto gain = static_cast<unsigned char> (this->gain);
  this->adc.begin (this->dout_pin, this->sck_pin, gain);

  return true;
}

void
Hx711Scale::tare ()
{
  this->adc.set_scale ();
  // Zero the scale.
  this->adc.tare ();
  // Get a baseline reading.
  this->adc.read_average ();
  this->adc.set_scale (SCALE_CALIBRATION_FACTOR);
}

void
Hx711Scale::update ()
{
  this->force_n = this->adc.get_units ();
}

float
Hx711Scale::get_force_n () const
{
  return this->force_n;
}
