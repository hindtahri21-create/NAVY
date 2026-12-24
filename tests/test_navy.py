"""python -m unittest discover tests   (no internet, no real email, no AI requests)"""
import json
import os
import sys
import tempfile
import unittest
from email.message import EmailMessage
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from navy import config as C, db, desk, llm, mailer, research, server, site, team, work

OSM = [{"type": "node", "id": i, "tags": {"name": f"Test Place {i}", "email": f"info@place{i}.example", "phone": "+1 555 0100"}} for i in range(1, 9)]
SENT = []


def fake_ai(prompt, bad=False):
    if '"monthly": integer' in prompt:
        return {"price": 999999, "monthly": "abc"}
    if "Write a short first email" in prompt:
        f = json.loads(prompt.split("nothing else: ")[1].split("\n")[0])
        import re
        a, b = re.findall(r"\$(\d+)", prompt)[:2]
        text = " ".join(f"word{hash((f['business'], i)) % 9999}" for i in range(60))
        return {"subject": "About " + f["business"], "body": f"Hello {f['business']}, {text}. A website for ${a} and care for ${b}." + (" We guarantee clients." if bad else ""), "english_summary": "ok"}
    if "Compare this email" in prompt:
        return {"ok": True, "invented": False, "problem": ""}
    if "one-page website in" in prompt:
        return {"headline": "Hi <script>", "intro": "x", "description": "d", "button": "Call", "sections": [{"title": "A", "text": "b"}, {"title": "C", "text": "d"}], "ask_client": ["Photos?"]}
    return {"style": "modern", "main": "#ffff00", "background": "#000000"}


class SMTP:
    def __init__(s, *a, **k): pass
    def __enter__(s): return s
    def __exit__(s, *a): pass
    def login(s, *a): pass
    def send_message(s, m): SENT.append(m)


class Navy(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        C.CLIENTS = Path(self.t.name) / "clients"
        db.open_db(Path(self.t.name) / "t.db")
        desk.demo = False
        SENT.clear()
        os.environ.update(GEMINI_API_KEY="k", GEMINI_DAILY_LIMIT="450", GROQ_API_KEY="", GMAIL_ADDRESS="navy@example.com", GMAIL_APP_PASSWORD="p", BUSINESS_ADDRESS="1 Test St", EMAILS_PER_DAY="2")
        db.put("markets", ["us"])
        self.p = [mock.patch.object(research, "overpass", lambda *a: list(OSM)), mock.patch.object(research, "audit", lambda w: ["No website is listed on the business's public OpenStreetMap entry"]),
                  mock.patch.object(mailer.smtplib, "SMTP_SSL", SMTP)]
        [x.start() for x in self.p]

    def tearDown(self):
        [x.stop() for x in self.p]
        db._con.close()
        self.t.cleanup()

    def shift(self, bad=False):
        work.shift(lambda k, l, p: fake_ai(p, bad), research.find)

    def test_whole_path(self):
        self.shift()
        ready = db.rows("select * from leads where status='ready'")
        self.assertEqual(len(ready), 2)
        self.assertEqual(ready[0]["price"], 1200)  # kept inside the limits
        i = ready[0]["id"]
        self.assertFalse(desk.approve(i)[0])  # locked before the test email
        self.assertTrue(mailer.test()[0])
        self.assertTrue(desk.approve(i)[0])
        self.assertTrue(mailer.send_next())
        self.assertFalse(mailer.send_next())  # nothing twice
        self.assertEqual(SENT[-1]["To"], ready[0]["email"])
        self.assertIn("1 Test St", SENT[-1].get_content())
        mailer.handle_reply(db.one("select * from leads where id=?", i), "Re: hi", "Yes please")
        self.assertTrue(desk.interested(i)[0])
        self.assertTrue(desk.deposit(i)[0])
        self.assertFalse(desk.deposit(i)[0])
        self.assertEqual(team.member("sales")["points"], 60)
        self.assertTrue(desk.undo_payment(1)[0])
        self.assertEqual(team.member("sales")["points"], 10)
        self.assertTrue(desk.deposit(i)[0])
        self.shift()
        p = db.one("select * from projects")
        self.assertEqual(p["status"], "review")
        html = (C.CLIENTS / p["folder"] / "draft" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("<script>", html)
        self.assertTrue(desk.deliver(p["id"])[0] and desk.balance(p["id"])[0] and desk.care(p["id"])[0] and desk.monthly(p["id"])[0])
        self.assertFalse(desk.monthly(p["id"])[0] or desk.balance(p["id"])[0])
        self.assertEqual(db.val("select sum(amount) from payments where kind<>'monthly'"), 1200)

    def test_bad_email_costs_points_and_fire_keeps_lessons(self):
        db.run("update staff set points=100 where role='sales'")
        self.assertTrue(team.promote("sales")[0])
        self.shift(bad=True)
        self.assertEqual(db.val("select count(*) from leads where status='ready'"), 0)
        self.assertEqual(team.member("sales")["points"], 40)
        self.assertEqual(team.advice("sales")["kind"], "fire")
        self.assertTrue(team.fire("sales")[0])
        s = team.member("sales")
        self.assertEqual((s["rank"], s["points"], len(s["lessons"])), (0, 0, 1))
        self.assertIn("guarantee", team.persona("sales"))

    def test_opt_out_and_quotes(self):
        m = EmailMessage()
        m.set_content("Sounds good, tell me more\n\nOn Mon, NAVY wrote:\n> Reply STOP and we will not write again")
        self.assertEqual(mailer.new_text(m), "Sounds good, tell me more")
        self.shift()
        l = db.one("select * from leads limit 1")
        mailer.test()
        mailer.handle_reply(l, "Re: x", "Please STOP")
        self.assertEqual(db.val("select status from leads where id=?", l["id"]), "optout")
        self.assertIn("not to be contacted", mailer.blocked(l))

    def test_daily_email_limit_and_locked_market(self):
        mailer.test()
        for _ in range(2):
            self.shift()
        for l in db.rows("select id from leads where status='ready'"):
            desk.approve(l["id"])
        n = 0
        while mailer.send_next():
            n += 1
        self.assertEqual(n, 2)
        self.assertIsNotNone(mailer.blocked(dict(email="a@b.co", market="es")))
        desk.rules("es")
        self.assertIsNone(mailer.blocked(dict(email="a@b.co", market="es")))

    def test_ai_quota(self):
        os.environ["GEMINI_DAILY_LIMIT"] = "1"
        with mock.patch.object(llm, "_call", lambda p, t: '```json\n{"a":1}\n```'):
            self.assertEqual(llm.ask("x"), {"a": 1})
            with self.assertRaises(llm.AIStop):
                llm.ask("x")

    def test_private_data_stays_home(self):
        self.shift()
        self.assertNotIn("@", work.facts(db.one("select * from leads limit 1")))

    def test_server_guard(self):
        c = server.app.test_client()
        self.assertEqual(c.post("/api/do", json=dict(action="start")).status_code, 403)
        self.assertEqual(c.get("/", headers={"Host": "evil.example"}).status_code, 403)
        self.assertEqual(c.get("/api/state").status_code, 200)
        r = c.post("/api/do", json=dict(action="market", id="jp"), headers={"X-Navy": server.TOKEN})
        self.assertTrue(r.json["ok"])


if __name__ == "__main__":
    unittest.main()
