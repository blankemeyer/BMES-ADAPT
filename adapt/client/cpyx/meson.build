client_cpyx = py3_inst.extension_module(
  '_adapt_client',
  '_adapt_client.c',
  # Disable 'pedantic' warnings.
  override_options: {'warning_level': '2'},
  # Hide definitions not part of the CPython 'limited API' since CPython 3.4.
  limited_api: '3.4',
  dependencies: client_lib_dep,
  include_directories: adapt_inc_dir,
  implicit_include_directories: false,
  # NOTE: this is not necessary since CPython 3.13.
  c_args: '-DPY_SSIZE_T_CLEAN',
  install: true,
)
