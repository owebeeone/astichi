"""Record actual checkpoint checks with sanitized logs and append-only evidence."""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import time


root = Path.cwd()
evidence = Path(__file__).parent
label, phase = sys.argv[1:3]
command = sys.argv[3:]
if (evidence / f"{label}.log").exists():
    raise SystemExit("evidence labels must be unique")
env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH="src")
started = datetime.datetime.now(datetime.timezone.utc).isoformat()
clock = time.monotonic()
result = subprocess.run(command, env=env, text=True, capture_output=True)
elapsed = time.monotonic() - clock


def sanitize(text: str) -> str:
    text = text.replace(str(root), "REPO_ROOT").replace(str(Path.home()), "USER_HOME").replace(tempfile.gettempdir(), "TEMP_ROOT")
    text = re.sub(r'hostname="[^"]*"', 'hostname="sanitized-host"', text)
    return re.sub(r'/(?:Users|Volumes|private|var|tmp|home|root|opt)/[^\s"<>)]*', 'EXTERNAL_PATH', text)


log = evidence / f"{label}.log"
log.write_text(sanitize(result.stdout + result.stderr))
artifacts = [log]
for argument in command:
    if argument.startswith("--junitxml="):
        junit = Path(argument.removeprefix("--junitxml="))
        if junit.exists():
            junit.write_text(sanitize(junit.read_text()))
            artifacts.append(junit)
record = {
    "increment": "P1.1", "phase": phase, "started_utc": started,
    "command": command, "runtime": sys.version, "elapsed_seconds": elapsed,
    "exit_code": result.returncode,
    "artifacts": {str(p.resolve().relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in artifacts},
}
with (evidence / "increments.jsonl").open("a") as stream:
    stream.write(json.dumps(record, sort_keys=True) + "\n")
print(log.read_text()[-6000:])
raise SystemExit(result.returncode)
