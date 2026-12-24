"""Writes docs/config.js (browser edition) from navy/config.py:  python tools/build_web.py
The browser edition has its own bigger team; everything else is shared."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from navy import config as C, mailer, team  # noqa: E402

T = C.TEAM
TEAM = {k: dict(v, job=k) for k, v in T.items()}
for key, job, title in [("researcher2", "researcher", "Market scout"), ("sales2", "sales", "Sales executive"), ("sales3", "sales", "Sales executive"),
                        ("writer2", "writer", "Copywriter"), ("designer2", "designer", "Art director"), ("developer2", "developer", "Front-end developer"),
                        ("qa2", "qa", "Quality analyst")]:
    TEAM[key] = dict(T[job], job=job, title=title)
TEAM["care"] = dict(title="Client care", duty="Prepares the next message for companies that said yes", job="care")
POINTS = {k: dict(v) for k, v in C.POINTS.items()}
POINTS["won"] = dict(POINTS["won"], who=dict(POINTS["won"]["who"], care=50))
# the first sixteen follow the order of TEAM; new people are hired from the rest
WOMEN = ["Mira", "Nora", "Iris", "Alma", "Luna", "Tara", "Vera", "Dina", "Elif", "Salma", "Priya", "Noor", "Hana", "Maya", "Clara", "Yuna", "Aya", "Ines", "Zoe", "Leila"]
NAMES = ["Atlas", "Mira", "Leo", "Nora", "Iris", "Theo", "Omar", "Alma", "Kenji", "Luna", "Tariq", "Hugo", "Idris", "Tara", "Vera", "Dina",
         "Elif", "Marco", "Salma", "Jonas", "Priya", "Sami", "Noor", "Felix", "Hana", "Bruno", "Maya", "Ravi", "Clara", "Milo", "Yuna", "Zaid", "Aya", "Remy", "Ines", "Nilo", "Zoe", "Karim", "Leila", "Otto"]

keep = "MARKETS DEFAULT_MARKETS MOROCCO_SHARE MAPS AREA GENERIC SECTORS RANKS THRESHOLDS BATCH DEPOSIT".split()
data = {k: getattr(C, k) for k in keep} | {"TEAM": TEAM, "NAMES": NAMES, "WOMEN": WOMEN, "POINTS": POINTS, "CHEER": team.CHEER, "FOOT": mailer.FOOT}
(ROOT / "docs" / "config.js").write_text("// Made by tools/build_web.py from navy/config.py\nwindow.NAVY_CONFIG = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
print("docs/config.js is up to date")
