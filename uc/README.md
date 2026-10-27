# uc

This is the microcontroller (Arduino) code as a [PlatformIO][platform-io] project.

[platform-io]: https://platformio.org/

## Prerequisites

To build and flash the microcontroller code, you need PlatformIO installed. PlatformIO is available as an extension for [VS Code][vs-code] or as a standalone command-line tool called "PlatformIO Core." Either the extension or PlatformIO Core can be used. See the [official instructions][extension-instructions] for installing the extension, or [these instructions][core-instructions] for installing PlatformIO Core.

[vs-code]: https://code.visualstudio.com/
[extension-instructions]: https://platformio.org/platformio-ide
[core-instructions]: https://docs.platformio.org/en/latest/core/installation/methods/index.html

## How to Build

To check that the code compiles without flashing it to the microcontroller, you can build it. With the PlatformIO extension, select the `nano_every > General > Build` item in the "PROJECT TASKS" panel from the "PlatformIO" tab on the VS Code sidebar. Alternatively, with PlatformIO Core, simply type the following command from the `uc` directory:

```sh
pio run
```

## How to Flash

To flash (upload) the program to the microcontroller, you must first connect it to your computer via USB. Then, if you are using the PlatformIO extension, you can select the `nano_every > General > Upload` item in the "PROJECT TASKS" panel from the "PlatformIO" tab on the VS Code sidebar. Otherwise, if you are using PlatformIO Core, simply type the following command from the `uc` directory:

```sh
pio run -t upload
```

## Serial Monitor

While, the device can be controlled entirely from the Python client application, it is frequently useful for debugging purposes to be able to send raw commands to the microcontroller and inspect the raw replies directly.

PlatformIO provides a utility that can be used for this purpose, but it is not recommended to use it (at least with default settings) as it may send a command before you are done typing it. Instead, it is recommended to use the Arduino IDE serial monitor. In the Arduino IDE, the serial monitor can be opened via the `Tools > Serial Monitor` menu option. Make sure to set the baud rate to 9600.
