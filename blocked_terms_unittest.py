#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Copyright 2020 The Chromium OS Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

"""Unit tests for blocked_terms.txt and unblocked_terms.txt.

   Implements unit tests for the blocked terms and unblocked terms
   regex processed by pre-upload.py.
"""

from __future__ import print_function

import os
import sys
import types


# pylint: disable=W0212
# We access private members of the pre_upload module.

# Make sure we can find the chromite paths.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)),
                                '..', '..'))

# The sys.path monkey patching confuses the linter.
# pylint: disable=wrong-import-position
from chromite.lib import cros_test_lib
from chromite.lib import osutils


assert sys.version_info >= (3, 6), 'This module requires Python 3.6+'


pre_upload = __import__('pre-upload')


class CheckFilesTest(cros_test_lib.MockTestCase, cros_test_lib.TempDirTestCase):
  """Tests for blocked and unblocked files."""

  DIFF = 'diff'
  MATCH = 'match'

  def setUp(self):
    pre_upload.CACHE.clear()

    self.common_keywords = osutils.ReadFile(
        os.path.join(pre_upload._get_hooks_dir(),
                     pre_upload.BLOCKED_TERMS_FILE))

    self.unblocked_keywords = osutils.ReadFile(
        os.path.join(pre_upload._get_hooks_dir(),
                     pre_upload.UNBLOCKED_TERMS_FILE))

    self.PatchObject(pre_upload, '_get_affected_files',
                     return_value=['x.ebuild'])
    self.PatchObject(pre_upload, '_filter_files', return_value=['x.ebuild'])
    self.rf_mock = self.PatchObject(osutils, 'ReadFile')
    self.diff_mock = self.PatchObject(pre_upload, '_get_file_diff')
    self.desc_mock = self.PatchObject(pre_upload, '_get_commit_desc')
    self.project = pre_upload.Project(name='PROJECT', dir='./', remote=None)

  def CheckKeyword(self, test):
    """Test a particular keyword.

    Args:
      test: { DIFF: [(int, 'line to test keyword against'), ],
              MATCH: number of matched terms or None, }
    """
    def _check_keyword(unblocked):
      self.desc_mock.return_value = 'Commit message'
      self.diff_mock.return_value = test[self.DIFF]
      failures = pre_upload._check_keywords(self.project, 'COMMIT', ())
      if unblocked:
        self.assertEqual(failures, [])
        return
      # Check that unblocked lines are not found or
      # that blocked lines are found.
      if ((not test[self.MATCH] and failures) or
          (not failures or test[self.MATCH] != len(failures[0].items))):
        if failures:
          for failure in failures[0].items:
            print(failure, file=sys.stderr)
          self.assertEqual(test[self.MATCH], len(failures[0].items))
        else:
          self.assertEqual(failures, [])
      return

    # Check blocked terms.
    self.rf_mock.side_effect = [self.common_keywords, str('')]
    _check_keyword(unblocked=False)

    # Check unblocked terms.
    self.rf_mock.side_effect = [self.common_keywords, self.unblocked_keywords]
    _check_keyword(unblocked=True)


  def test_keywords(self):
    blocked = {self.DIFF: [], self.MATCH: 0}
    unblocked = {self.DIFF: [], self.MATCH: 0}
    for name, member in globals().items():
      if (isinstance(member, types.FunctionType)
          and name.startswith('_keyword_')):
        keyword = member()
        blocked[self.DIFF] = blocked[self.DIFF] + keyword[0]
        unblocked[self.DIFF] = unblocked[self.DIFF] + keyword[1]

    blocked[self.MATCH] = len(blocked[self.DIFF])
    self.CheckKeyword(blocked)
    self.CheckKeyword(unblocked)


# For every keyword, define a function named _keyword_?? that return
# a list containing a list of blocked strings and a list of unblocked
# strings.
#     _keyword_foo()
#       returns: ([(int, 'blocked line1'), ...], [(int, 'unblocked line'), ...])
#


def _keyword_mitm():
  return (
      # blocked
      [(1, 'blocked mitm '),
       (2, 'blocked (mitm)'),
       (3, 'blocked .mitm'),
       (4, 'blocked MITM'),
       (5, 'blocked mitm1'),],
      # unblocked
      [(11, 'unblocked (commitment)'),
       (12, 'unblocked DailyLimitMins'),],
  )


def _keyword_sane():
  return (
      # blocked
      [(1, 'blocked sane '),
       (2, 'blocked (sane)'),
       (3, 'blocked .sane'),
       (4, 'blocked SANE'),
       (5, 'blocked sane1'),
       (6, 'blocked insane'),
       (7, 'blocked .insane'),],
      # unblocked
      [(11, 'unblocked asanEnabled'),],
  )


def _keyword_whitelist():
  return (
      # blocked
      [(1, 'blocked white list '),
       (2, 'blocked white-list'),
       (3, 'blocked whitelist'),
       (4, 'blocked _whitelist'),
       (5, 'blocked whitelist1'),
       (6, 'blocked whitelisted'),],
      # unblocked
      [(11, 'unblocked white dog list'),],
  )


def _keyword_sanity():
  return (
      # blocked
      [(1, 'blocked sanity '),
       (2, 'blocked (sanity)'),
       (3, 'blocked struct.sanity'),
       (4, 'blocked SANITY'),
       (5, 'blocked AndroidSanityCheck'),],
      # unblocked
      [],
  )


if __name__ == '__main__':
  cros_test_lib.main(module=__name__)
