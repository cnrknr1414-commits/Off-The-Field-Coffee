#!/usr/bin/env python3
"""Henuz etiketlenmemis stok klipleri "release<TAB>dosya" olarak listeler."""
import json, os, re, subprocess, sys
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "scripts"))
from tag_broll import VERSION
repo = os.environ["GITHUB_REPOSITORY"]
try:
    tags = json.load(open(os.path.join(BASE, "assets", "broll_tags.json"), encoding="utf-8"))
except (OSError, ValueError):
    tags = {}
out = subprocess.run(["gh", "api", "--paginate", f"repos/{repo}/releases?per_page=100",
                      "--jq", ".[]|select(.draft|not)|[.tag_name,.id]|@tsv"],
                     capture_output=True, text=True, check=True).stdout
for line in out.splitlines():
    tag, rid = line.split("\t")
    if not re.fullmatch(r"broll\d*|oyuncu-.+", tag):
        continue
    names = subprocess.run(["gh", "api", "--paginate", f"repos/{repo}/releases/{rid}/assets?per_page=100",
                            "--jq", '.[]|select(.state=="uploaded")|.name'],
                           capture_output=True, text=True, check=True).stdout
    for n in names.splitlines():
        if n.lower().endswith((".mp4", ".mov", ".mkv", ".webm", ".m4v")) and \
                tags.get(n, {}).get("v") != VERSION:
            print(f"{tag}\t{n}")
