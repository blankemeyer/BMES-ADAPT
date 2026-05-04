# pyadapt

This is the client application as a [Python package][python-package].

[python-package]: https://docs.python.org/3/tutorial/modules.html#packages

## Overview

The client application provides a graphical user interface (GUI) for controlling the ADAPT device and plotting and exporting measured data. The application is written in Python 3.12 and makes use of [Tk][tk] for creating windows and graphical widgets.

[tk]: https://en.wikipedia.org/wiki/Tk_(software)

## Prerequisites

To run the client application, you need [CPython][cpython] 3.12 or newer. See the [official instructions][cpython-installation] for installing CPython on your system.

The client application requires other dependencies to run, but they can be installed automatically; see the [How to Run](#how-to-run) section for details.

[cpython]: https://en.wikipedia.org/wiki/CPython
[cpython-installation]: https://www.python.org/downloads/

## How to Run

The package defines a script named `adapt` which runs the application. There are many ways to run this script; a few different methods are described in the following sections.

### How to Run with `adapt.py`

In the root project directory, there is a Python script named `adapt.py` that can be used to launch the client application. The script does not install dependencies automatically, so it is recommended to first create a Python virtual environment and install the requisite dependencies.

To do so, `cd` in the root project directory and then type:

```sh
python3 -m venv .venv
```

This creates a virtual environment named `.venv` within the root project directory. Next, you need to "activate" the environment. The instructions for activation differ slightly by shell:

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

Now, you are ready to run the client application. You can either type

```sh
python3 adapt.py
```

to run the launcher script, or simply:

```sh
adapt
```

Note, when you exit and re-launch your shell, you will need to perform the steps for activation again to gain access to the installed dependencies and the `adapt` command.

### How to Run With pipx

[**pipx**][pipx] is a tool for running Python applications. See the [official instructions][pipx-installation] for how to install pipx on your system.

Simply `cd` into the `pyadapt` directory and then type:

```sh
pipx run . # Insert any additional arguments here
```

[pipx]: https://github.com/pypa/pipx
[pipx-installation]: https://pipx.pypa.io/stable/how-to/install-pipx/

### How to Run with uvx

[**uvx**][uvx] is an alternative to pipx created by the uv project. See the [official instructions][uvx-installation] for how to install uv (which provides uvx).

Simply `cd` into the `pyadapt` directory and then type:

```sh
uvx . # Insert any additional arguments here
```

[uvx]: https://docs.astral.sh/uv/guides/tools/#running-tools
[uvx-installation]: https://docs.astral.sh/uv/getting-started/installation/

### How to Run With uv

[**uv**][uv] is a tool that can manage virtual environments, build and install packages, and run scripts.

First, `cd` into the `pyadapt` directory and create a virtual environment. Using `uv`:

```sh
uv venv
````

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