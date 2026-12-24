"""Builds a client website draft from checked texts, plus a brief for a final version with Claude."""
import json
import re
from html import escape as e

from . import config as C, db

HEX = re.compile(r"^#[0-9a-f]{6}$", re.I)
LANG = {"English": "en", "French": "fr", "Spanish": "es", "Portuguese": "pt", "Japanese": "ja", "Korean": "ko"}


def _dark(h):
    """Darkens a colour until white text on it is readable."""
    c = [int(h[i:i + 2], 16) for i in (1, 3, 5)]

    def lum():
        v = [x / 255 for x in c]
        v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    while 1.05 / (lum() + .05) < 5:
        c = [int(x * .9) for x in c]
    return "#%02x%02x%02x" % tuple(c)


def look(d):
    main, soft = str(d.get("main", "")), str(d.get("background", ""))
    main = _dark(main) if HEX.match(main) else "#1f4d46"
    if not HEX.match(soft) or min(int(soft[i:i + 2], 16) for i in (1, 3, 5)) < 215:
        soft = "#f4f7f6"
    return dict(main=main, soft=soft, font="Georgia, 'Times New Roman', serif" if d.get("style") == "classic" else "'Segoe UI', system-ui, sans-serif",
                radius="2px" if d.get("style") == "classic" else "14px")


def page(lead, copy, d):
    s = [x for x in copy.get("sections", []) if isinstance(x, dict) and x.get("title") and x.get("text")][:5]
    tel = re.sub(r"[^\d+]", "", lead["phone"] or "")
    cta = e(str(copy.get("button") or "Contact"))
    act = f'<a class="b" href="tel:{tel}">{cta}</a>' if tel else f'<a class="b" href="mailto:{e(lead["email"])}">{cta}</a>'
    nav = "".join(f'<a href="#s{i}">{e(str(x["title"]))}</a>' for i, x in enumerate(s))
    body = "".join(f'<section id="s{i}"><div><h2>{e(str(x["title"]))}</h2><p>{e(str(x["text"]))}</p></div></section>' for i, x in enumerate(s))
    contact = " &middot; ".join(x for x in (e(lead["city"]), e(lead["phone"] or ""), e(lead["email"])) if x)
    return f"""<!DOCTYPE html>
<html lang="{LANG.get(lead['language'], 'en')}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(lead['name'])} - {e(lead['city'])}</title><meta name="description" content="{e(str(copy.get('description', '')))}">
<style>*{{box-sizing:border-box}}html{{scroll-behavior:smooth}}body{{margin:0;font:18px/1.65 {d['font']};color:#1c2422;background:#fff}}
header{{background:{d['main']};color:#fff;padding:22px max(5vw,18px) clamp(56px,11vw,130px)}}nav{{display:flex;flex-wrap:wrap;gap:8px 24px;align-items:center}}
nav b{{font-size:21px;margin-right:auto}}nav a{{color:#fff;text-decoration:none;font-size:16px;padding:8px 0}}h1{{font-size:clamp(36px,7vw,74px);line-height:1.05;max-width:14ch;margin:clamp(48px,9vw,110px) 0 18px}}
header p{{max-width:52ch;margin:0 0 30px}}.b{{display:inline-block;background:#fff;color:{d['main']};padding:14px 28px;border-radius:{d['radius']};text-decoration:none;font-weight:600}}
section{{padding:clamp(40px,7vw,88px) max(5vw,18px)}}section:nth-of-type(even){{background:{d['soft']}}}section div{{max-width:1080px;margin:auto;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:12px 48px}}
h2{{font-size:clamp(26px,4vw,40px);line-height:1.15;margin:0;color:{d['main']}}}section p{{margin:0;max-width:60ch;white-space:pre-line}}footer{{background:{d['main']};color:#fff;padding:36px max(5vw,18px)}}</style></head>
<body><header><nav><b>{e(lead['name'])}</b>{nav}</nav><h1>{e(str(copy.get('headline', lead['name'])))}</h1><p>{e(str(copy.get('intro', '')))}</p>{act}</header>
<main>{body}</main><footer><strong>{e(lead['name'])}</strong><br>{contact}</footer></body></html>"""


def brief(lead, copy, d, price):
    need = "\n".join(f"- {x}" for x in copy.get("ask_client", [])) or "- Photos, opening hours, exact services and prices"
    return f"""# Website brief: {lead['name']}

Build the final website for this paying client. Improve on `draft/index.html` in this folder and save the result as `final/index.html`.

## Facts (use only these, invent nothing)
- Business: {lead['name']} ({C.SECTORS[lead['sector']]['name']})
- City: {lead['city']}, {C.MARKETS[lead['market']]['name']}
- Phone: {lead['phone'] or 'to confirm'}
- Email: {lead['email']}
- Current website: {lead['website'] or 'none listed'}
- Language of the site: {lead['language']}

## Still to ask the client
{need}

## Look
- Main colour {d['main']}, soft background {d['soft']}, font {d['font']}

## Approved texts
```json
{json.dumps(copy, ensure_ascii=False, indent=2)}
```

## Rules
- One responsible page, fast, readable on a 360px phone, visible keyboard focus.
- No invented reviews, awards, numbers, prices or opening hours.
- Clear call and email buttons. Page title and description for search engines.
""".replace("One responsible page", "One responsive page")


def check(html, lead):
    out = []
    if e(lead["name"]) not in html:
        out.append("The business name is missing from the website")
    if re.search(r"lorem ipsum|\[[^\]]{2,40}\]|TODO|XXX", html, re.I):
        out.append("Placeholder text was left in the website")
    if html.count("<section") < 2:
        out.append("The website has fewer than two sections")
    if 'name="description" content=""' in html:
        out.append("The search description of the website is empty")
    return out


def invoice(pid, kind, amount, lead, number):
    label = dict(deposit="Website design: deposit (50%)", balance="Website design: balance", monthly="Monthly website care")[kind]
    link = C.env("PAYPAL_LINK")
    pay = f'<p>PayPal: <a href="{e(link)}">{e(link)}</a></p>' if link.startswith("https://") else ""
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{number}</title><style>body{{font:16px/1.6 'Segoe UI',sans-serif;max-width:720px;margin:48px auto;padding:0 20px;color:#10213f}}
h1{{font-size:34px;margin:0}}table{{width:100%;border-collapse:collapse;margin:32px 0}}td,th{{text-align:left;padding:12px 0;border-bottom:1px solid #ccd5e2}}td:last-child,th:last-child{{text-align:right}}</style></head><body>
<h1>NAVY</h1><p>{e(C.env('FOUNDER_NAME', 'Hind'))}, founder<br>{e(C.env('BUSINESS_ADDRESS'))}<br>{e(C.env('GMAIL_ADDRESS'))}</p>
<h2>{number}</h2><p>Date: {db.now()[:10]}<br>Client: {e(lead['name'])}, {e(lead['city'])}, {C.MARKETS[lead['market']]['name']}</p>
<table><tr><th>Service</th><th>Amount</th></tr><tr><td>{label}</td><td>${amount:,}</td></tr><tr><th>Total</th><th>${amount:,}</th></tr></table>{pay}</body></html>"""
    f = folder(pid, lead) / f"{number}.html"
    f.write_text(html, encoding="utf-8")
    return f.name


def folder(pid, lead):
    slug = re.sub(r"[^a-z0-9]+", "-", lead["name"].lower()).strip("-")[:40] or "client"
    p = C.CLIENTS / f"{pid:03d}-{slug}"
    (p / "draft").mkdir(parents=True, exist_ok=True)
    (p / "final").mkdir(exist_ok=True)
    return p
