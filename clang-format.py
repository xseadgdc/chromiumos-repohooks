#!/usr/bin/env python2
# -*- coding:utf-8 -*-
# Copyright 2017 The Chromium OS Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

"""Wrapper to run git-clang-format and parse its output."""

from __future__ import print_function

import glob
import os
import sys

_path = os.path.realpath(__file__ + '/../../..')
if sys.path[0] != _path:
  sys.path.insert(0, _path)
del _path

from chromite.lib import commandline
from chromite.lib import constants
from chromite.lib import cros_build_lib


# Since we're asking git-clang-format to print a diff, all modified filenames
# that have formatting errors are printed with this prefix.
DIFF_MARKER_PREFIX = '+++ b/'


def _FindToolInChroot(name):
  """Finds a tool in the chroot."""
  path = os.path.join(constants.SOURCE_ROOT, 'chroot', 'usr', 'bin', name)
  if not os.path.exists(path):
    raise EnvironmentError('The %s tool could not be found in the chroot. '
                           'Please run `cros_sdk` first.' % name)
  return path


def _GetChrootLdLibraryPath():
  """Gets LD_LIBRARY_PATH for the chroot to run Python/clang-format."""
  chroot_path = os.path.join(constants.SOURCE_ROOT, 'chroot')
  library_paths = [
      os.path.join(chroot_path, 'lib64'),
      os.path.join(chroot_path, 'usr', 'lib64'),
      glob.glob(os.path.join(chroot_path,
                             'usr/lib/gcc/x86_64-pc-linux-gnu/*'))[0],
  ]
  return ':'.join(library_paths)


def main(argv):
  """Checks if a project is correctly formatted with clang-format.

  Returns 1 if there are any clang-format-worthy changes in the project (or
  on a provided list of files/directories in the project), 0 otherwise.
  """

  DEFAULT_CLANG_FORMAT = _FindToolInChroot('clang-format')

  parser = commandline.ArgumentParser(description=__doc__)
  parser.add_argument('--clang-format', default=DEFAULT_CLANG_FORMAT,
                      help='The path of the clang-format executable.')
  parser.add_argument('--git-clang-format',
                      default=_FindToolInChroot('git-clang-format'),
                      help='The path of the git-clang-format executable.')
  parser.add_argument('--style', metavar='STYLE', type=str, default='file',
                      help='The style that clang-format will use.')
  parser.add_argument('--extensions', metavar='EXTENSIONS', type=str,
                      help='Comma-separated list of file extensions to '
                           'format.')
  parser.add_argument('--fix', action='store_true',
                      help='Fix any formatting errors automatically.')

  scope = parser.add_mutually_exclusive_group(required=True)
  scope.add_argument('--commit', type=str, default='HEAD',
                     help='Specify the commit to validate.')
  scope.add_argument('--working-tree', action='store_true',
                     help='Validates the files that have changed from '
                          'HEAD in the working directory.')

  parser.add_argument('files', type=str, nargs='*',
                      help='If specified, only consider differences in '
                           'these files/directories.')

  opts = parser.parse_args(argv)

  cmd = []
  extra_env = {}
  if opts.clang_format == DEFAULT_CLANG_FORMAT:
    # If we are using the clang-format in the chroot, we need to run it with
    # LD_LIBRARY_PATH. That also means that we need to run Python with it, so we
    # also need to run the chrooted version of Python.
    cmd.append(_FindToolInChroot('python'))
    extra_env['LD_LIBRARY_PATH'] = _GetChrootLdLibraryPath()
  cmd.extend([opts.git_clang_format, '--binary', opts.clang_format, '--diff'])
  if opts.style:
    cmd.extend(['--style', opts.style])
  if opts.extensions:
    cmd.extend(['--extensions', opts.extensions])
  if not opts.working_tree:
    cmd.extend(['%s^' % opts.commit, opts.commit])
  cmd.extend(['--'] + opts.files)

  # Fail gracefully if clang-format itself aborts/fails.
  try:
    result = cros_build_lib.RunCommand(cmd=cmd,
                                       print_cmd=True,
                                       extra_env=extra_env,
                                       stdout_to_pipe=True)
  except cros_build_lib.RunCommandError as e:
    print('clang-format failed:\n%s' % (e,), file=sys.stderr)
    print('\nPlease report this to the clang team.', file=sys.stderr)
    return 1

  stdout = result.output
  if stdout.rstrip('\n') == 'no modified files to format':
    # This is always printed when only files that clang-format does not
    # understand were modified.
    return 0

  diff_filenames = []
  for line in stdout.splitlines():
    if line.startswith(DIFF_MARKER_PREFIX):
      diff_filenames.append(line[len(DIFF_MARKER_PREFIX):].rstrip())

  if diff_filenames:
    if opts.fix:
      cros_build_lib.RunCommand(cmd=['git', 'apply'],
                                print_cmd=False,
                                input=stdout)
    else:
      print('The following files have formatting errors:')
      for filename in diff_filenames:
        print('\t%s' % filename)
      print('You can run `%s --fix %s` to fix this' %
            (sys.argv[0],
             ' '.join(cros_build_lib.ShellQuote(arg) for arg in argv)))
      return 1

if __name__ == '__main__':
  commandline.ScriptWrapperMain(lambda _: main)
