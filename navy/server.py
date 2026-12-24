"""Local web server for the dashboard. It listens on this computer only."""
import secrets
import threading
import time
from datetime import date

from flask import Flask, abort, jsonify, render_template, request, send_from_directory

from . import config as C, db, demo, desk, llm, mailer, research, team, work

TOKEN = secrets.token_urlsafe(24)
app = Flask(__name__, static_folder=str(C.ROOT / "static"), template_folder=str(C.ROOT / "static"))


@app.before_request
def guard():
    if (request.host or "").split(":")[0] not in ("127.0.0.1", "localhost"):
        abort(403)
    if request.method == "POST" and not secrets.compare_digest(request.headers.get("X-Navy", ""), TOKEN):
        abort(403)


@app.after_request
def fresh(r):
    r.headers["Cache-Control"] = "no-store"
    return r


def start_shift():
    if work.running.is_set():
        return False, "The team is already working."
    if desk.demo:
        args = (demo.ask, demo.find, True)
    else:
        args = (lambda kind, lead, prompt: llm.ask(prompt), research.find)
    threading.Thread(target=work.shift, args=args, daemon=True).start()
    return True, "The shift has started."


def auto_loop():
    while True:
        time.sleep(20)
        if db.get("auto") and not work.running.is_set() and time.time() - db.get("auto_last", 0) > max(1, C.env_int("AUTO_HOURS", 4)) * 3600:
            db.put("auto_last", time.time())
            start_shift()


@app.get("/")
def home():
    return render_template("index.html", token=TOKEN)


@app.get("/clients/<path:p>")
def client_file(p):
    return send_from_directory(C.CLIENTS, p)


@app.get("/api/brief/<int:pid>")
def brief(pid):
    p = db.one("select folder from projects where id=?", pid)
    f = C.CLIENTS / p["folder"] / "CLAUDE_BRIEF.md" if p and p["folder"] else None
    return jsonify(text=f.read_text(encoding="utf-8")) if f and f.exists() else (jsonify(text=""), 404)


CONTACTED = "('sent','replied','interested','declined','won','optout')"


@app.get("/api/state")
def state():
    staff = []
    for s in db.rows("select * from staff"):
        m = team.member(s["role"])
        t = C.TEAM[s["role"]]
        nxt = C.THRESHOLDS[m["rank"] + 1] if m["rank"] < 3 else None
        staff.append(dict(m, title=t["title"], duty=t["duty"], rank_name=C.RANKS[m["rank"]], next=nxt, advice=team.advice(s["role"]),
                          log=db.rows("select delta,why,at from points where role=? and gen=? order by id desc limit 8", s["role"], m["gen"])))
    leads = db.rows("select * from leads order by id desc limit 400")
    for l in leads:
        l["sector_name"], l["country"] = C.SECTORS[l["sector"]]["name"], C.MARKETS[l["market"]]["name"]
        l["footer"] = mailer.footer(l["language"]) if l["status"] in ("ready", "queued", "failed") else ""
        l["blocked"] = None if desk.demo or l["status"] not in ("ready", "failed") else mailer.blocked(l)
        l.pop("msgid")
    sectors = []
    for k, s in C.SECTORS.items():
        n = lambda cond: db.val(f"select count(*) from leads where sector=? and {cond}", k)
        sectors.append(dict(key=k, name=s["name"], found=n("1"), contacted=n("status in " + CONTACTED), convinced=n("status in ('interested','won')"),
                            working=db.val("select count(*) from projects p join leads l on l.id=p.lead_id where l.sector=? and (p.status<>'delivered' or p.sub_active=1)", k)))
    projects = db.rows("select p.*, l.name, l.city, l.market, l.sector from projects p join leads l on l.id=p.lead_id order by p.id desc")
    for p in projects:
        p["country"] = C.MARKETS[p["market"]]["name"]
        p["paid"] = db.val("select coalesce(sum(amount),0) from payments where project_id=? and kind<>'monthly'", p["id"])
        p["final"] = bool(p["folder"]) and (C.CLIENTS / p["folder"] / "final" / "index.html").exists()
        p["draft"] = bool(p["folder"]) and (C.CLIENTS / p["folder"] / "draft" / "index.html").exists()
        p["month_paid"] = bool(db.val("select 1 from payments where project_id=? and kind='monthly' and at like ?", p["id"], date.today().isoformat()[:7] + "%"))
    payments = db.rows("select y.*, l.name, p.folder from payments y join projects p on p.id=y.project_id join leads l on l.id=p.lead_id order by y.id desc")
    months, y, m = [], date.today().year, date.today().month
    for _ in range(6):
        k = f"{y}-{m:02d}"
        months.insert(0, dict(month=k, total=db.val("select coalesce(sum(amount),0) from payments where at like ?", k + "%")))
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    on, ok = db.get("markets", C.DEFAULT_MARKETS), db.get("rules_ok", [])
    markets = [dict(key=k, name=v["name"], region=v["region"], lang=v["lang"], on=k in on, open=v["mail"] == "open", ok=k in ok, price=v["price"], monthly=v["monthly"],
                    contacted=db.val("select count(*) from leads where market=? and status in " + CONTACTED, k)) for k, v in C.MARKETS.items()]
    return jsonify(
        demo=desk.demo, founder=C.env("FOUNDER_NAME", "Hind"), working=work.running.is_set(), stopping=work.stop.is_set(), auto=bool(db.get("auto")), auto_hours=max(1, C.env_int("AUTO_HOURS", 4)),
        last_shift=db.get("last_shift"), staff=staff, leads=leads, sectors=sectors, projects=projects, payments=payments, months=months, markets=markets,
        former=db.rows("select * from former order by id desc limit 20"), activity=db.rows("select * from activity order by id desc limit 30"),
        ranks=[dict(name=n, points=t, batch=b) for n, t, b in zip(C.RANKS, C.THRESHOLDS, C.BATCH)],
        rules=[dict(label=r["label"], points=r["who"] if isinstance(r["who"], int) else max(r["who"].values()),
                    who="Whoever made it" if isinstance(r["who"], int) else ", ".join(C.TEAM[x]["title"] for x in r["who"])) for r in C.POINTS.values()],
        totals=dict(contacted=db.val("select count(*) from leads where status in " + CONTACTED), convinced=db.val("select count(*) from leads where status in ('interested','won')"),
                    month=months[-1]["total"], all=db.val("select coalesce(sum(amount),0) from payments"),
                    due=db.val("select coalesce(sum(p.price-(select coalesce(sum(amount),0) from payments where project_id=p.id and kind<>'monthly')),0) from projects p"),
                    recurring=db.val("select coalesce(sum(monthly),0) from projects where sub_active=1")),
        mail=dict(missing=mailer.missing(), tested=mailer.tested(), today=mailer.sent_today(), cap=mailer.cap(), error=db.get("mail_error"), address=C.env("GMAIL_ADDRESS")),
        ai=llm.quota(), paypal=C.env("PAYPAL_LINK").startswith("https://"))


BY_ID = dict(approve=desk.approve, unqueue=desk.unqueue, reject=desk.reject, manual=desk.manual, interested=desk.interested, declined=desk.declined, deposit=desk.deposit,
             redo=desk.redo, deliver=desk.deliver, balance=desk.balance, care=desk.care, monthly=desk.monthly, undo_payment=desk.undo_payment)
BY_KEY = dict(market=desk.market, rules=desk.rules)
click = threading.Lock()


@app.post("/api/do")
def do():
    d = request.get_json(force=True, silent=True) or {}
    a, x = d.get("action"), d.get("id")
    with click:
        if a == "start":
            ok, msg = start_shift()
        elif a == "stop":
            work.stop.set()
            ok, msg = True, "The team stops after the current task."
        elif a == "auto":
            db.put("auto", not db.get("auto"))
            db.put("auto_last", 0)
            ok, msg = True, "Auto is on. A shift starts now and then every few hours." if db.get("auto") else "Auto is off."
        elif a == "approve_all":
            res = [desk.approve(r["id"]) for r in db.rows("select id from leads where status='ready' order by id")]
            good = sum(r[0] for r in res)
            ok, msg = bool(good), f"{good} approved" + (f", {len(res) - good} still waiting: {next(r[1] for r in res if not r[0])}" if good < len(res) else ".")
        elif a == "test_mail":
            ok, msg = (False, "Demo mode does not send emails. Add your AI key first.") if desk.demo else mailer.test()
        elif a in ("fire", "promote") and x in C.TEAM:
            ok, msg = getattr(team, a)(x)
        elif a in ("price_up", "price_down") and isinstance(x, int):
            ok, msg = desk.price(x, 10 if a == "price_up" else -10)
        elif a in BY_ID and isinstance(x, int):
            ok, msg = BY_ID[a](x)
        elif a in BY_KEY and isinstance(x, str):
            ok, msg = BY_KEY[a](x)
        else:
            ok, msg = False, "Unknown action."
    return jsonify(ok=ok, msg=msg)


def boot():
    C.load_env()
    desk.demo = not llm.providers()
    if desk.demo:
        C.CLIENTS = C.DATA / "demo-clients"
    db.open_db(C.DATA / ("demo.db" if desk.demo else "navy.db"))
    if desk.demo:
        demo.seed()
    else:
        threading.Thread(target=mailer.loop, daemon=True).start()
    threading.Thread(target=auto_loop, daemon=True).start()
