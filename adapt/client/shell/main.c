#include "cli.h"
#include "console.h"
#include "monitor.h"

#include <adapt/client/listener.h>
#include <adapt/client/result.h>
#include <adapt/client/serial.h>
#include <adapt/client/support.h>

#include <fcntl.h>
#include <pthread.h>
#include <termios.h>
#include <unistd.h>

#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>

#define DEFAULT_SERIAL_PATH "/dev/ttyACM0"

int main(int const argc, char *argv[const]) {
  struct adpsh_cli_config cli_config;
  adpsh_cli_parse_args(argc, argv, &cli_config);

  int const serial_fd = open(cli_config.serial_path, O_RDWR);
  if (serial_fd == -1) {
    fprintf(stderr, "fatal error: cannot open serial TTY: %s\n",
            cli_config.serial_path);
    return EXIT_FAILURE;
  }

  FILE *const monitor_file = fopen(cli_config.monitor_path, "w");
  if (!monitor_file) {
    fprintf(stderr, "fatal error: cannot open monitor file: %s\n",
            cli_config.monitor_path);
    return EXIT_FAILURE;
  }

  // TODO: properly handle errors

  adptc_serial_configure_result const sc_res =
      adptc_serial_try_configure(serial_fd);
  if (!adptc_result_is_ok(sc_res))
    adptc_support_todo;

  adptc_report_decoder_create_result const rdc_res =
      adptc_report_decoder_try_create();
  if (!adptc_result_is_ok(rdc_res))
    adptc_support_todo;

  adptc_report_decoder const report_decoder = rdc_res.ok;

  adpsh_monitor_create_result const mc_res =
      adpsh_monitor_try_create(monitor_file, report_decoder);
  if (!adptc_result_is_ok(mc_res))
    adptc_support_todo;

  adpsh_monitor const monitor = mc_res.ok;

  adptc_listener_create_result const lc_res = adptc_listener_try_create();
  if (!adptc_result_is_ok(lc_res))
    adptc_support_todo;

  adptc_listener const listener = lc_res.ok;

  adptc_listener_start_result const ls_res = adptc_listener_try_start(
      listener, serial_fd, adpsh_monitor_callback, monitor);
  if (!adptc_result_is_ok(ls_res))
    adptc_support_todo;

  adpsh_console_attend_result const ca_res =
      adpsh_console_try_attend(serial_fd);
  if (!adptc_result_is_ok(ca_res))
    adptc_support_todo;

  adptc_listener_destroy(listener);
  adpsh_monitor_destroy(monitor);
  fclose(monitor_file);
  close(serial_fd);

  return EXIT_SUCCESS;
}
