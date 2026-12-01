"""Register the real launch_testing invocation with colcon's pytest runner."""
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

import pytest

@pytest.mark.parametrize('case,domain', [('normal',110),('normal',111),('normal',112),
                                         ('blocked',113),('cancel',114)])
def test_registered_launch(case, domain):
    if os.environ.get('CH16_ISOLATED_DDS') != '1':
        pytest.fail('Explicit isolated test environment required; no default-domain launch')
    root = Path(os.environ['CH16_REPO_ROOT']).resolve()
    folder = Path(os.environ['CH16_G01_EVIDENCE_ROOT']) / uuid4().hex
    proc = subprocess.run([sys.executable, str(root / 'Ch16/scripts/experiment_runner.py'),
                           '--case',case,'--domain',str(domain),'--run-dir',str(folder)],
                          check=False)
    assert proc.returncode == 0, f'G01 run {folder.name} failed: {proc.returncode}'
