"""Archive raw bytes externally, then append explicit sanitation hash corrections."""

from __future__ import annotations

import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil

evidence = Path(__file__).parent
archive = Path(os.environ["P1_RAW_ARCHIVE"])
archive.mkdir(parents=True, exist_ok=True)
for path in sorted((*evidence.glob("*.log"), *evidence.glob("*.xml"))):
    raw = path.read_bytes()
    text = raw.decode()
    sanitized = text.replace("<repo>", "REPO_ROOT").replace("<home>", "USER_HOME").replace("<temp>", "TEMP_ROOT")
    sanitized = re.sub(r'hostname="[^"]*"', 'hostname="sanitized-host"', sanitized)
    sanitized = re.sub(r'/(?:Users|Volumes|private|var|tmp|home|root|opt)/[^\s"<>)]*', 'EXTERNAL_PATH', sanitized)
    if sanitized == text:
        continue
    old_hash = hashlib.sha256(raw).hexdigest()
    archived_name = f"{path.name}.{old_hash}.raw"
    target = archive / archived_name
    if target.exists() and target.read_bytes() != raw:
        raise SystemExit("raw archive identity collision")
    if not target.exists():
        shutil.copyfile(path, target)
    path.write_text(sanitized)
    record = {"increment": "P1.evidence", "phase": "SANITIZATION",
        "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "artifact": str(path.relative_to(Path.cwd())), "raw_sha256": old_hash,
        "archived_raw": f"external-raw/{archived_name}",
        "sanitized_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "reason": "remove absolute paths/hostname; retain raw outside committed tree; XML-safe markers"}
    with (evidence / "increments.jsonl").open("a") as stream:
        stream.write(json.dumps(record, sort_keys=True) + "\n")
