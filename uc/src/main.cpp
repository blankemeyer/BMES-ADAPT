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
#include "TextPrinter.h"
#include "config.h"

#include <HX711.h>

#include <string.h>

using namespace adapt;

static ArduinoHal g_hal;
static SerialTextSink g_serial_text_sink{ g_hal };
static TextPrinter g_serial_printer{ g_serial_text_sink };
static Hx711Scale g_scale{ SCALE_DOUT_PIN, SCALE_SCK_PIN };
static Lsm6dsoxImu g_imu;
static LinearActuator g_lin_act{ g_hal };

static TimeMs g_last_time_ms = 0;
static float g_target_force_lb = 0.f;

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
setup (void)
{
  setup_serial ();
  setup_imu ();
  setup_linear_actuator ();
  setup_scale ();

  g_serial_printer.println ('a');
  Serial.flush ();

  g_last_time_ms = g_hal.get_time_ms ();
}

static void
serve_measure_command (const char *args)
{
  float force = g_scale.get_force_n ();
  float angle_deg = DEG_PER_RAD * g_imu.get_angle_rad ();

  TextPrinter printer {g_serial_text_sink};

  Serial.print (g_hal.get_time_us ());
  g_serial_printer.print (',');
  Serial.print (angle_deg);
  g_serial_printer.print (',');
  Serial.print (force);
  g_serial_printer.println ();
}

static void
serve_set_force_command (const char *args)
{
  float force_lb;
  if (sscanf (args, "%f", &force_lb) != 1)
    return;

  g_target_force_lb = force_lb;
}

static void
serve_motion_command (const char *args, int dir)
{
  TimeMs duration_ms;
  if (sscanf (args, "%" ADAPT_TIME_MS_CONV, &duration_ms) != 1)
    return;

  duration_ms = constrain (duration_ms, LIN_ACT_MIN_MOVE_DURATION_MS,
                           LIN_ACT_MAX_MOVE_DURATION_MS);
  g_lin_act.move (duration_ms, dir);
}

static void
serve_extend_command (const char *args)
{
  serve_motion_command (args, 1);
}

static void
serve_retract_command (const char *args)
{
  serve_motion_command (args, 0);
}

static void
serve_continuous_extend_command (const char *args)
{
  g_lin_act.continuous (1);
}

static void
serve_continuous_retract_command (const char *args)
{
  g_lin_act.continuous (0);
}

static void
serve_stop_command (const char *args)
{
  g_lin_act.stop ();
}

static void
serve_command (char name, const char *args)
{
  switch (name)
    {
    case 'g':
      serve_measure_command (args);
      break;
    case 'e':
      serve_extend_command (args);
      break;
    case 'r':
      serve_retract_command (args);
      break;
    case 's':
      serve_stop_command (args);
      break;
    case 'p':
      g_lin_act.start_pid ();
      break;
    case 'f':
      serve_set_force_command (args);
      break;
    case 'd':
      serve_continuous_extend_command (args);
      break;
    case 'a':
      serve_continuous_retract_command (args);
      break;
    }
}

static void
serve_incoming_command ()
{
  static char cmd_buf[COMMAND_BUF_LEN];

  size_t bytes_read
      = Serial.readBytesUntil ('\n', cmd_buf, COMMAND_BUF_LEN - 1);
  cmd_buf[bytes_read] = 0;

  serve_command (cmd_buf[0], cmd_buf + 1);
}

static float
pid (float measured_force, TimeMs dt_ms)
{
  static float previous_error = 0.f;
  static float integral = 0.f;
  static float kp = 1.f;
  static float ki = 0.f;
  static float kd = 0.f;

  float dt = (dt_ms == 0) ? 1.f : static_cast<float> (dt_ms);

  float error = g_target_force_lb - measured_force;
  float proportional = error;
  integral += error * dt;
  float derivative = (error - previous_error) / dt;

  previous_error = error;

  return kp * proportional + ki * integral + kd * derivative;
}

void
loop (void)
{
  TimeMs time_ms = g_hal.get_time_ms ();
  TimeMs dt_ms = time_ms - g_last_time_ms;
  g_last_time_ms = time_ms;

  g_imu.update (dt_ms);
  g_lin_act.update ();

  float force = g_scale.get_force_n ();
  float pid_out = pid (force, dt_ms);
  g_lin_act.set_pid_velocity (pid_out);

  if (Serial.available () > 0)
    serve_incoming_command ();
}
