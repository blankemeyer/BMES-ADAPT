/// \file

#ifndef ADAPT_CLIENT_APP_CONSOLE_H
#define ADAPT_CLIENT_APP_CONSOLE_H

#include <adapt/client/result.h>

/// \cond
ADPTC_RESULT(adpsh_console_attend_result,
             adpsh_console_attend_result_k_stdin_error)
/// \endcond

adpsh_console_attend_result adpsh_console_try_attend(int serial_fd);

#endif // ADAPT_CLIENT_APP_CONSOLE_H
