import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_copias_da_skill_iguais_a_fonte():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "sync_skill.py"), "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
