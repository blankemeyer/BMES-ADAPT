/// \file
/// \brief
/// Miscellaneous supporting facilities.

#ifndef ADAPT_CLIENT_SUPPORT_H
#define ADAPT_CLIENT_SUPPORT_H

#include <stdarg.h>
#include <stddef.h>

#ifdef NDEBUG
#define adptc_support_debug(msg) ((void)0)
#define adptc_support_debug_fmt(msg_fmt, ...) ((void)0)
#else
#define adptc_support_debug(msg)                                               \
  adptc_support_debug_internal(__FILE__, __LINE__, (msg))
#define adptc_support_debug_fmt(msg_fmt, ...)                                  \
  adptc_support_debug_internal(__FILE__, __LINE__, (msg_fmt), __VA_ARGS__)
#endif

/// \brief
/// Panics with a message.
///
/// The panic handler is invoked with the panic site information and message.
/// If a panic handler was not registered,
/// a default handler is invoked
/// that prints to \c stderr the formatted message with \c vfprintf.
///
/// The process aborts once the panic handler returns.
///
/// \param[in] msg
/// The message string.
#define adptc_support_panic(msg)                                               \
  adptc_support_panic_internal(__FILE__, __LINE__, __func__, (msg))

/// \brief
/// Panics with a formatted message.
///
/// The panic handler is invoked with the panic site information and message.
/// If a panic handler was not registered,
/// a default handler is invoked
/// that prints to \c stderr the formatted message with \c vfprintf.
///
/// The process aborts once the panic handler returns.
///
/// \param[in] msg_fmt
/// The message format string.
#define adptc_support_panic_fmt(msg_fmt, ...)                                  \
  adptc_support_panic_internal(__FILE__, __LINE__, __func__, (msg_fmt),        \
                               __VA_ARGS__)

/// \brief
/// Panics with a preset message
/// indicating that the desired functionality is not implemented.
///
/// The panic handler is invoked with the panic site information and message.
/// If a panic handler was not registered,
/// a default handler is invoked
/// that prints to \c stderr the formatted message with \c vfprintf.
///
/// The process aborts once the panic handler returns.
#define adptc_support_todo adptc_support_panic("not implemented")

/// \brief
/// Panics with a preset message
/// indicating that code thought impossible to reach
/// has been reached.
///
/// The panic handler is invoked with the panic site information and message.
/// If a panic handler was not registered,
/// a default handler is invoked
/// that prints to \c stderr the formatted message with \c vfprintf.
///
/// The process aborts once the panic handler returns.
#define adptc_support_unreachable                                              \
  adptc_support_panic("reached unreachable code")

#ifdef NDEBUG
#define adptc_support_assert(expr) ((void)0)
#define adptc_support_assert_msg(expr, msg) ((void)0)
#define adptc_support_assert_msg_fmt(expr, msg_fmt, ...) ((void)0)
#else
#define adptc_support_assert(expr)                                             \
  ((expr) ? (void)0 : adptc_support_panic("assertion failed: " #expr))
#define adptc_support_assert_msg(expr, msg)                                    \
  ((expr) ? (void)0 : adptc_support_panic("assertion failed: " #expr "\n" msg))
#define adptc_support_assert_msg_fmt(expr, msg_fmt, ...)                       \
  ((expr) ? (void)0                                                            \
          : adptc_support_panic_fmt("assertion failed: " #expr "\n" msg_fmt,   \
                                    __VA_ARGS__))
#endif

typedef void (*adptc_support_panic_handler)(
    char const *file_name, long line_num, char const *func_name,
    size_t num_msg_lines, char const *const *msg_lines, void *handler_env);

/// \brief
/// Determines whether it can be confidently asserted
/// that a file descriptor is not a valid, open descriptor.
///
/// \param[in] fd
/// The file descriptor to check.
/// \return
/// Whether \a fd is surely not valid and open.
bool adptc_support_fd_is_surely_bad(int fd);

/// \brief
/// Registers a panic handler.
///
/// \warning
/// This function is not thread-safe.
///
/// \param[in] handler
/// A pointer to the handler function.
/// \param[in] handler_env
/// An arbitrary pointer passed to \a handler.
void adptc_support_register_panic_handler(adptc_support_panic_handler handler,
                                          void *handler_env);

#ifndef NDEBUG
/// \brief
/// Emits a formatted message for debugging.
///
/// \note
/// This function is not defined when \c NDEBUG is defined.
///
/// The message is formatted with \c vfprintf.
/// In addition to the message,
/// a file name and line number are printed.
/// All output is written to \c stderr.
///
/// \param[in] file_name
/// The file name.
/// \param[in] line_num
/// The line number.
/// \param[in] msg_fmt
/// The message format.
void adptc_support_debug_internal(char const *file_name, long line_num,
                                  char const *msg_fmt, ...);
#endif

/// \brief
/// Panics with a formatted message.
///
/// The panic handler is invoked with the panic site information and message.
/// If a panic handler was not registered,
/// a default handler is invoked
/// that prints to \c stderr the formatted message with \c vfprintf.
///
/// The process aborts once the panic handler returns.
///
/// \param[in] file_name
/// The file name at the panic site.
/// \param[in] line_num
/// The line number at the panic site.
/// \param[in] func_name
/// The function name at the panic site.
/// \param[in] msg_fmt
/// The message format.
///
/// \note
/// This function does not return.
[[noreturn]] void adptc_support_panic_internal(char const *file_name,
                                               long line_num,
                                               char const *func_name,
                                               char const *msg_fmt, ...);

#endif // ADAPT_CLIENT_SUPPORT_H
