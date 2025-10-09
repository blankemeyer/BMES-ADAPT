#include <adapt/client/report.h>

#include <adapt/client/result.h>
#include <adapt/client/support.h>
#include <adapt/report.h>

#include <math.h>
#include <stdlib.h>

struct decoder {
  struct adptc_report report;
  unsigned long marsh_float;
  int rem_float_bytes;
};

static char const *const code_to_str[0x100] = {
    [adpt_report_c_force_measurement] = "force measurement.",
    [adpt_report_c_request_received] = "request received.",
    [adpt_report_c_done] = "done.",
    [adpt_report_c_ready] = "ready.",
    [adpt_report_c_setting_up_lin_act] = "setting up linear actuator...",
    [adpt_report_c_setting_up_hx711] = "setting up HX711...",
    [adpt_report_c_setting_up_imu] = "setting up IMU...",
    [adpt_report_c_bad_imu_status] = "IMU returned bad status",
};

[[nodiscard]] char const *adptc_report_code_to_str(unsigned char const code) {
  char const *s = code_to_str[code & 0xff];
  return s ? s : "(unknown report)";
}

[[nodiscard]] float adptc_report_unmarshall_float(unsigned long const marsh) {
  // NOTE: this is quite explicit
  //       because the C Standard
  //       does not require `float` to be IEEE-754 binary32.

  int const sign_bit = (marsh >> 31) & 1;
  int const sign = sign_bit ? -1 : 1;

  int const biased_exp = (marsh >> 23) & 0xff;
  int const exp = biased_exp - 127;

  long const mantissa = marsh & 0x7fffffl;
  float const epsilon = 1.f / (float)(1ul << 23);
  float const frac = mantissa * epsilon;

  float const coef = (biased_exp != 0) + frac;

  return biased_exp == 0xff ? (mantissa == 0 ? sign * INFINITY : NAN)
                            : sign * exp * coef;
}

adptc_report_decoder_create_result adptc_report_decoder_try_create(void) {
  struct decoder *const decdr = malloc(sizeof(struct decoder));
  if (!decdr)
    return adptc_result_os_error(adptc_report_decoder_create, alloc_decoder,
                                 malloc);

  decdr->marsh_float = 0;
  decdr->rem_float_bytes = 0;

  return adptc_result_ok_with(adptc_report_decoder_create, decdr);
}

static void check_decoder(struct decoder *const decdr) {
  adptc_support_assert(decdr);
}

void adptc_report_decoder_destroy(adptc_report_decoder const dhnd) {
  struct decoder *const decdr = dhnd;
  check_decoder(decdr);

  free(decdr);
}

struct adptc_report const *
adptc_report_decoder_feed(adptc_report_decoder const dhnd,
                          unsigned char const byte) {
  struct decoder *const decdr = dhnd;
  check_decoder(decdr);

  if (decdr->rem_float_bytes > 0) {
    decdr->marsh_float <<= 8;
    decdr->marsh_float |= byte;
    decdr->rem_float_bytes--;

    if (decdr->rem_float_bytes > 0)
      return NULL;

    float const f_val = adptc_report_unmarshall_float(decdr->marsh_float);
    switch (decdr->report.code) {
    case adpt_report_c_force_measurement:
      decdr->report.body.force_measurement = f_val;
      break;
    }

    return &decdr->report;
  }

  unsigned char const report_code = byte;
  decdr->report.code = report_code;

  if (report_code != adpt_report_c_force_measurement)
    return &decdr->report;

  decdr->marsh_float = 0;
  decdr->rem_float_bytes = 4;

  return NULL;
}
