"""Ship agents, skills and templates as data files under share/ai-setup."""

from collections import defaultdict
from pathlib import Path

from setuptools import setup

ROOT = Path(__file__).resolve().parent
COMPONENTS = ("agents", "skills", "templates")


def data_files():
    grouped = defaultdict(list)
    for component in COMPONENTS:
        for path in sorted((ROOT / component).rglob("*")):
            relative = path.relative_to(ROOT)
            if path.is_file() and not path.is_symlink() and not any(part.startswith(".") or part == "__pycache__" for part in relative.parts):
                grouped[f"share/ai-setup/{relative.parent.as_posix()}"].append(relative.as_posix())
    return sorted(grouped.items())


setup(data_files=data_files())
