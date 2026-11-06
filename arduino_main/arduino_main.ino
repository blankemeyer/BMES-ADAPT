#include <Adafruit_LSM6DSOX.h>
#include <HX711.h>

#define SERIAL_BAUD 9600
#define SERIAL_TIMEOUT_MS 500

#define COMMAND_BUF_LEN 128

// IMU
#define SCALE_DOUT_PIN 9
#define SCALE_SCK_PIN 10


#define SCALE_CALIBRATION_FACTOR 450000.f

// Linear actuator
#define LIN_ACT_RPWM_PIN 6
#define LIN_ACT_LPWM_PIN 5

#define LIN_ACT_MIN_MOVE_DURATION_MS 50
#define LIN_ACT_MAX_MOVE_DURATION_MS 20513

#define HALL_PULSES_PER_IN 533

// Motors
#define HALL_RETRACT_PIN 4
#define HALL_EXTEND_PIN 3

#define DEG_PER_RAD 57.295779513082320876798154814105f

class InertialMeasurementUnit {
public:
  bool begin() {
    if (!this->LSM6DS.begin_I2C())
      return false;

    this->LSM6DS.setGyroRange(LSM6DS_GYRO_RANGE_250_DPS);

    // Calibration procedure

    sensors_event_t accel, gyro, temp;

    float Sum = 0.f;

    // Take the average of 10 measurements of angular velocity
    for (int i = 0; i < 10; i++) {
      delay(500);
      this->LSM6DS.getEvent(&accel, &gyro, &temp);
      Sum += getRawGyroRate (gyro);
    }

    this->ZeroRateLevel = Sum / 10.f;

    return true;
  }

  void update(unsigned long DtMs) {
    sensors_event_t accel, gyro, temp;

    this->LSM6DS.getEvent(&accel, &gyro, &temp);
    float AngularRateRadPerMs = (getRawGyroRate(gyro) - this->ZeroRateLevel) / 1000.f;
    this->Angle += AngularRateRadPerMs * DtMs;
  }

  float getAngle() { return this->Angle; }

private:
  float getRawGyroRate(sensors_event_t &gyro) { return gyro.gyro.y; }

  float ZeroRateLevel{0.f};
  float Angle{0.f};
  Adafruit_LSM6DSOX LSM6DS;
};

/// \brief The linear actuator.
class LinearActuator {
public:
  void begin() { this->configurePins(); }

  bool isMoving() const { return this->InPid || this->MotionDurationMs > 0; }

  void update() {
    if (this->isMoving() && !this->InPid &&
        ((millis() - this->MotionStartTime) > this->MotionDurationMs))
      this->stop();
  }

  void startPid() {
    this->InPid = true;
    this->actuate(1);
  }

  void move(unsigned int DurationMs, int Dir) {
    this->actuate(Dir);
    this->MotionStartTime = millis();
    this->MotionDurationMs = DurationMs;
  }

  void home() {
    this->actuate(0);
    delay(LIN_ACT_MAX_MOVE_DURATION_MS);
    this->stop();
  }

  void stop() {
    digitalWrite(LIN_ACT_RPWM_PIN, LOW);
    digitalWrite(LIN_ACT_LPWM_PIN, LOW);

    this->MotionDurationMs = 0;
    this->InPid = false;
  }

  void continuous(int Dir) {
    this->actuate(Dir);
    this->MotionDurationMs = 0; // no timeout
  }

  void setPidVelocity(float Velocity) {
    // Serial.println("Set velocity " + String(Velocity));
    if (this->InPid) {
      if (Velocity > 0) {
        // Serial.println("Forward");
        analogWrite(LIN_ACT_RPWM_PIN, constrain((int)256 * Velocity, 0, 0xFF));
        digitalWrite(LIN_ACT_LPWM_PIN, LOW);
      } else {
        // Serial.println("Backward");
        digitalWrite(LIN_ACT_RPWM_PIN, LOW);
        analogWrite(LIN_ACT_LPWM_PIN, constrain((int)-256 * Velocity, 0, 0xFF));
      }
    }
  }

private:
  unsigned long MotionStartTime{0};
  unsigned int MotionDurationMs{0};
  int ActivePwmPin;
  int InactivePwmPin;
  bool InPid{false};

  void configurePins() {
    pinMode(LIN_ACT_RPWM_PIN, OUTPUT);
    pinMode(LIN_ACT_LPWM_PIN, OUTPUT);
  }

  void actuate(int Dir) {
    switch (Dir) {
    case 0:
      this->ActivePwmPin = LIN_ACT_LPWM_PIN;
      this->InactivePwmPin = LIN_ACT_RPWM_PIN;
      break;
    case 1:
      this->ActivePwmPin = LIN_ACT_RPWM_PIN;
      this->InactivePwmPin = LIN_ACT_LPWM_PIN;
      break;
    }
    digitalWrite(this->ActivePwmPin, HIGH);
    digitalWrite(this->InactivePwmPin, LOW);
  }
};

/// \brief The HX711 scale.
HX711 Scale;
/// \brief The LSM6DSOX IMU.
InertialMeasurementUnit IMU;
/// \brief The linear actuator.
LinearActuator LinAct;

float ForceSetpointLb = 0.f;
unsigned long LastTimeMs;

struct Angles {
  float angleX;
  float angleY;
  float angleZ;
};

void setupLinearActuator() {
  LinAct.begin();
}

void setupScale() {
  Scale.begin(SCALE_DOUT_PIN, SCALE_SCK_PIN);
  Scale.set_scale();
  Scale.tare(); // Reset the scale to 0

  Scale.read_average(); // Get a baseline reading

  Scale.set_scale(SCALE_CALIBRATION_FACTOR); // Adjust to this calibration
                                             // factor for force
}

void setupIMU() {
  if (!IMU.begin()) {
    Serial.println("IMU fail");
    while (1)
      ; // stop everything if could not connect to LSM6DSOX
  }
}

void setupSerial() {
  Serial.begin(SERIAL_BAUD);
  Serial.setTimeout(SERIAL_TIMEOUT_MS);
}

void setup() {
  setupSerial();
  setupIMU();
  setupLinearActuator();
  setupScale();

  Serial.println("a");
  Serial.flush();

  LastTimeMs = millis();
}

void serveMeasureCommand(char const *Args) {
  float const force = Scale.get_units(); // get force
  float const angle = DEG_PER_RAD * IMU.getAngle();

  Serial.print(micros());
  Serial.print(",");
  Serial.print(angle); // update based on calibration factor and calcuation
  Serial.print(",");
  Serial.print(force);
  Serial.println();
}

void serveMotionCommand(char const *Args, int Dir) {
  unsigned int DurationMs;
  if (sscanf(Args, "%u", &DurationMs) != 1)
    return;

  DurationMs = constrain(DurationMs, LIN_ACT_MIN_MOVE_DURATION_MS,
                         LIN_ACT_MAX_MOVE_DURATION_MS);
  LinAct.move(DurationMs, Dir);
}

void serveSetForceCommand(char const *Args) {
  float ForceLb;
  if (sscanf(Args, "%f", &ForceLb) != 1)
    return;

  ForceSetpointLb = ForceLb;
}

void serveExtendCommand(char const *Args) { serveMotionCommand(Args, 1); }

void serveRetractCommand(char const *Args) { serveMotionCommand(Args, 0); }

void serveContinuousExtendCommand() { LinAct.continuous(1); }

void serveContinuousRetractCommand() { LinAct.continuous(0); }

void serveStopCommand(char const *Args) { LinAct.stop(); }

void serveCommand(char const Name, char const *Args) {
  switch (Name) {
  case 'g':
    serveMeasureCommand(Args);
    break;
  case 'e':
    serveExtendCommand(Args);
    break;
  case 'r':
    serveRetractCommand(Args);
    break;
  case 's':
    serveStopCommand(Args);
    break;
  case 'p':
    LinAct.startPid();
    break;
  case 'f':
    serveSetForceCommand(Args);
    break;
  case 'd':
    serveContinuousExtendCommand();
    break; // moving right
  case 'a':
    serveContinuousRetractCommand();
    break; // moving left
  }
}

void serveIncomingCommand() {
  static char CmdBuf[COMMAND_BUF_LEN];

  size_t BytesRead = Serial.readBytesUntil('\n', CmdBuf, COMMAND_BUF_LEN - 1);
  CmdBuf[BytesRead] = 0;

  // char Name;
  // size_t ArgsOff = 1;
  // if (sscanf(CmdBuf, " %c", &Name) != 1)
  //   return;

  // char const *const Args = CmdBuf + ArgsOff;
  serveCommand(CmdBuf[0], CmdBuf + 1);
}

float pid(float MeasuredForce, unsigned long DtMs) {
  static float PreviousError = 0;
  static float Integral = 0;
  static float Kp = 1;
  static float Ki = 0;
  static float Kd = 0;

  float Dt = DtMs == 0 ? 1.f : (float)DtMs;

  float Error = ForceSetpointLb - MeasuredForce;
  float Proportional = Error;
  Integral += Error * Dt;
  float Derivative = (Error - PreviousError) / Dt;

  PreviousError = Error;

  return Kp * Proportional + Ki * Integral + Kd * Derivative;
}

void loop() {
  unsigned long TimeMs = millis();
  unsigned long DtMs = TimeMs - LastTimeMs;
  LastTimeMs = TimeMs;

  IMU.update(DtMs);
  LinAct.update();
  float Force = Scale.get_units();
  // Serial.print("Force " + String(Force) + " ");
  float PidOutput = pid(Force, DtMs);
  // Serial.println(String(Force) + " " + String(PidOutput));
  LinAct.setPidVelocity(PidOutput);
  // system.out.println("Hello World")

  if (Serial.available() > 0)
    serveIncomingCommand();
}
