#!/usr/bin/env python3
"""Print the 'text' field of each obs/tNN.json (pueblos harness)."""
import json
import sys
from pathlib import Path

for f in sorted(Path(sys.argv[1]).glob("t*.json")):
    o = json.loads(f.read_text())
    print(f.stem, (o.get("text") or "")[:80])
