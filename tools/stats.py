#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
يسحب أرقام عدّاد النقرات من Cloudflare Worker ويكتب stats.json.
    STATS_TOKEN=... python3 tools/stats.py https://<worker>.workers.dev
لا يكتب أي معطى شخصي: عدّادات فقط.
"""
import json
import os
import sys
import urllib.request
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: stats.py <worker-base-url>")
    base = sys.argv[1].rstrip("/")
    token = os.environ.get("STATS_TOKEN", "")
    if not token:
        sys.exit("STATS_TOKEN غير مضبوط")
    req = urllib.request.Request(base + "/stats?token=" + token, headers={"accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode("utf-8"))
    per = defaultdict(lambda: defaultdict(int))
    for row in data.get("rows", []):
        per[row["b"]][row["t"]] += int(row["n"])
    out = {"generated": date.today().isoformat(),
           "items": {b: {t: per[b][t] for t in ("call", "wa", "map") if per[b][t]} for b in per}}
    (ROOT / "stats.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("stats.json: %d نشاطا" % len(out["items"]))


if __name__ == "__main__":
    main()
