/// \file
/// \brief
/// Interpret command line arguments.

#ifndef ADAPT_CLIENT_APP_CLI_H
#define ADAPT_CLIENT_APP_CLI_H

struct adpsh_cli_config {
  char const *serial_path;
  char const *monitor_path;
};

void adpsh_cli_parse_args(int argc, char *argv[],
                          struct adpsh_cli_config *config);

#endif // ADAPT_CLIENT_APP_CLI_H
