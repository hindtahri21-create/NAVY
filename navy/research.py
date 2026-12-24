"""Finds real businesses in OpenStreetMap (open data) and checks their website with code, not AI."""
import ipaddress
import json
import random
import re
import socket
import time
from urllib.parse import urljoin, urlparse

import requests

from . import config as C, db

UA = {"User-Agent": "NAVY-office/1.0 (small business research)"}
FREEMAIL = {"gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "live.com", "icloud.com", "orange.fr", "wanadoo.fr",
            "free.fr", "sfr.fr", "laposte.net", "yahoo.fr", "hotmail.fr", "aol.com", "btinternet.com", "yahoo.co.in", "rediffmail.com"}
EMAIL = re.compile(r"^[^@\s,;<>]+@[^@\s,;<>]+\.[a-z]{2,}$", re.I)


def pick_market():
    """10% Morocco, 90% shared by the other active markets."""
    active = [m for m in db.get("markets", C.DEFAULT_MARKETS) if m in C.MARKETS]
    others = [m for m in active if m != "ma"]
    if "ma" in active and (not others or random.random() < C.MOROCCO_SHARE):
        return "ma"
    if not others:
        return None
    return min(others, key=lambda m: (db.val("select count(*) from leads where market=?", m), random.random()))


def pick_sector():
    return min(C.SECTORS, key=lambda s: (db.val("select count(*) from leads where sector=?", s), random.random()))


def _public(url):
    u = urlparse(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        return False
    try:
        return all(ipaddress.ip_address(a[4][0]).is_global for a in socket.getaddrinfo(u.hostname, None))
    except (OSError, ValueError):
        return False


def audit(website):
    """Facts that sales may use. Empty list = nothing wrong found."""
    if not website:
        return ["No website is listed on the business's public OpenStreetMap entry"]
    url = website if website.startswith("http") else "http://" + website
    try:
        t = time.time()
        for _ in range(5):
            if not _public(url):
                return None
            r = requests.get(url, headers=UA, timeout=15, allow_redirects=False, stream=True)
            if r.is_redirect:
                url = urljoin(url, r.headers["Location"])
                continue
            break
        body = r.raw.read(600_000, decode_content=True)
        secs = time.time() - t
    except requests.RequestException:
        return None  # could be our connection: claim nothing
    except Exception:
        return None
    if r.status_code in (404, 410):
        return [f"The website address on the public listing answers with error {r.status_code}"]
    if r.status_code != 200:
        return None
    html = body.decode(r.encoding or "utf-8", "replace").lower()
    out = []
    if urlparse(url).scheme != "https":
        out.append("The website opens without a secure https connection")
    if 'name="viewport"' not in html and "name='viewport'" not in html and "name=viewport" not in html:
        out.append("The website has no mobile viewport setting, so phones may show it very small")
    if not re.search(r"<title[^>]*>\s*\S", html):
        out.append("The home page has no title for search engines")
    if "description" not in html:
        out.append("The home page has no description for search engines")
    if secs > 6:
        out.append(f"The home page took about {secs:.0f} seconds to answer in one test")
    return out


def overpass(sector, market, city):
    f, m = C.SECTORS[sector]["osm"], C.MARKETS[market]
    (lat, lon), a = m["cities"][city], C.AREA
    q = f"[out:json][timeout:40][bbox:{lat - a:.3f},{lon - a:.3f},{lat + a:.3f},{lon + a:.3f}];(" + "".join(f'nwr["{k}"]["name"]{f};' for k in ("email", "contact:email")) + ");out tags 400;"
    for url in C.MAPS:
        try:
            r = requests.post(url.format(map=m["map"]), data={"data": q}, headers=UA, timeout=60)
            r.raise_for_status()
            v = r.json()
            if not v.get("remark"):
                return v.get("elements", [])
        except (requests.RequestException, ValueError):
            pass
        time.sleep(2)
    raise requests.ConnectionError("no map server answered")


def find(limit, progress=lambda s: None):
    """Adds up to `limit` new companies. Returns (added, message)."""
    market = pick_market()
    if not market:
        return 0, "No market is switched on"
    m, sector = C.MARKETS[market], pick_sector()
    city = random.choice(list(m["cities"]))
    progress(f"Looking for {C.SECTORS[sector]['name'].lower()} in {city}, {m['name']}")
    try:
        items = overpass(sector, market, city)
    except (requests.RequestException, ValueError):
        return 0, "The business map did not answer. Next try at the next shift."
    random.shuffle(items)
    added = checked = 0
    for it in items:
        if added >= limit or checked >= limit * 5:
            break
        t = it.get("tags", {})
        ref = f"{it.get('type')}/{it.get('id')}"
        email = (t.get("email") or t.get("contact:email") or "").split(";")[0].strip().lower()
        if t.get("brand") or not EMAIL.match(email):
            continue
        if db.val("select 1 from leads where ref=? or email=?", ref, email) or db.val("select 1 from optouts where email=?", email):
            continue
        if m.get("corp_only") and email.split("@")[1] in FREEMAIL:
            continue
        if m.get("generic") and not re.match(C.GENERIC, email):
            continue
        checked += 1
        site = (t.get("website") or t.get("contact:website") or t.get("url") or "").strip()
        progress(f"Checking the website of {t['name'][:60]}")
        issues = audit(site)
        if not issues:
            continue
        db.run("insert or ignore into leads(ref,name,sector,market,city,email,phone,website,issues,language,status,found_at) values(?,?,?,?,?,?,?,?,?,?,?,?)",
               ref, t["name"][:120], sector, market, city, email, (t.get("phone") or t.get("contact:phone") or "")[:60], site[:300],
               json.dumps(issues), m["lang"], "found", db.now())
        added += 1
    return added, f"Found {added} new {'company' if added == 1 else 'companies'} in {city}"
