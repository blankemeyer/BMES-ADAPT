/// \file
/// \brief
/// ADAPT requests.

#ifndef ADAPT_CLIENT_REQUEST_H
#define ADAPT_CLIENT_REQUEST_H

#include <adapt/client/result.h>

/// \cond
ADPTC_RESULT_WITH_OS_ERROR(adptc_request_send_result,
                           adptc_request_send_result_k_write_error)
/// \endcond

[[nodiscard]] unsigned char adptc_request_build(unsigned char code,
                                                unsigned char body);

/// \brief
/// Attempts to send a request.
adptc_request_send_result adptc_request_try_send(int fd, unsigned char request);

#endif // ADAPT_CLIENT_REQUEST_H
