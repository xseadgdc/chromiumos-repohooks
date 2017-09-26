#!/usr/bin/env python2
# Copyright 2017 The Chromium OS Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

'''Wrapper for git-clang-format to enforce formatting in presubmit checks.

Enforces formatting on the whole project or optionally on certain subdirectories
only, e.g. only certain sub-projects in platform2.

Usage: git-clang-format-wrapper.py
       enforces formatting of the whole project.

       git-clang-format-wrapper.py dir1 dir2 dir3
       enforces formatting in the given directories only.
'''

from __future__ import print_function

import os
import re
import string
import subprocess
import sys

# Find chromite!
sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..'))

from chromite.lib import cros_logging as logging
from chromite.lib import constants
from chromite.lib import commandline


def _FindToolInChroot(name):
  """Finds a tool in the chroot."""
  path = os.path.join(constants.SOURCE_ROOT, 'chroot', 'usr', 'bin', name)
  if not os.path.exists(path):
    raise EnvironmentError('The %s tool could not be found in the chroot. '
                           'Please run `cros_sdk` first.' % name)
  return path


CLANG_FORMAT_PATH = _FindToolInChroot('clang-format')
GIT_CLANG_FORMAT_PATH = _FindToolInChroot('git-clang-format')


def main(argv):
  '''Enforce formatting.

  Returns 1 if there is a clang-format-worthy change in the project or
  optionally in subdirectories only and prints out a message. Returns 0 if there
  is no format-worthy change in the project or in any of the subdirectories,
  respectively. Only direct subdirectories are allowed.
  '''

  # Get directories to enforce formatting on from the command line.
  parser = commandline.ArgumentParser(description=__doc__)
  parser.add_argument('dirs', nargs='*',
                      help='List of directories that enforce formatting.')
  opts = parser.parse_args(argv)

  # Figure out the base commit id.
  get_base_commit_cmd = ['git', 'merge-base', '--fork-point', 'cros/master']
  base_commit = subprocess.check_output(get_base_commit_cmd).rstrip()

  # Have git clang-format produce a diff for us with all formatting changes.
  get_diff_cmd = [GIT_CLANG_FORMAT_PATH, '--binary', CLANG_FORMAT_PATH,
                  '--diff', '--style=file', base_commit]
  patch = subprocess.check_output(get_diff_cmd)

  # If no command line args were given, format the whole project.
  if not opts.dirs:
    # Check for a diff marker.
    if '+++' not in patch:
      return 0
    logging.error('**** The project requires source formatting.')
    logging.error('     Please run git clang-format --style=file ' +
                  base_commit)
    return 1

  # Otherwise, format subdirectories only.
  enforced_dirs = {}
  for subdir in opts.dirs:
    # Bail if the directory does not exist. It usually means that PRESUBMIT.cfg
    # is not configured properly (e.g. misspelled directory).
    if not os.path.isdir(subdir):
      logging.error('**** Invalid call to git-clang-format-wrapper.py.')
      logging.error('     Directory "%s" does not exist' % subdir)
      return 1
    enforced_dirs[subdir] = 1

  # Find out if any of the enforced directories have formatting changes.
  # Matches e.g.
  #   +++ b/login_manager/session_manager_impl.cc
  # and extracts the directory "login_manager".
  formatted_dirs = {}
  dir_re = re.compile(r'^\+\+\+ b\/(\w+)\/.*')
  for line in string.split(patch, '\n'):
    match_result = dir_re.match(line)
    if match_result:
      subdir = match_result.group(1)
      if subdir in enforced_dirs:
        formatted_dirs[subdir] = 1

  # Return OK if no format-worthy change in an enforced directory has been made.
  if not formatted_dirs:
    return 0

  # Print error with instructions to fix.
  logging.error('**** The following directories require source formatting:')
  for subdir in formatted_dirs:
    logging.error('       - ' + subdir)
  logging.error('     Please run git clang-format --style=file ' + base_commit)
  return 1

if __name__ == '__main__':
  commandline.ScriptWrapperMain(lambda _: main)
