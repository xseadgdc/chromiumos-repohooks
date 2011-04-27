# Copyright (c) 2011 The Chromium OS Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.

import os
import subprocess

# Helpers

def get_hooks_dir():
  cmd = ['repo', 'forall', 'chromiumos/repohooks', '-c', 'pwd']
  return subprocess.Popen(cmd, stdout=subprocess.PIPE).communicate()[0].strip()

def get_diff():
  cmd = ['git', 'show', 'HEAD']
  return subprocess.Popen(cmd, stdout=subprocess.PIPE).communicate()[0]

# Hooks

def run_checkpatch(project):
  hooks_dir = get_hooks_dir()
  cmd = ['%s/checkpatch.pl' % hooks_dir, '-']
  p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
  output = p.communicate(get_diff())[0]
  if p.returncode:
    raise Exception('checkpatch.pl errors/warnings\n\n' + output)

# Base

def setup_project_hooks():
  return {
    "chromiumos/third_party/kernel": [run_checkpatch]
    }

def run_project_hooks(project, hooks):
  cmd = ['repo', 'forall', project, '-c', 'pwd']
  proj_dir = subprocess.Popen(cmd, stdout=subprocess.PIPE).communicate()[0]
  proj_dir = proj_dir.strip()
  os.chdir(proj_dir)
  if hooks.has_key(project):
    for hook in hooks[project]:
      hook(project)

# Main

def main(project_list, **kwargs):
  hooks = setup_project_hooks()
  for project in project_list:
    run_project_hooks(project, hooks)

if __name__ == '__main__':
  main()
