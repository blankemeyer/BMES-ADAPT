project(
  'adapt',
  ['c'],
  meson_version: '>=1.3.0',
  default_options: {
    'c_std': 'c17',
    'warning_level': '3',
    'python.install_env': 'auto',
  },
)

threads_dep = dependency('threads')
py3_inst = import('python').find_installation('python3', pure: false)
adapt_inc_dir = include_directories('include')

subdir('client')
