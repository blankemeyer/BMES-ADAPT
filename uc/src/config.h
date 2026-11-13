#ifndef ADAPT_CONFIG_H
#define ADAPT_CONFIG_H

#define SERIAL_BAUD 9600
#define SERIAL_TIMEOUT_MS 500

#define COMMAND_BUF_LEN 128

#define SCALE_DOUT_PIN 9
#define SCALE_SCK_PIN 10

#define SCALE_CALIBRATION_FACTOR 450000.f

#define LIN_ACT_RPWM_PIN 6
#define LIN_ACT_LPWM_PIN 5

#define LIN_ACT_MIN_MOVE_DURATION_MS 50
#define LIN_ACT_MAX_MOVE_DURATION_MS 20513

#define HALL_PULSES_PER_IN 533

#ifdef ADAPT_BOARD_FEATHER_NRF52840
// Feather pins 3 and 4 drive its on-board LEDs, so the Hall sensors move
#define HALL_RETRACT_PIN 12
#define HALL_EXTEND_PIN 11
#else
#define HALL_RETRACT_PIN 4
#define HALL_EXTEND_PIN 3
#endif

#ifdef ADAPT_BOARD_FEATHER_NRF52840
// DFRobot ZL9NSQ attitude module
#define ZL9NSQ_USE_UART 0 // 0 = Bluetooth (module default), 1 = wired UART
#define ZL9NSQ_BAUD 115200
#define ZL9NSQ_SW_EN_PIN 13 // remove if the module powers itself (battery)
#define ZL9NSQ_NAME_PREFIX "ZL23"
#define ZL9NSQ_QUAT_OFFSET 0 // VERIFY: byte offset of the quaternion
#define ZL9NSQ_HINGE_AXIS_X 0.f // sensor axis the AFO hinge turns about
#define ZL9NSQ_HINGE_AXIS_Y 1.f
#define ZL9NSQ_HINGE_AXIS_Z 0.f
#define ZL9NSQ_ANGLE_SIGN 1.f // set to -1.f if angles come out reversed
#define ZL9NSQ_CONNECT_TIMEOUT_MS 15000UL
#define ZL9NSQ_STALE_MS 100UL
#endif

#endif
