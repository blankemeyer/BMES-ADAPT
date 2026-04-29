#include "FakeImu.h"
#include "Imu.h"
#include "LinearActuator.h"
#include "Lsm6dsoxImu.h"
#include "config.h"

#include <HX711.h>

#include <Arduino.h>
#include <string.h>

static HX711 g_scale;
static Lsm6dsoxImu g_imu;
static LinearActuator g_lin_act;

static unsigned long g_last_time_ms = 0;
static float g_target_force_lb = 0.f;

static void
setup_serial ()
{
  Serial.begin (SERIAL_BAUD);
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
  g_scale.begin (SCALE_DOUT_PIN, SCALE_SCK_PIN);
  g_scale.set_scale ();
  // Zero the scale.
  g_scale.tare ();
  // Get a baseline reading.
  g_scale.read_average ();
  g_scale.set_scale (SCALE_CALIBRATION_FACTOR);
}

static void
setup_imu ()
{
  if (!g_imu.begin ())
    {
      Serial.println ("IMU fail");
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

  Serial.println ("a");
  Serial.flush ();

  g_last_time_ms = millis ();
}

static void
serve_measure_command (const char *args)
{
  float force = g_scale.get_units ();
  float angle_deg = DEG_PER_RAD * g_imu.get_angle_rad ();

  Serial.print (micros ());
  Serial.print (",");
  Serial.print (angle_deg);
  Serial.print (",");
  Serial.print (force);
  Serial.println ();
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
  unsigned int duration_ms;
  if (sscanf (args, "%u", &duration_ms) != 1)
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
pid (float measured_force, unsigned long dt_ms)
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
  unsigned long time_ms = millis ();
  unsigned long dt_ms = time_ms - g_last_time_ms;
  g_last_time_ms = time_ms;

  g_imu.update (dt_ms);
  g_lin_act.update ();

  float force = g_scale.get_units ();
  float pid_out = pid (force, dt_ms);
  g_lin_act.set_pid_velocity (pid_out);

  if (Serial.available () > 0)
    serve_incoming_command ();
}
