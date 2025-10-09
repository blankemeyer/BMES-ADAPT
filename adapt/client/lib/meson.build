client_lib = static_library(
  'adapt_client',
  'listener.c',
  'os.c',
  'report.c',
  'request.c',
  'serial.c',
  'support.c',
  dependencies: threads_dep,
  include_directories: adapt_inc_dir,
  implicit_include_directories: false,
  # We use some SUSv3 features,
  # so make those definitions available.
  c_args: '-D_XOPEN_SOURCE=600',
)
client_lib_dep = declare_dependency(link_with: client_lib, include_directories: adapt_inc_dir)
