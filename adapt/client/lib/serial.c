#include <adapt/client/serial.h>

#include <adapt/client/result.h>
#include <adapt/client/support.h>
#include <adapt/serial.h>

#include <termios.h>

#if adpt_serial_baud == 9600l
#define serial_speed B9600
#elif adpt_serial_baud == 115200l
#define serial_speed B115200
#else
#error "unsupported serial baud"
#endif

static adptc_serial_configure_result try_get_attr(int const fd,
                                                  struct termios *const tty) {
  if (tcgetattr(fd, tty) == -1)
    return adptc_result_os_error(adptc_serial_configure, tcgetattr, tcgetattr);

  return adptc_result_ok(adptc_serial_configure);
}

static adptc_serial_configure_result try_set_attr(int const fd,
                                                  struct termios *const tty) {
  if (tcsetattr(fd, TCSANOW, tty) == -1)
    return adptc_result_os_error(adptc_serial_configure, tcsetattr, tcsetattr);

  // NOTE: from `man 3 termios`:
  //         Note that tcsetattr() returns success if any of the requested
  //         changes could be successfully carried out. Therefore, when
  //         making multiple changes it may be necessary to follow this call
  //         with a further call to tcgetattr() to check that all changes
  //         have been performed successfully.
  //
  //       We will not perform any such verification.

  return adptc_result_ok(adptc_serial_configure);
}

static void configure_input_modes(tcflag_t *const iflag) {
  // TODO: what about frame and parity errors?

  // Ignore 'breaks.'
  *iflag |= IGNBRK;
  // Disable input manipulation.
  *iflag |= IGNPAR;
  *iflag &= ~(PARMRK | INPCK | ISTRIP | INLCR | IGNCR | IXON | IXOFF);
}

static void configure_output_modes(tcflag_t *const oflag) {
  // Disable output manipulation.
  *oflag &= ~(OPOST | ONOCR | ONLRET);
}

static void configure_control_modes(tcflag_t *const cflag) {
  // Use 8 bits per character.
  *cflag &= ~CSIZE;
  *cflag |= CS8;
  // Use one stop bit.
  *cflag &= ~CSTOPB;
  // Enable the receiver.
  *cflag |= CREAD;
  // Disable parity generation and checking.
  *cflag &= ~PARENB;
  // Ignore modem control lines.
  *cflag |= CLOCAL;
}

static void configure_local_modes(tcflag_t *const lflag) {
  // Don't generate signals.
  *lflag &= ~ISIG;
  // Use noncanonical mode.
  *lflag &= ~ICANON;
  // Don't echo input.
  *lflag &= ~ECHO;
  // Disable input processing.
  *lflag &= ~IEXTEN;
}

static void configure_special_chars(cc_t cc[const]) {
  // Impose no lower bound on the read amount...
  cc[VMIN] = 0;
  // ...but reads timeout after 100 ms.
  cc[VTIME] = 1;
}

static adptc_serial_configure_result try_set_speed(struct termios *const tty) {
  if (cfsetispeed(tty, serial_speed) == -1)
    return adptc_result_os_error(adptc_serial_configure, cfsetispeed,
                                 cfsetispeed);
  if (cfsetospeed(tty, serial_speed) == -1)
    return adptc_result_os_error(adptc_serial_configure, cfsetospeed,
                                 cfsetospeed);

  return adptc_result_ok(adptc_serial_configure);
}

adptc_serial_configure_result adptc_serial_try_configure(int const fd) {
  adptc_support_assert_msg_fmt(!adptc_support_fd_is_surely_bad(fd),
                               "file descriptor %d is not valid and open", fd);

  adptc_serial_configure_result res;

  struct termios tty;
  res = try_get_attr(fd, &tty);
  if (!adptc_result_is_ok(res))
    return res;

  configure_input_modes(&tty.c_iflag);
  configure_output_modes(&tty.c_oflag);
  configure_control_modes(&tty.c_cflag);
  configure_local_modes(&tty.c_lflag);
  configure_special_chars(tty.c_cc);

  res = try_set_speed(&tty);
  if (!adptc_result_is_ok(res))
    return res;

  res = try_set_attr(fd, &tty);

  return res;
}
