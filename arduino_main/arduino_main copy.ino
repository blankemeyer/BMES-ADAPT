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
    // Open the Feather's hardware serial port (TX/RX pins).
    // 115200 is the factory default baud rate for the ZL9NSQ sensor.
    Serial1.begin(115200);
    return true;
  }

  void update(unsigned long DtMs) {
    // Process all incoming bytes currently waiting in the serial buffer
    while (Serial1.available()) {
      uint8_t c = Serial1.read();
      
      // STATE 0: Waiting for the start of a new packet. 
      // The ZL9NSQ always starts its packets with the byte 0x55.
      if (this->State == 0 && c == 0x55) { 
        this->State = 1; 
        this->PacketBuf[0] = c; 
      }
      // STATE 1: Checking the packet type.
      // 0x53 specifically identifies this as an Angle data packet.
      else if (this->State == 1 && c == 0x53) { 
        this->State = 2; 
        this->PacketBuf[1] = c; 
      }
      // STATES 2-10: Collecting the rest of the 11-byte packet.
      else if (this->State >= 2 && this->State < 11) {
        this->PacketBuf[this->State++] = c;
        
        // Once we have all 11 bytes, verify and process the data.
        if (this->State == 11) { 
          
          // CHECKSUM VERIFICATION: Add up the first 10 bytes.
          // This ensures the data wasn't corrupted by electrical noise.
          uint8_t sum = 0;
          for (int i = 0; i < 10; i++) {
            sum += this->PacketBuf[i];
          }
          
          // If our sum matches the 11th byte (the checksum byte), the data is good.
          if (sum == this->PacketBuf[10]) {
            
            // EXTRACT PITCH (Y-Axis): The pitch data is split across bytes 4 and 5.
            // We shift byte 5 left by 8 bits and combine it with byte 4.
            short pitchRaw = (this->PacketBuf[5] << 8) | this->PacketBuf[4];
            
            // CONVERT TO DEGREES: Using the formula from the ZL9NSQ datasheet.
            float angleDegrees = ((float)pitchRaw / 32768.0f) * 180.0f;
            
            // CONVERT TO RADIANS: Your main program (serveMeasureCommand) 
            // multiplies by DEG_PER_RAD later, so we store it in radians here.
            this->Angle = angleDegrees / DEG_PER_RAD;
          }
          
          // Reset the state machine to start hunting for the next 0x55 byte.
          this->State = 0; 
        }
      } 
      // ERROR HANDLING: If the sequence breaks (e.g., wrong packet ID), reset.
      else { 
        this->State = 0; 
      }
    }
  }

  // Returns the most recently decoded angle whenever the main loop asks for it.
  float getAngle() { return this->Angle; }

private:
  float Angle{0.f};          // Stores the latest calculated angle in radians
  uint8_t State{0};          // Tracks where we are in the 11-byte reading process
  uint8_t PacketBuf[11];     // Temporarily holds the incoming bytes to form a packet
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
