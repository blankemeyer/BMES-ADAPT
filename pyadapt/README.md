# pyadapt

This is the host client application as a [Python package][python-package].

[python-package]: https://docs.python.org/3/tutorial/modules.html#packages

## Overview

The client application provides a graphical user interface (GUI) for controlling the ADAPT device and plotting and exporting measured data. The application is written in Python 3.12 and makes use of [Tk][tk] for creating windows and graphical widgets.

[tk]: https://en.wikipedia.org/wiki/Tk_(software)

## Prerequisites

To run the client application, you need [CPython][cpython] 3.12 or newer. See the [official instructions][cpython-installation] for installing CPython on your system.

The client application requires other dependencies to run, but they can be installed automatically. See the below [How to Run](#how-to-run) section for details.

[cpython]: https://en.wikipedia.org/wiki/CPython
[cpython-installation]: https://www.python.org/downloads/

## How to Run

There are many ways to run the client application. The recommended and most convenient method is to use `pipx` or `uvx`. This is described in the first two sections below. However, `pipx` and `uvx` are third-party software that must be installed in addition to Python. It is also possible, though more cumbersome, to run the client using only tools from a standard Python installation; see [How to Run with Standard Python Tools](#how-to-run-with-standard-python-tools) for details.

### How to Run With pipx

[**pipx**][pipx] is a tool for running Python applications. See the [official instructions][pipx-installation] for how to install pipx on your system.

Simply `cd` to the `pyadapt` directory and then type:

```sh
pipx run . # Insert any additional arguments here
```

[pipx]: https://github.com/pypa/pipx
[pipx-installation]: https://pipx.pypa.io/stable/how-to/install-pipx/

### How to Run with uvx

[**uvx**][uvx] is an alternative to pipx created by the uv project. See the [official instructions][uvx-installation] for how to install uv (which provides uvx).

Simply `cd` to the `pyadapt` directory and then type:

```sh
uvx . # Insert any additional arguments here
```

[uvx]: https://docs.astral.sh/uv/guides/tools/#running-tools
[uvx-installation]: https://docs.astral.sh/uv/getting-started/installation/

### How to Run With uv

[**uv**][uv] is a tool that can manage virtual environments, build and install packages, and run scripts.

First, `cd` to the `pyadapt` directory and create a virtual environment. Using `uv`:

```sh
uv venv
```

This creates a virtual environment named `.venv` within the `pyadapt` directory. You do not need to activate it.

Next, install the `adapt` package and its dependencies into the virtual environment. From the `pyadapt` directory, type:

```sh
uv pip install -e .
```

If successful, the `adapt` script is made available to `uv`. Run it with:

```sh
uv run adapt # Insert any additional arguments here
```

[uv]: https://docs.astral.sh/uv/

### How to Run with Standard Python Tools

This approach is like [How to Run with uv](#how-to-run-with-uv), but the virtual environment must be manually activated.

First, `cd` to the root project directory and then type:

```sh
python3 -m venv .venv
```

This creates a virtual environment named `.venv` within the root project directory. Next, you need to activate the environment. The instructions for activation differ slightly by shell:

#### Activating the Virtual Environment in Bash or Zsh

From the root project directory, type:

```sh
source .venv/bin/activate
```

#### Activating the Virtual Environment in Windows PowerShell

From the root project directory, type:

```ps
.venv\Scripts\Activate.ps1
```

#### Installing Dependencies

Once the virtual environment has been activated, type:

```sh
pip install -e pyadapt/
```

This installs all required dependencies in the virtual environment.

Now, you are ready to run the client application. Type:

```sh
adapt
```

Note, when you exit and re-launch your shell, you will need to perform the steps for activation again to gain access to the installed dependencies and the `adapt` command.

## Architecture

Application code uses a frontend-backend model. The frontend manages the user interface (UI) while the backend manages communication with the device. These concepts are represented in the code by the `Frontend`, `Backend`, and `BackendObserver` interfaces. (`Frontend` provides a means to run the frontend's main loop; `Backend` is the frontend's interface to the backend; and `BackendObserver` is the backend's interface to the frontend.)

### Multithreading

The client application uses 3 threads:

- **Main thread:** All frontend code runs on the main thread.

- **Serial reader thread:** Communication with the ADAPT device utilizes a USB serial connection. While it is possible to use polling (a non-blocking operation) to read serial data, other work happening on the same thread may delay reading. In the worst case, the queue the operating system uses to buffer incoming serial data fills before the data is read, and the data is pushed out of the queue and forever lost. Therefore, to ensure that serial data is read in a timely manner, a thread is dedicated to serial reading.

- **Event loop thread:** Messages sent asynchronously from host-to-device or from device-to-host are serialized and delivered with an event loop. The event loop runs on a separate thread to enhance parallelism when [free threading][free-threading] is used.

[free-threading]: https://docs.python.org/3/howto/free-threading-python.html
