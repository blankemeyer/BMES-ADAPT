#include "console.h"

#include <adapt/client/request.h>
#include <adapt/client/result.h>

#include <adapt/request.h>

#include <unistd.h>

#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CONSOLE_INPUT_BUF_SIZE 32

struct request_def {
  char const *name;
  unsigned char code;
};

static struct request_def const request_defs[] = {
    {.name = "ela8", .code = adpt_request_c_extend_lin_act_8},
    {.name = "ela512", .code = adpt_request_c_extend_lin_act_512},
    {.name = "sla", .code = adpt_request_c_stop_lin_act},
    {.name = "sm", .code = adpt_request_c_set_measuring},
    {.name = "rla8", .code = adpt_request_c_retract_lin_act_8},
    {.name = "rla512", .code = adpt_request_c_retract_lin_act_512},
    {0}};

static struct request_def const *find_request_def(char const *const name) {
  for (struct request_def const *def = request_defs; def->name; def++) {
    if (strncmp(name, def->name, strlen(def->name)) == 0)
      return def;
  }

  return NULL;
}

static void process_line(int const serial_fd, char const *const line) {
  struct request_def const *const def = find_request_def(line);
  if (!def) {
    printf("error: unknown request\n");
    return;
  }

  unsigned long const req_body = strtoul(line + strlen(def->name), NULL, 0);
  unsigned char const req = adptc_request_build(def->code, req_body);
  // TODO: check error
  adptc_request_try_send(serial_fd, req);
}

adpsh_console_attend_result adpsh_console_try_attend(int const serial_fd) {
  char input_buf[CONSOLE_INPUT_BUF_SIZE];
  while (printf("> "), fgets(input_buf, sizeof(input_buf), stdin))
    process_line(serial_fd, input_buf);

  if (ferror(stdin))
    return adptc_result_error(adpsh_console_attend, stdin);

  return adptc_result_ok(adpsh_console_attend);
}
