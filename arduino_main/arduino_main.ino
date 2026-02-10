#include <HX711.h>
#include <MPU6050_light.h>
#include <Wire.h>

#define SERIAL_BAUD 9600
#define SERIAL_TIMEOUT_MS 500

#define COMMAND_BUF_LEN 128

#define SCALE_DOUT_PIN 9
#define SCALE_SCK_PIN 10

#define SCALE_CALIBRATION_FACTOR -7770.f

#define LIN_ACT_RPWM_PIN 6
#define LIN_ACT_LPWM_PIN 5

#define LIN_ACT_MIN_MOVE_DURATION_MS 50
#define LIN_ACT_MAX_MOVE_DURATION_MS 20513

#define HALL_PULSES_PER_IN 533

#define HALL_RETRACT_PIN 4
#define HALL_EXTEND_PIN 3

/// \brief The HX711 scale.
HX711 Scale;
/// \brief The MPU6050 IMU.
MPU6050 IMU(Wire);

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

/// \brief The linear actuator.
LinearActuator LinAct;

struct Angles {
  float angleX;
  float angleY;
  float angleZ;
};

void setupLinearActuator() {
  // Serial.println("Setup linear actuator");
  LinAct.begin();
  LinAct.home();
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
  Wire.begin();

  // Serial.println("Setup IMU");

  byte status = IMU.begin();
  if (status != 0) {
    Serial.println("IMU fail");
    Serial.println(status);
    while (1)
      ; // stop everything if could not connect to MPU6050
  }

  // Serial.println(status);
  IMU.calcOffsets(); // gyro and accelerometer
  // Serial.println("Done calculating offsets");
}

void setupSerial() {
  Serial.begin(SERIAL_BAUD);
  Serial.setTimeout(SERIAL_TIMEOUT_MS);
}

void setup() {
  setupSerial();
  //setupIMU();
  setupLinearActuator();
  setupScale();

  delay(1000);
  Serial.print("a");
  Serial.flush();

  LinAct.startPid();
  // TODO: send status updates to GUI on calibration, initial position

  // TODO: account for initial position?

  // Serial.println("Initial:");
  // Serial.print("X : ");
  // Serial.print(IMU.getAngleX());
  // Serial.print("\tY : ");
  // Serial.print(IMU.getAngleY());
  // Serial.print("\tZ : ");
  // Serial.println(IMU.getAngleZ());
  // Serial.println();
}

struct Angles measureAverageAngles() {
  // sumX = 0;
  // sumY = 0;
  // sumZ = 0;
  // readingCount = 0;

  // while ((millis() - timer) < 10) { // Collect data for 1 second
  //   IMU.update();
  //   sumX += IMU.getAngleX();
  //   sumY += IMU.getAngleY();
  //   sumZ += IMU.getAngleZ();
  //   readingCount++;
  // }
  IMU.update();
  Angles result;
  result.angleX = IMU.getAngleX();
  result.angleY = IMU.getAngleY();
  result.angleZ = IMU.getAngleZ();
  // if (readingCount > 0) {

  // } else {
  //   result.angleX = 0;
  //   result.angleY = 0;
  //   result.angleZ = 0;
  // }

  return result;
}

void serveMeasureCommand(char const *Args) {
  float const force = Scale.get_units(); // get force
  Angles const avgAngles = measureAverageAngles();

  Serial.print(
      avgAngles.angleZ); // update based on calibration factor and calcuation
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

void serveExtendCommand(char const *Args) { serveMotionCommand(Args, 1); }

void serveRetractCommand(char const *Args) { serveMotionCommand(Args, 0); }

void serveContinuousExtendCommand() {
  LinAct.continuous(1);
}

void serveContinuousRetractCommand() {
  LinAct.continuous(0); 
}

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
  case 'd':
    serveContinuousExtendCommand(); 
    break;  // moving right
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

float pid(float MeasuredForce) {
  static float PreviousError = 0;
  static float Integral = 0;
  static unsigned long PreviousTime = 0;
  static float Setpoint = 1;
  static float Kp = 1;
  static float Ki = 0;
  static float Kd = 0;

  unsigned long Time = millis();
  float Dt = (float)(Time - PreviousTime);
  if (Dt == 0.f)
    Dt = 1.f;

  float Error = Setpoint - MeasuredForce;
  float Proportional = Error;
  Integral += Error * Dt;
  float Derivative = (Error - PreviousError) / Dt;
  PreviousTime = Time;

  // Serial.print("Dt " + String(Dt) + " ");
  // Serial.print("Error " + String(Error) + " ");
  // Serial.print("Integral " + String(Integral) + " ");
  // Serial.print("Derivative " + String(Derivative) + " ");

  PreviousError = Error;

  return Kp * Proportional + Ki * Integral + Kd * Derivative;
}

void loop() {
  // Serial.println((float)Hall / (float)HALL_PULSES_PER_IN);

  //IMU.update();
  LinAct.update();
  float Force = Scale.get_units();
  // Serial.print("Force " + String(Force) + " ");
  float PidOutput = pid(Force);
  // Serial.println(String(Force) + " " + String(PidOutput));
  LinAct.setPidVelocity(PidOutput);
  // system.out.println("Hello World")

  if (Serial.available() > 0)
    serveIncomingCommand();
}
