#include <adapt/client/support.h>

#include <errno.h>
#include <fcntl.h>

#include <assert.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define support_panic_msg_buf_size 0x100
#define support_panic_max_num_msg_lines 8

bool adptc_support_fd_is_surely_bad(int const fd) {
  return fcntl(fd, F_GETFD) == -1 && errno == EBADF;
}

/// \brief
/// The default panic handler.
/// Panics with a formatted message.
///
/// The message is formatted with \c vfprintf.
/// In addition to the message,
/// the file name and line number at the panic site are printed.
/// All output is written to \c stderr.
///
/// \param[in] file_name
/// The file name at the panic site.
/// \param[in] line_num
/// The line number at the panic site.
/// \param[in] func_name
/// The function name at the panic site.
/// \param[in] msg_fmt
/// The message format string.
static void default_panic_handler(char const *const file_name,
                                  long const line_num,
                                  char const *const func_name,
                                  size_t const num_msg_lines,
                                  char const *const *const msg_lines,
                                  [[maybe_unused]] void *const hndlr_env) {
  fprintf(stderr, "\n\npanic in %s() at %s:%ld:\n", func_name, file_name,
          line_num);
  for (size_t i = 0; i < num_msg_lines; i++)
    fprintf(stderr, "  %s\n", msg_lines[i]);

  fprintf(stderr, "\n\n");
}

static adptc_support_panic_handler panic_handler = default_panic_handler;
static void *panic_handler_env = NULL;

static void check_panic_handler(adptc_support_panic_handler const hndlr) {
  assert(hndlr);
}

void adptc_support_register_panic_handler(
    adptc_support_panic_handler const hndlr, void *const hndlr_env) {
  check_panic_handler(hndlr);

  panic_handler = hndlr;
  panic_handler_env = hndlr_env;
}

#ifndef NDEBUG
void adptc_support_debug_internal(char const *const file_name,
                                  long const line_num,
                                  char const *const msg_fmt, ...) {
  va_list ap;
  va_start(ap, msg_fmt);

  fprintf(stderr, "[%s:%ld] ", file_name, line_num);
  vfprintf(stderr, msg_fmt, ap);
  fprintf(stderr, "\n");

  va_end(ap);
}
#endif

[[noreturn]] void adptc_support_panic_internal(char const *const file_name,
                                               long const line_num,
                                               char const *const func_name,
                                               char const *const msg_fmt, ...) {
  static char msg_buf[support_panic_msg_buf_size];
  static char const *msg_lines[support_panic_max_num_msg_lines];

  va_list msg_ap;
  va_start(msg_ap, msg_fmt);

  size_t num_msg_lines = 0;
  if (vsnprintf(msg_buf, support_panic_msg_buf_size, msg_fmt, msg_ap) >= 0) {
    msg_lines[0] = msg_buf;
    size_t msg_line_i = 1;

    char *c_p;
    for (c_p = memchr(msg_buf, '\n', support_panic_msg_buf_size);
         c_p && msg_line_i < support_panic_max_num_msg_lines;
         c_p = strchr(c_p, '\n'), msg_line_i++) {
      *c_p++ = 0;
      msg_lines[msg_line_i] = c_p;
    }

    num_msg_lines = msg_line_i;
  }

  panic_handler(file_name, line_num, func_name, num_msg_lines, msg_lines,
                panic_handler_env);

  va_end(msg_ap);

  abort();
}
