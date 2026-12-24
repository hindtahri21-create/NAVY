"""Builds the browser edition in docs/ from the same settings and dashboard:  python tools/build_web.py"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from navy import config as C, mailer, team  # noqa: E402

keep = "MARKETS DEFAULT_MARKETS MOROCCO_SHARE SECTORS RANKS THRESHOLDS BATCH TEAM NAMES POINTS DEPOSIT".split()
data = {k: getattr(C, k) for k in keep} | {"CHEER": team.CHEER, "FOOT": mailer.FOOT}
(ROOT / "docs" / "config.js").write_text("// Made by tools/build_web.py from navy/config.py\nwindow.NAVY_CONFIG = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
for f in ("app.js", "app.css", "logo.svg"):
    shutil.copy(ROOT / "static" / f, ROOT / "docs" / f)
print("docs/ is up to date")
