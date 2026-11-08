#include "ArduinoHal.h"
#include "FakeImu.h"
#include "FakeScale.h"
#include "Hal.h"
#include "Hx711Scale.h"
#include "Imu.h"
#include "LinearActuator.h"
#include "Lsm6dsoxImu.h"
#include "Scale.h"
#include "SerialTextSink.h"
#include "State.h"
#include "TextPrinter.h"
#include "config.h"

#include <stdio.h>
#include <string.h>

using namespace adapt;

using Hal = ArduinoHal;
using Scale = Hx711Scale;
using Imu = Lsm6dsoxImu;

static Hal g_hal;
static SerialTextSink<Hal> g_serial_text_sink{ g_hal };
static TextPrinter<SerialTextSink<Hal>> g_serial_printer{ g_serial_text_sink };
static Scale g_scale{ SCALE_DOUT_PIN, SCALE_SCK_PIN };
static Imu g_imu;
static LinearActuator<Hal> g_lin_act{ g_hal, /*fwd_pin=*/LIN_ACT_RPWM_PIN,
                                      /*bwd_pin=*/LIN_ACT_LPWM_PIN };
static Context<Hal, Scale, Imu> g_context{ g_lin_act, g_scale, g_imu };
static State<Hal, Scale, Imu> g_state;

static TimeMs g_last_time_ms = 0;

static void
setup_serial ()
{
  g_hal.configure_serial (SERIAL_BAUD);
  Serial.setTimeout (SERIAL_TIMEOUT_MS);
}

static void
setup_linear_actuator ()
{
  g_lin_act.begin ();
}

static void
setup_scale ()
{
  g_scale.begin ();
  // TODO: don't do this here
  g_scale.tare ();
}

static void
setup_imu ()
{
  if (!g_imu.begin ())
    {
      g_serial_printer.println ("IMU fail");
      while (1)
        ;
    }
}

void
setup ()
{
  setup_serial ();
  setup_imu ();
  setup_linear_actuator ();
  setup_scale ();

  // When the main microcontroller has successfully completed setup and is ready
  // to receive commands, it sends 'a\n' over serial.
  g_serial_printer.println ('a');
  Serial.flush ();

  // 'g_last_time_ms' is used to calculate dt for PID. We initialize it to the
  // current time here.
  g_last_time_ms = g_hal.get_time_ms ();
}

static void
serve_measure_command (const char *args)
{
  float force = g_scale.get_force_n ();
  float angle_rad = g_imu.get_angle_rad ();

  // The format is '<time>,<angle>,<force>',

  Serial.print (g_hal.get_time_us ());
  g_serial_printer.print (',');
  Serial.print (angle_rad, 5);
  g_serial_printer.print (',');
  Serial.print (force, 5);
  g_serial_printer.println ();
}

static void
serve_move_command (const char *args, la::Direction direction)
{
  la::Vector vector;
  vector.direction = direction;
  vector.speed = 255; // Max speed

  // The move command accepts an optional duration specifier.

  TimeMs duration_ms;
  if (sscanf (args, "%" ADAPT_TIME_MS_CONV, &duration_ms) == 1)
    {
      // When a duration is specified, the actuator moves for that duration and
      // then automatically stops.

      // Sanitize input.
      duration_ms = constrain (duration_ms, LIN_ACT_MIN_MOVE_DURATION_MS,
                               LIN_ACT_MAX_MOVE_DURATION_MS);

      g_state.move (g_context, vector,
                    MotionLifetime<Hal> (g_hal, duration_ms));
    }
  else
    // Begin a motion of indefinite duration.
    g_state.move (g_context, vector, MotionLifetime<Hal> ());
}

static void
serve_extend_command (const char *args)
{
  serve_move_command (args, la::Direction::Forward);
}

static void
serve_retract_command (const char *args)
{
  serve_move_command (args, la::Direction::Backward);
}

static void
serve_stop_command (const char *args)
{
  g_state.stop (g_context);
}

static void
serve_pid_command (const char *args, ControlVarKind cv_kind)
{
  float setpoint;
  if (sscanf (args, "%f", &setpoint) != 1)
    return;

  g_state.start_pid (g_context, cv_kind, setpoint);
}

static void
serve_force_pid_command (const char *args)
{
  serve_pid_command (args, ControlVarKind::Force);
}

static void
serve_angle_pid_command (const char *args)
{
  serve_pid_command (args, ControlVarKind::Angle);
}

static void
serve_command (char name, const char *args)
{
  // Command types are differentiated by the first character, which must be a
  // lowercase letter.

  static void (*const table[26]) (const char *args) = {
    /* a */ serve_angle_pid_command,
    /* b */ nullptr,
    /* c */ nullptr,
    /* d */ nullptr,
    /* e */ serve_extend_command,
    /* f */ serve_force_pid_command,
    /* g */ serve_measure_command,
    /* h */ nullptr,
    /* i */ nullptr,
    /* j */ nullptr,
    /* k */ nullptr,
    /* l */ nullptr,
    /* m */ nullptr,
    /* n */ nullptr,
    /* o */ nullptr,
    /* p */ nullptr,
    /* q */ nullptr,
    /* r */ serve_retract_command,
    /* s */ serve_stop_command,
    /* t */ nullptr,
    /* u */ nullptr,
    /* v */ nullptr,
    /* w */ nullptr,
    /* x */ nullptr,
    /* y */ nullptr,
    /* z */ nullptr,
  };

  // NOTE: Serial input that does not begin with a lowercase letter is not
  //       recognized as a command and is silently ignored.
  if ('a' <= name && name <= 'z')
    {
      auto &f = table[name - 'a'];
      f (args);
    }
}

static void
serve_incoming_command ()
{
  static char cmd_buf[COMMAND_BUF_LEN];

  size_t bytes_read
      = Serial.readBytesUntil ('\n', cmd_buf, COMMAND_BUF_LEN - 1);
  // Add a NUL terminator; 'args' must be a NUL-terminated string.
  cmd_buf[bytes_read] = 0;

  // NOTE: The first character is the name of the command, and the remaining
  //       characters are the comma-separated arguments (if any).
  serve_command (cmd_buf[0], cmd_buf + 1);
}

void
loop ()
{
  TimeMs time_ms = g_hal.get_time_ms ();
  TimeMs dt_ms = time_ms - g_last_time_ms;
  g_last_time_ms = time_ms;

  g_imu.update (dt_ms);
  g_scale.update ();
  g_state.update (g_context, dt_ms);

  if (Serial.available () > 0)
    serve_incoming_command ();
}
