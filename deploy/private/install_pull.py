"""Pin the encrypted mirror client outside the development checkout for macOS launchd."""
from pathlib import Path
import os
import plistlib
import shutil
import subprocess
import tempfile

LABEL = "com.word-dance.vault-pull"
HOME = Path.home()
PRIVATE = HOME / ".config/word-dance"
PLIST = HOME / "Library/LaunchAgents" / (LABEL + ".plist")
PROGRAM = PRIVATE / "pull.py"


def main():
    os.umask(0o077)
    if not (PRIVATE / "production.json").is_file() or not (PRIVATE / "recovery.key").is_file():
        raise SystemExit("Set up the private recovery directory first.")
    if PRIVATE.is_symlink() or PRIVATE.stat().st_mode & 0o077 or PLIST.is_symlink() or PROGRAM.is_symlink():
        raise SystemExit("Require private configuration files")
    python = shutil.which("python3.12")
    if not python or "/.venv/" in python:
        raise SystemExit("Use a standalone installation of Python 3.12.")
    config = {
        "Label": LABEL, "ProgramArguments": [python, "-IB", str(PROGRAM)],
        "WorkingDirectory": str(PRIVATE), "ProcessType": "Background",
        "StartCalendarInterval": [{"Hour": hour, "Minute": 25} for hour in (6, 12, 20)],
        "StandardOutPath": str(PRIVATE / "mirror.log"), "StandardErrorPath": str(PRIVATE / "mirror.log"),
        "Umask": 0o077,
    }
    if PLIST.exists() and plistlib.loads(PLIST.read_bytes()) != config:
        raise SystemExit("Existing launchd configuration differs; review it before replacement.")
    with tempfile.TemporaryDirectory(dir=PRIVATE) as work:
        script = Path(work) / "pull.py"
        shutil.copyfile(Path(__file__).with_name("pull.py"), script)
        os.replace(script, PROGRAM)
    if not PLIST.exists():
        with PLIST.open("xb") as file:
            plistlib.dump(config, file)
    domain = "gui/" + str(os.getuid())
    if subprocess.run(["launchctl", "print", domain + "/" + LABEL],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        subprocess.run(["launchctl", "bootstrap", domain, PLIST], check=True)
    print("Registered", LABEL)


if __name__ == "__main__":
    main()
