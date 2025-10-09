#include <adapt/client/request.h>

#include <adapt/client/result.h>

#include <unistd.h>

[[nodiscard]] unsigned char adptc_request_build(unsigned char const code,
                                                unsigned char const body) {
  return (code << 5) | (body & 0x1f);
}

adptc_request_send_result adptc_request_try_send(int const fd,
                                                 unsigned char const req) {
  ssize_t const write_res = write(fd, &req, 1);
  if (write_res != 1)
    return adptc_result_os_error(adptc_request_send, write, write);

  return adptc_result_ok(adptc_request_send);
}
