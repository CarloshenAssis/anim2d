"""Copia skills/ (fonte única) para .claude/skills/ e .agents/skills/.

Uso: python scripts/sync_skill.py          # sincroniza
     python scripts/sync_skill.py --check  # só verifica (falha se divergir)
"""
import filecmp
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "skills"
TARGETS = [ROOT / ".claude" / "skills", ROOT / ".agents" / "skills"]


def differs(a, b):
    cmp = filecmp.dircmp(a, b)
    if cmp.left_only or cmp.right_only or cmp.diff_files or cmp.funny_files:
        return True
    return any(differs(a / d, b / d) for d in cmp.common_dirs)


def main():
    check = "--check" in sys.argv
    bad = []
    for target in TARGETS:
        if target.exists() and not differs(SOURCE, target):
            continue
        if check:
            bad.append(target.relative_to(ROOT))
            continue
        shutil.rmtree(target, ignore_errors=True)
        shutil.copytree(SOURCE, target)
        print(f"sincronizado: {target.relative_to(ROOT)}")
    if bad:
        sys.exit("fora de sincronia: " + ", ".join(map(str, bad)) + " (rode python scripts/sync_skill.py)")


if __name__ == "__main__":
    main()
