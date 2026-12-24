"""One shift of the company: every agent does the next real task on the list."""
import difflib
import json
import re
import threading

from . import config as C, db, llm, research, site, team

running = threading.Event()
stop = threading.Event()
BANNED = re.compile(r"guarantee\w*|garanti\w*|garantiz\w*|100 ?%|#1\b|number one|double your|triple your|\[[^\]]{2,40}\]", re.I)


def facts(lead):
    # the email address and phone never go to the AI provider
    return json.dumps(dict(business=lead["name"], sector=C.SECTORS[lead["sector"]]["name"], city=lead["city"],
                           country=C.MARKETS[lead["market"]]["name"], checked_facts=json.loads(lead["issues"])), ensure_ascii=False)


def price_step(lead, ask):
    m = C.MARKETS[lead["market"]]
    db.say("ceo", f"Setting the price for {lead['name']}")
    r = ask("price", lead, team.persona("ceo") + f"""
Choose the price of a small one-page website and of monthly care (hosting follow-up, small text changes) for this business.
Facts: {facts(lead)}
Limits in USD: website {m['price'][0]} to {m['price'][1]}, monthly {m['monthly'][0]} to {m['monthly'][1]}. Be fair for the country and the size of the business.
Answer in JSON: {{"price": integer, "monthly": integer}}""")

    def num(k, lo, hi):
        try:
            return max(lo, min(hi, int(float(r.get(k)))))
        except (TypeError, ValueError):
            return (lo + hi) // 2
    db.run("update leads set price=?, monthly=?, status='priced' where id=?", round(num("price", *m["price"]) / 10) * 10, num("monthly", *m["monthly"]), lead["id"])


def check_email(lead, subject, body, similar=True):
    """Checks made by code. Returns (kind, problem) or None."""
    if not 20 <= len(body.split()) <= 190 and lead["language"] not in ("Japanese",):
        return "error", "The email was too short or too long"
    if not 3 <= len(subject) <= 90:
        return "error", "The email subject had a bad length"
    if lead["name"].lower() not in (subject + body).lower():
        return "error", "The company name was missing from the email"
    if not re.search(rf"\$\s?{lead['price']}\b", body.replace(",", "")) or not re.search(rf"\$\s?{lead['monthly']}\b", body.replace(",", "")):
        return "error", "The prices in the email were not the CEO's prices"
    if BANNED.search(subject + " " + body):
        return "error", "The email had a guarantee, an exaggeration or a placeholder"
    if re.search(r"https?://|www\.", body):
        return "error", "The email had a link that nobody checked"
    if similar:
        for o in db.rows("select name,body from leads where id<>? and language=? and body is not null order by id desc limit 25", lead["id"], lead["language"]):
            if difflib.SequenceMatcher(None, body.replace(lead["name"], ""), o["body"].replace(o["name"], ""), autojunk=False).ratio() > .92:
                return "spam", "The email was a copy of another company's email"
    return None


def email_step(lead, ask, demo=False):
    fix = ""
    for attempt in range(2):
        db.say("sales", f"Writing to {lead['name']} in {lead['language']}" if not attempt else f"Correcting the email for {lead['name']}")
        r = ask("email", lead, team.persona("sales") + f"""
Write a short first email in {lead['language']} from NAVY to this business. 70 to 130 words, polite, plain text, no links, no signature (it is added later).
Facts you may use, and nothing else: {facts(lead)}
If a fact says no website is listed on OpenStreetMap, say exactly that; do not claim that they have no website.
Say in one sentence how a clearer website could help this kind of business, without promising results.
Offer: a new website for ${lead['price']} and optional monthly care for ${lead['monthly']} per month. Write the amounts exactly like that, in USD.
End with one simple question they can answer by reply. {fix}
Answer in JSON: {{"subject": text, "body": text with line breaks, "english_summary": one English sentence for the founder}}""")
        subject, body = " ".join(str(r.get("subject", "")).split()), str(r.get("body", "")).strip()
        db.say("qa", f"Checking the email for {lead['name']}")
        bad = check_email(lead, subject, body, not demo)
        if not bad:
            q = ask("check", lead, team.persona("qa") + f"""
Compare this email with the facts. Refuse it only for a real problem: a claim about the business that is not in the facts, a false promise, rude tone, or a wrong language ({lead['language']} expected).
Facts: {facts(lead)}
Price ${lead['price']}, monthly ${lead['monthly']} (both correct).
Email subject: {subject}
Email: {body}
Answer in JSON: {{"ok": true or false, "invented": true or false, "problem": short English sentence or ""}}""")
            if q.get("ok") is not True:
                bad = ("spam" if q.get("invented") is True else "error"), str(q.get("problem") or "Quality control refused the email")[:160]
        if not bad:
            break
        team.award(bad[0], bad[1], "sales")
        db.rest("qa", f"Refused: {bad[1]}")
        fix = f"Your last version was refused: {bad[1]}. Correct it."
    else:
        db.run("update leads set status='rejected', note=? where id=?", bad[1], lead["id"])
        return
    db.rest("qa", f"Email for {lead['name']} is correct")
    db.say("ceo", f"Approving the offer for {lead['name']}")
    db.run("update leads set subject=?, body=?, summary=?, status='ready', note='' where id=?", subject, body, str(r.get("english_summary", ""))[:300], lead["id"])


def build_step(p, ask):
    lead = db.one("select * from leads where id=?", p["lead_id"])
    db.say("writer", f"Writing the website texts for {lead['name']}")
    copy = ask("copy", lead, team.persona("writer") + f"""
Write the texts of a one-page website in {lead['language']} for this client.
Facts: {facts(lead)}
Never invent years, awards, reviews, prices, dishes, staff names or opening hours. Write about what this kind of business offers in general terms, and list what must be asked.
Answer in JSON: {{"headline": max 8 words, "intro": 1-2 sentences, "description": max 150 characters for search engines, "button": 1-3 words, "sections": [3 to 4 objects {{"title": text, "text": 2-4 sentences}}], "ask_client": [4 to 6 short questions in English]}}""")
    db.rest("writer", f"Texts for {lead['name']} are done")
    db.say("designer", f"Choosing the look for {lead['name']}")
    d = site.look(ask("look", lead, team.persona("designer") + f"""
Choose a look that fits this business. Facts: {facts(lead)}
Answer in JSON: {{"style": "modern" or "classic", "main": dark or strong hex colour, "background": very light hex colour}}"""))
    db.rest("designer", f"Look for {lead['name']} is ready")
    db.say("developer", f"Building the website of {lead['name']}")
    if not isinstance(copy.get("sections"), list):
        copy["sections"] = []
    if not isinstance(copy.get("ask_client"), list):
        copy["ask_client"] = []
    html = site.page(lead, copy, d)
    f = site.folder(p["id"], lead)
    (f / "draft" / "index.html").write_text(html, encoding="utf-8")
    (f / "CLAUDE_BRIEF.md").write_text(site.brief(lead, copy, d, p["price"]), encoding="utf-8")
    db.rest("developer", f"Draft for {lead['name']} is built")
    db.say("qa", f"Checking the website of {lead['name']}")
    bad = site.check(html, lead)
    if bad:
        for b in bad:
            team.award("error", b, "writer")
        db.run("update projects set note=? where id=?", "Next shift will redo it: " + "; ".join(bad), p["id"])
        db.rest("qa", f"Website of {lead['name']} goes back")
    else:
        db.run("update projects set status='review', folder=?, note='' where id=?", f.name, p["id"])
        db.rest("qa", f"Draft for {lead['name']} passed the checks")


def shift(ask, finder, demo=False):
    if running.is_set():
        return
    running.set()
    stop.clear()
    msg = "Shift finished"
    try:
        db.say("ceo", "Planning the shift")
        for p in db.rows("select * from projects where status='building'"):
            if stop.is_set():
                break
            build_step(p, ask)
        waiting = db.val("select count(*) from leads where status in ('found','priced')")
        room = team.batch("researcher") - waiting
        if room > 0 and not stop.is_set():
            db.say("researcher", "Opening the business map")
            _, text = finder(room, lambda s: db.say("researcher", s))
            db.rest("researcher", text)
        for lead in db.rows("select * from leads where status in ('found','priced') order by id limit ?", team.batch("sales")):
            if stop.is_set():
                break
            if lead["status"] == "found":
                price_step(lead, ask)
                lead = db.one("select * from leads where id=?", lead["id"])
            email_step(lead, ask, demo)
        db.say("accountant", "Checking the payments")
        db.rest("accountant", "Accounts are up to date")
        if stop.is_set():
            msg = "Shift stopped by the founder"
    except llm.AIStop as ex:
        msg = str(ex)
    except Exception as ex:
        msg = f"The shift stopped because of a problem ({type(ex).__name__}). Start it again."
        import traceback
        traceback.print_exc()
    finally:
        db.run("update staff set busy=0, status='Ready for the next task' where busy=1")
        db.put("last_shift", dict(at=db.now(), text=msg))
        db.say("ceo", msg, 0)
        running.clear()
