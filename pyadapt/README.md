# pyadapt

This is the client application as a Python package.

## How to Run

The package defines a script named `adapt` which runs the application. There are many ways to run this script; a few different methods are described in the following sections.

### How to Run With pipx

[**pipx**](https://github.com/pypa/pipx) is a tool for running Python applications. See the [official instructions](https://pipx.pypa.io/stable/how-to/install-pipx/) for how to install pipx on your system.

Simply `cd` into the `pyadapt` directory and then type:

```sh
pipx run . # Insert any additional arguments here
```

### How to Run with uvx

[**uvx**] is an alternative to pipx created by the uv project. See the [official instructions](https://docs.astral.sh/uv/getting-started/installation/) for how to install uv (which provides uvx).

Simply `cd` into the `pyadapt` directory and then type:

```sh
uvx . # Insert any additional arguments here
```

### How to Run With uv

[**uv**](https://docs.astral.sh/uv/) is a tool that can manage virtual environments, build and install packages, and run scripts.

First, `cd` into the `pyadapt` directory and create a virtual environment if you have not already done so. Using `uv`:

```sh
uv venv
````

This creates a virtual environment named `.venv` within the `pyadapt` directory. You do not need to activate it.

Next, install the `adapt` package and its dependencies into the virtual environment. From the `pyadapt` directory, type:

```sh
uv pip install -e .
```

If successful, the `adapt` script is made avaiable to `uv`. Run it with:

```sh
uv run adapt # Insert any additional arguments here
```
