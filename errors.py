# Copyright (c) 2011 The Chromium OS Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

import re
import sys

class VerifyException(Exception):
  """Exception that contains an error message and a list of error details."""
  def __init__(self, msg, items=None):
    super(VerifyException, self).__init__()
    self.msg = msg
    self.items = items


class ErrorPrinter(object):
  """Formats and prints hook errors and context (project, commit info).

  A new instance of the class needs to be created for each project.  The class
  retains state, so that it only prints out project and commit info once.

  A sample error output for a project would be:
  ------------------------------------------------------------------------------
  Errors in PROJECT *chromiumos/repohooks*!

    COMMIT 10041758:
        Description:
            >staged
            >
            >Change-Id: I2c4f545a20a659541c02be16aa9dc440c876a604
            >
            >
        Errors:
            * Changelist description needs BUG field (after first line)
            * Changelist description needs TEST field (after first line)
            * Found line ending with white space in:
                * src/repohooks/pre-upload.py, line 307
            * Found lines longer than 80 characters (first 5 shown):
                * src/repohooks/pre-upload.py, line 335, 85 chars
  ------------------------------------------------------------------------------
  """
  _INDENT = ' ' * 4

  def __init__(self, project):
    """Inits ErrorPrinter with passed in project."""
    self._project = project
    self._commit = None
    self._printed_project = False
    self._printed_commit = False

  def SetCommit(self, commit, commit_desc):
    """Sets the commit hash subsequent errors belong to."""
    self._commit = commit
    self._commit_desc = commit_desc
    self._printed_commit = False

  @staticmethod
  def _PrintWithIndent(msg, indent_level):
    """Print a block of text with a specified indent level to stderr.

    Args:
      msg: A string to print (may contain newlines).
      indent_level: The number of indents to prefix each line with.  Each indent
          is four characters wide.
    """
    regex = re.compile(r'^', re.M)
    msg = regex.sub(ErrorPrinter._INDENT * indent_level, msg)
    print >> sys.stderr, msg

  @staticmethod
  def _FormatCommitDesc(desc):
    """Returns the properly prefixed commit description."""
    regex = re.compile(r'^', re.M)
    return regex.sub('>', desc)

  @staticmethod
  def _FormatVerifyException(exception):
    """Returns the properly formatted VerifyException as a string."""
    item_prefix = '\n%s* ' % ErrorPrinter._INDENT
    formatted_items = ''
    if exception.items:
      formatted_items = item_prefix + item_prefix.join(exception.items)
    return '* ' + exception.msg + formatted_items

  def PrintVerifyException(self, verify_exception):
    """Prints the hook error to stderr with project and commit context

    Args:
      verify_exception: the hook VerifyException that needs to be printed.
    """
    if not self._printed_project:
      self._printed_project = True
      msg = "Errors in PROJECT *%s*!\n" % self._project
      self._PrintWithIndent(msg, 0)

    if self._commit and not self._printed_commit:
      self._printed_commit = True
      formatted_desc = self._FormatCommitDesc(self._commit_desc)
      self._PrintWithIndent('COMMIT %s:' % self._commit[:8], 1)
      self._PrintWithIndent('Description:', 2)
      self._PrintWithIndent(formatted_desc, 3)
      self._PrintWithIndent('Errors:', 2)

    self._PrintWithIndent(self._FormatVerifyException(verify_exception), 3)

