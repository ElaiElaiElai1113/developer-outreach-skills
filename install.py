"""Install into a chosen workspace. Never overwrite another skill."""
from pathlib import Path
import argparse
import shutil


def install(workspace: Path) -> int:
    source = Path(__file__).resolve().parent / "skills"
    dest = workspace.resolve() / ".agents" / "skills"
    directories = sorted(x for x in source.iterdir() if (x / "SKILL.md").is_file())
    conflicts = [x.name for x in directories if (dest / x.name).exists()]
    if conflicts:
        raise SystemExit("Already present. Compare before updating: " + ", ".join(conflicts))
    for skill in directories:
        shutil.copytree(skill, dest / skill.name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return len(directories)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    print("Installed", install(parser.parse_args().workspace), "skills")
