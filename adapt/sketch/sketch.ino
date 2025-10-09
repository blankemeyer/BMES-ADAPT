#include "LinearActuator.hpp"
#include "config.hpp"
#include "proto.h"

#include <HX711.h>
#include <MPU6050_light.h>
#include <Wire.h>

/// \brief
/// The HX711 scale.
static HX711 Hx711;
/// \brief
/// The MPU6050 IMU.
static MPU6050 Imu(Wire);
/// \brief
/// The linear actuator.
static adpts::LinearActuator LinAct;

static bool AreMeasuring = false;

static void reportStatus(byte const Code) {
  Serial.write(Code);
  Serial.flush();
}

static void setupSerial() { Serial.begin(ADPT_PROTO_SERIAL_BAUD); }

static void setupLinearActuator() {
  reportStatus(adpt_proto_sc_setting_up_lin_act);
  LinAct.begin();
  LinAct.home();
  reportStatus(adpt_proto_sc_done);
}

static void setupHx711() {
  reportStatus(adpt_proto_sc_setting_up_hx711);
  Hx711.begin(ADPTS_HX711_DOUT_PIN, ADPTS_HX711_SCK_PIN);
  Hx711.set_scale();
  Hx711.tare();                       // Reset the scale to 0
  Hx711.read_average();               // Get a baseline reading
  Hx711.set_scale(ADPTS_HX711_SCALE); // Adjust to this calibration
                                      // factor for force
  reportStatus(adpt_proto_sc_done);
}

static void setupImu() {
  reportStatus(adpt_proto_sc_setting_up_imu);

  Wire.begin();
  Wire.setWireTimeout(ADPTS_I2C_TIMEOUT_MS, false);

  byte const status = Imu.begin();
  // Serial.print(F("MPU6050 status: "));
  // Serial.println(status);
  if (status != 0) {
    reportStatus(adpt_proto_sc_bad_imu_status);
    while (1) {
    }
  } // stop everything if could not connect to MPU6050

  Imu.calcOffsets(); // gyro and accelerometer
                     // Serial.println("Calculating offsets complete.");
  reportStatus(adpt_proto_sc_done);
}

void setup() {
  setupSerial();
  setupLinearActuator();
  setupHx711();
  // setupImu();
  reportStatus(adpt_proto_sc_ready);
}

static void measure() {
  float const Force = Hx711.get_units();

  reportStatus(adpt_proto_sc_force_measurement);
  for (size_t I = 0; I < sizeof(Force); I++)
    Serial.write(reinterpret_cast<unsigned char const *>(&Force)[I]);

  Serial.flush();

  // Angles const avgAngles = measureAverageAngles();

  // Serial.print(
  //     avgAngles.angleX); // update based on calibration factor and calcuation
  // Serial.print(',');
}

static void serveSetMeasuringRequest(byte const Body) { AreMeasuring = Body; }

static void serveStopLinActRequest(byte const Body) { LinAct.stop(); }

static unsigned long
durationMsForMoveLinActRequest(byte const ReqBody,
                               unsigned long const TimeUnit) {
  return TimeUnit * (1 + static_cast<unsigned long>(ReqBody));
}

static void serveExtendLinAct8Request(byte const Body) {
  LinAct.extend(durationMsForMoveLinActRequest(Body, 8));
}

static void serveExtendLinAct512Request(byte const Body) {
  LinAct.extend(durationMsForMoveLinActRequest(Body, 512));
}

static void serveRetractLinAct8Request(byte const Body) {
  LinAct.retract(durationMsForMoveLinActRequest(Body, 8));
}

static void serveRetractLinAct512Request(byte const Body) {
  LinAct.retract(durationMsForMoveLinActRequest(Body, 512));
}

static void serveNullRequest(byte const Body) {}

static void serveRequest(byte const Req) {
  static void (*HandlerForCode[8])(byte) = {
      /* ExtendLinAct8 */ serveExtendLinAct8Request,
      /* ExtendLinAct512 */ serveExtendLinAct512Request,
      /* StopLinAct */ serveStopLinActRequest,
      /* SetMeasuring */ serveSetMeasuringRequest,
      /* RetractLinAct8*/ serveRetractLinAct8Request,
      /* RetractLinAct512 */ serveRetractLinAct512Request,
      serveNullRequest,
      serveNullRequest,
  };

  byte const Body = Req & 0x1f;
  byte const Code = Req >> 5;

  auto const Handler = HandlerForCode[Code];
  Handler(Body);
}

void loop() {
  // Imu.update();
  LinAct.update();

  if (AreMeasuring)
    measure();

  int const Ch = Serial.read();
  if (Ch >= 0) {
    reportStatus(adpt_proto_sc_request_received);
    serveRequest(Ch);
  }
}
