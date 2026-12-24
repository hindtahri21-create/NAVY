"""Gmail: sends approved emails one by one, reads answers, respects opt-outs."""
import email
import email.policy
import imaplib
import re
import smtplib
import time
from datetime import date, timedelta
from email.message import EmailMessage
from email.utils import make_msgid, parseaddr

from . import config as C, db

GAP = 75  # seconds between two emails
FOOT = {
    "English": "NAVY is a small web studio. Our work is made with AI and approved by the founder. Your address comes from your public OpenStreetMap listing. Reply STOP and we will not write again. Privacy: https://hindtahri21-create.github.io/NAVY/docs/privacy.html",
    "French": "NAVY est un petit studio web. Notre travail est réalisé avec l'IA et approuvé par la fondatrice. Votre adresse vient de votre fiche publique OpenStreetMap. Répondez STOP et nous ne vous écrirons plus. Confidentialité : https://hindtahri21-create.github.io/NAVY/docs/privacy.html",
    "Spanish": "NAVY es un pequeño estudio web. Nuestro trabajo se realiza con IA y lo aprueba la fundadora. Su dirección procede de su ficha pública de OpenStreetMap. Responda STOP y no volveremos a escribirle. Privacidad: https://hindtahri21-create.github.io/NAVY/docs/privacy.html",
    "Portuguese": "A NAVY é um pequeno estúdio web. Nosso trabalho é feito com IA e aprovado pela fundadora. Seu endereço vem do seu registro público no OpenStreetMap. Responda STOP e não escreveremos novamente. Privacidade: https://hindtahri21-create.github.io/NAVY/docs/privacy.html",
}
STOP = re.compile(r"\b(stop|unsubscribe|remove me|do not (?:contact|email|write)|don't (?:contact|email|write)|not interested|désabonn\w*|desinscri\w*|ne plus m|baja|no me escrib\w*|descadastr\w*|remover)\b", re.I)
QUOTE = re.compile(r"^\s*>|^.{0,200}(wrote|a écrit|escribió|escreveu)\s*:\s*$|^-{2,}\s*original|^from:\s", re.I | re.M)


def footer(lang):
    text = FOOT.get(lang, FOOT["English"])
    return f"{C.env('FOUNDER_NAME', 'Hind')}, founder of NAVY\n{C.env('BUSINESS_ADDRESS', '[your postal address from .env]')}\n\n{text}"


def missing():
    out = [n for n in ("GMAIL_ADDRESS", "GMAIL_APP_PASSWORD", "BUSINESS_ADDRESS") if not C.env(n)]
    return "Add to the .env file: " + ", ".join(out) if out else None


def tested():
    return db.get("mail_ok") == C.env("GMAIL_ADDRESS") and bool(C.env("GMAIL_ADDRESS"))


def sent_today():
    return db.val("select count(*) from leads where sent_at like ? and msgid is not null", date.today().isoformat() + "%")


def cap():
    return min(25, C.env_int("EMAILS_PER_DAY", 10))


def market_open(m):
    return C.MARKETS[m]["mail"] == "open" or m in db.get("rules_ok", [])


def blocked(lead):
    """The reason this email cannot be sent, or None."""
    if db.val("select 1 from optouts where email=?", lead["email"]):
        return "This company asked not to be contacted."
    if not market_open(lead["market"]):
        return f"Check the email rules of {C.MARKETS[lead['market']]['name']} first (Markets page)."
    return missing() or (None if tested() else "Send yourself the test email first (Settings page).")


def _send(to, subject, body):
    m = EmailMessage()
    m["From"] = f"{C.env('FOUNDER_NAME', 'Hind')} at NAVY <{C.env('GMAIL_ADDRESS')}>"
    m["To"], m["Subject"] = to, " ".join(subject.split())
    m["Message-ID"] = make_msgid(domain="navy.studio.local")
    m["List-Unsubscribe"] = f"<mailto:{C.env('GMAIL_ADDRESS')}?subject=STOP>"
    m.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=40) as s:
        s.login(C.env("GMAIL_ADDRESS"), C.env("GMAIL_APP_PASSWORD").replace(" ", ""))
        s.send_message(m)
    return m["Message-ID"]


def explain(ex):
    if isinstance(ex, smtplib.SMTPAuthenticationError):
        return "Gmail refused the sign-in. Use an App password, not the normal password."
    return "Gmail could not send it. Check the internet connection and the address."


def test():
    why = missing()
    if why:
        return False, why
    try:
        _send(C.env("GMAIL_ADDRESS"), "NAVY test email", "It works. Your team can now send the emails you approve.\n\n" + footer("English"))
    except (OSError, smtplib.SMTPException) as ex:
        return False, explain(ex)
    db.put("mail_ok", C.env("GMAIL_ADDRESS"))
    return True, "Test email sent to your own address. Sending is unlocked."


def send_next():
    """Sends one queued email. Returns True if something was sent."""
    if missing() or not tested() or sent_today() >= cap():
        return False
    lead = db.one("select * from leads where status='queued' order by id limit 1")
    if not lead:
        return False
    why = blocked(lead)
    if why:
        db.run("update leads set status='ready', note=? where id=?", why, lead["id"])
        return False
    db.run("update leads set status='sending' where id=?", lead["id"])  # written first: never sent twice
    db.say("sales", f"Sending the email to {lead['name']}")
    try:
        mid = _send(lead["email"], lead["subject"], lead["body"] + "\n\n" + footer(lead["language"]))
    except (OSError, smtplib.SMTPException) as ex:
        db.run("update leads set status='failed', note=? where id=?", explain(ex), lead["id"])
        db.rest("sales", "An email could not be sent")
        return False
    db.run("update leads set status='sent', sent_at=?, msgid=?, note='' where id=?", db.now(), mid, lead["id"])
    db.rest("sales", f"Email sent to {lead['name']}")
    return True


def new_text(msg):
    part = msg.get_body(preferencelist=("plain", "html"))
    text = part.get_content() if part else ""
    if part and part.get_content_type() == "text/html":
        text = re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(style|script|blockquote).*?</\1>", " ", text))
    m = QUOTE.search(text)
    return (text[:m.start()] if m else text).strip()


def handle_reply(lead, subject, text):
    stop = bool(STOP.search(text) or STOP.search(re.sub(r"(?i)^re:.*", "", subject or "")))
    db.run("update leads set status=?, reply=?, reply_at=? where id=?", "optout" if stop else "replied", text[:1500], db.now(), lead["id"])
    if stop:
        db.run("insert or ignore into optouts values(?,?)", lead["email"], db.now())
    db.say("sales", f"{lead['name']} " + ("does not want emails. Removed for good." if stop else "answered! Waiting for the founder."), 0)


def read_replies():
    """Read-only: opens the inbox and looks only for companies we wrote to."""
    leads = db.rows("select * from leads where status='sent' and msgid is not null order by id desc limit 200")
    if missing() or not tested() or not leads:
        return
    with imaplib.IMAP4_SSL("imap.gmail.com", timeout=40) as box:
        box.login(C.env("GMAIL_ADDRESS"), C.env("GMAIL_APP_PASSWORD").replace(" ", ""))
        box.select("INBOX", readonly=True)
        months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
        for lead in leads:
            d = date.fromisoformat(lead["sent_at"][:10]) - timedelta(days=1)
            addr = lead["email"].replace('"', "").replace("\\", "")
            _, found = box.search(None, "SINCE", f"{d.day:02d}-{months[d.month - 1]}-{d.year}", "FROM", f'"{addr}"')
            for num in reversed(found[0].split()):
                _, data = box.fetch(num, "(BODY.PEEK[])")
                msg = email.message_from_bytes(data[0][1], policy=email.policy.default)
                if parseaddr(str(msg["From"]))[1].lower() == lead["email"]:
                    handle_reply(lead, str(msg["Subject"] or ""), new_text(msg))
                    break


def loop():
    last_read = 0
    while True:
        try:
            sent = send_next()
            if time.time() - last_read > 300:
                last_read = time.time()
                read_replies()
            time.sleep(GAP if sent else 5)
        except Exception as ex:  # keep the mail desk alive, show the problem
            db.put("mail_error", f"{type(ex).__name__}: the mail desk will try again.")
            time.sleep(60)
        else:
            if db.get("mail_error"):
                db.put("mail_error", None)
