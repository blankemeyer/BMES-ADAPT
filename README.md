# BMES-Design-Team

This repository contains the code for the BMES ADAPT project, developed in collaboration with the Nationwide Children Hospital's Gait Analysis Lab.

## System Overview

The ADAPT device consists of:

- a linear actuator, to exert a force on the AFO;
- a load cell, to measure the force registered at the AFO;
- an inertial measurement unit (IMU), to measure the angle of deflection; and
- a microcontroller, to control the hardware components and receive commands from, and transmit measurements to, an external computer

In the current implementation, an [Arduino Nano Every][arduino-nano-every] is used as the microcontroller, and the IMU in use is the STMicroelectronics [LSM6DSOX][lsm6dsox] (in particular, [this module][adafruit-lsm6dsox] from Adafruit).

While the Arduino is in direct control of the hardware, it must be instructed to perform specific actions by an external computer. To facilitate this, a USB serial connection is used, for which a custom ASCII-based protocol has been developed (described [later in this document](#serial-protocol)).

[arduino-nano-every]: https://docs.arduino.cc/hardware/nano-every/
[lsm6dsox]: https://www.st.com/en/mems-and-sensors/lsm6dsox.html
[adafruit-lsm6dsox]: https://www.adafruit.com/product/4438

## Codebase Overview

The codebase has two main components:

- The C++ microcontroller (Arduino) code (see directory [**uc/**](./uc))
- The Python client code (see directory [**pyadapt/**](./pyadapt))

The microcontroller code is meant to be run on the Arduino itself, while the Python code runs on the external computer that is connected via USB to the Arduino.

The microcontroller code is located in the [**uc/**](./uc) directory. It is a [PlatformIO][platform-io] project; see [**uc/README.md**](./uc/README.md) for information on how to install PlatformIO and build and flash the code to a microcontroller.

The Python client code is primarily located in the [**pyadapt/**](./pyadapt) directory; however, the [**adapt.py**](./adapt.py) script for running the client is located in the root project directory for convenience. See [**pyadapt/README.md**](./pyadapt/README.md) for information on how to install the necessary dependencies and run the client.

[platform-io]: https://platformio.org/

## Source Tree Layout

- [adapt.py](./adapt.py): A Python script that can be used to launch the client application.
- [arduino_main/arduino_main.ino](./arduino_main/arduino_main.ino): The previous iteration of the Arduino code, before the PlatformIO-based codebase was created.
- [LICENSE](./LICENSE): The source code license.
- [old/](./old): Files from a couple years ago that aren't used now.
- [pyadapt/](./pyadapt): The Python client project.
- [README.md](./README.md): The file you are reading right now!
- [uc/](./uc): The microcontroller (Arduino) project.

## Serial Protocol

The microcontroller (Arduino) and client computer communicate over a custom USB serial protocol. This is a [request-response][wikipedia-request-response] -type protocol, where the client computer first sends a command, and then the Arduino returns a reply (if the command warrants one).

Currently, all commands and replies are encoded in [ASCII][wikipedia-ascii]. A command consists of a single ASCII character followed by a sequence of zero or more comma-separated arguments and terminated by CR-LF. There is only one kind of reply&mdash;a measurement&mdash;and it consists of three comma-separated data fields terminated by CR-LF.

An overview of the accepted commands is given in the table below.

|Command Char.    |Name               |\# Args.      |Expects Reply?|
|-----------------|-------------------|--------------|--------------|
|`g`              |Request measurement|0             |Yes           |
|`s`              |Stop actuator      |0             |No            |
|`e`              |Extend actuator    |0&ndash;1     |No            |
|`r`              |Retract actuator   |0&ndash;1     |No            |
|`f`              |Start force PID    |1             |No            |
|`a`              |Start angle PID    |1             |No            |

The following sections contain detailed information on each command and the expected reply (if any).

[wikipedia-request-response]: https://en.wikipedia.org/wiki/Request%E2%80%93response
[wikipedia-ascii]: https://en.wikipedia.org/wiki/ASCII

### The `g` Command

The client sends the `g` command to request a new measurement from the Arduino. The command does not accept any arguments.

**Usage:** `g`

Upon receiving the `g` command, the Arduino is expected to return a reply representing a measurement. The reply consists of three comma-separated data fields; in order, they are:

1. The timestamp when the measurement was taken. This is a non-negative integer in the format `12345` representing a number of microseconds since the Arduino was powered on.
2. The angle of deflection, in radians. This is a rational number in the format `1.2345`.
3. The force registed by the load cell, in newtons. This is a rational number in the format `1.2345`.

**Example Reply:** `12345,1.2345,1.2345`

### The `s` Command

The client sends the `s` command to stop the actuator. The command does not accept any arguments.

**Usage:** `s`

Upon receiving the `s` command, the Arduino immediately halts the actuator, regardless of whether it is in PID mode or in the process of a manual extend or retract action.

### The `e` and `r` Commands

The client sends the `e` and `r` commands to manually extend and retract the actuator. The commands accept one optional argument, which is the duration to extend for, in milliseconds. If specified, the duration is provided as a non-negative integer in the format `12345`. On the other hand, if no argument is given, the extend or retract motion will continue indefinitely (until it is cancelled by a subsequent `e`, `r`, `f`, `a`, or `s` command).

**Usage 1:** `e` or `r` (extend or retract indefinitely)

**Usage 2:** `e<duration>` or `r<duration>` (extend or retract for `duration` milliseconds)

**Example 1:** `r` (retract indefinitely)

**Example 2:** `e12345` (extend for 12,345 milliseconds)

Upon receiving the `e` or `r` command, the Arduino puts the actuator in manual control mode (cancelling PID mode, if it was active) and begins the requested motion. When the motion completes, the actuator is stopped (as if the `s` command was used).

### The `f` and `a` Commands

The client sends the `f` and `a` commands to enable the PID control mode for the actuator. The commands differ only in what [process variable][wikipedia-process-variable] (PV) is used by the PID controller: the `f` command uses the force registered by the load cell as the PV, while the `a` command uses the deflection angle as the PV. Both commands require one argument which specifies the [setpoint][wikipedia-setpoint], provided as a rational number in the format `1.2345`. For force-based PID, the setpoint is a force in newtons, while for angle-based PID the setpoint is an angle in radians.

**Usage:** `f<setpoint>` or `a<setpoint>` (start force- or angle-based PID with setpoint `setpoint`)

**Example:** `a1.2345` (start angle-based PID with a setpoint of 1.2345 radians)

[wikipedia-process-variable]: https://en.wikipedia.org/wiki/Process_variable
[wikipedia-setpoint]: https://en.wikipedia.org/wiki/Setpoint_(control_system)

Upon receiving the `f` or `a` command, the Arduino puts the actuator in PID control mode (cancelling manual mode, if it was active) and begins the PID control loop. PID control mode continues indefinitely until cancelled (or restarted) by a subsequent `e`, `r`, `f`, `a`, or `s` command.
