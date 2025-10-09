#include "monitor.h"

#include <adapt/client/listener.h>
#include <adapt/client/report.h>
#include <adapt/client/result.h>
#include <adapt/client/support.h>

#include <stdio.h>
#include <stdlib.h>

struct monitor {
  FILE *file;
  adptc_report_decoder report_decdr;
};

adpsh_monitor_create_result
adpsh_monitor_try_create(FILE *const file,
                         adptc_report_decoder const reprt_decdr) {
  adptc_support_assert(file);
  adptc_support_assert(reprt_decdr);

  struct monitor *const montr = malloc(sizeof(struct monitor));
  if (!montr)
    return adptc_result_os_error(adpsh_monitor_create, alloc_monitor, malloc);

  montr->file = file;
  montr->report_decdr = reprt_decdr;

  return adptc_result_ok_with(adpsh_monitor_create, montr);
}

static void check_monitor(struct monitor *const montr) {
  adptc_support_assert(montr);
  adptc_support_assert(montr->file);
  adptc_support_assert(montr->report_decdr);
}

void adpsh_monitor_destroy(adpsh_monitor const mhnd) {
  struct monitor *const montr = mhnd;
  check_monitor(montr);

  adptc_report_decoder_destroy(montr->report_decdr);
  free(montr);
}

void adpsh_monitor_callback(adptc_listener_incoming const icmg,
                            void *user_ctx) {
  struct monitor *const montr = user_ctx;
  check_monitor(montr);

  unsigned char const *const icmg_data = adptc_listener_incoming_get_ptr(icmg);
  size_t const icmg_data_len = adptc_listener_incoming_get_len(icmg);

  for (size_t i = 0; i < icmg_data_len; i++) {
    struct adptc_report const *const report =
        adptc_report_decoder_feed(montr->report_decdr, icmg_data[i]);
    if (!report)
      continue;

    fprintf(montr->file, "%s\n", adptc_report_code_to_str(report->code));
    // TODO: print body
  }
}
