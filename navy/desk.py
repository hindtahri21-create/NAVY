"""The founder's buttons."""
from datetime import date

from . import config as C, db, mailer, site, team

demo = False


def lead(i):
    return db.one("select * from leads where id=?", i)


def _move(i, allowed, status, note=""):
    l = lead(i)
    if not l or l["status"] not in allowed:
        return None
    db.run("update leads set status=?, note=? where id=?", status, note, i)
    return l


def approve(i):
    l = lead(i)
    if not l or l["status"] not in ("ready", "failed"):
        return False, "This email is no longer waiting."
    if demo:
        db.run("update leads set status='sent', sent_at=? where id=?", db.now(), i)
        return True, "Demo: marked as sent. No real email left the computer."
    why = mailer.blocked(l)
    if why:
        db.run("update leads set note=? where id=?", why, i)
        return False, why
    db.run("update leads set status='queued', note='' where id=?", i)
    return True, f"Approved. {l['name']} is in the sending queue."


def unqueue(i):
    return (True, "Taken out of the queue.") if _move(i, ("queued",), "ready") else (False, "It was already sent.")


def reject(i):
    return (True, "Email refused.") if _move(i, ("ready", "failed"), "rejected", "Refused by the founder") else (False, "This email is no longer waiting.")


def manual(i):
    """She contacted them herself, for example with the form on their website."""
    if not _move(i, ("ready", "failed"), "sent", "Contacted by the founder"):
        return False, "This email is no longer waiting."
    db.run("update leads set sent_at=? where id=?", db.now(), i)
    return True, "Marked as contacted by you."


def interested(i):
    l = _move(i, ("sent", "replied"), "interested")
    if not l:
        return False, "Not possible at this step."
    team.award("interested", f"{l['name']} is interested (#{i})")
    return True, f"{l['name']} is interested. Agree on the price with them, then ask for the deposit."


def declined(i):
    return (True, "Marked as not interested.") if _move(i, ("sent", "replied", "interested"), "declined") else (False, "Not possible at this step.")


def price(i, d):
    l = lead(i)
    if not l or l["status"] != "interested" or d not in (-10, 10):
        return False, "Not possible at this step."
    db.run("update leads set price=max(50,price+?) where id=?", d, i)
    return True, ""


def _pay(p, l, kind, amount):
    n = f"NAVY-{date.today().year}-{(db.val('select max(id) from payments') or 0) + 1:03d}"
    f = site.invoice(p["id"], kind, amount, l, n)
    cur = db.run("insert into payments(project_id,kind,amount,at,invoice) values(?,?,?,?,?)", p["id"], kind, amount, db.now(), f)
    team.award("paid", f"Payment #{cur.lastrowid} from {l['name']}")
    db.say("accountant", f"Recorded ${amount} from {l['name']}", 0)


def deposit(i):
    l = _move(i, ("interested",), "won")
    if not l:
        return False, "Not possible at this step."
    db.run("insert into projects(lead_id,status,price,monthly,created) values(?,?,?,?,?)", i, "building", l["price"], l["monthly"], db.now())
    p = db.one("select * from projects where lead_id=?", i)
    db.run("update projects set folder=? where id=?", site.folder(p["id"], l).name, p["id"])
    _pay(p, l, "deposit", round(l["price"] * C.DEPOSIT))
    team.award("won", f"{l['name']} became a client (#{i})")
    return True, f"{l['name']} is a client! The team builds the website at the next shift."


def _project(pid):
    p = db.one("select * from projects where id=?", pid)
    return (p, lead(p["lead_id"])) if p else (None, None)


def redo(pid):
    p, _ = _project(pid)
    if not p or p["status"] != "review":
        return False, "Not possible at this step."
    db.run("update projects set status='building' where id=?", pid)
    return True, "The team makes a new draft at the next shift."


def deliver(pid):
    p, l = _project(pid)
    if not p or p["status"] != "review":
        return False, "Not possible at this step."
    db.run("update projects set status='delivered', delivered=? where id=?", db.now(), pid)
    team.award("delivered", f"Website of {l['name']} delivered (#{l['id']})")
    return True, "Delivered. The balance is now due."


def balance(pid):
    p, l = _project(pid)
    if not p or p["status"] != "delivered" or db.val("select 1 from payments where project_id=? and kind='balance'", pid):
        return False, "Not possible at this step."
    _pay(p, l, "balance", p["price"] - db.val("select amount from payments where project_id=? and kind='deposit'", pid))
    return True, "Balance recorded."


def care(pid):
    p, _ = _project(pid)
    if not p or p["status"] != "delivered":
        return False, "Not possible at this step."
    db.run("update projects set sub_active=1-sub_active where id=?", pid)
    return True, "Monthly care stopped." if p["sub_active"] else "Monthly care is active."


def monthly(pid):
    p, l = _project(pid)
    if not p or not p["sub_active"]:
        return False, "Monthly care is not active."
    if db.val("select 1 from payments where project_id=? and kind='monthly' and at like ?", pid, date.today().isoformat()[:7] + "%"):
        return False, "This month is already recorded."
    _pay(p, l, "monthly", p["monthly"])
    return True, "Monthly payment recorded."


def undo_payment(pay):
    """For a wrong click: only the newest payment can be taken back."""
    y = db.one("select * from payments order by id desc limit 1")
    if not y or y["id"] != pay:
        return False, "Only the newest payment can be undone."
    p, l = _project(y["project_id"])
    if y["kind"] == "deposit":
        if p["status"] != "building":
            return False, "The website is already built, so the deposit stays."
        db.run("delete from projects where id=?", p["id"])
        db.run("update leads set status='interested' where id=?", l["id"])
        team.revoke(f"{l['name']} became a client (#{l['id']})", "Undone by the founder")
    team.revoke(f"Payment #{y['id']} from {l['name']}", "Undone by the founder")
    f = C.CLIENTS / p["folder"] / y["invoice"]
    f.unlink(missing_ok=True)
    db.run("delete from payments where id=?", y["id"])
    return True, "Payment undone."


def market(key):
    if key not in C.MARKETS:
        return False, "Unknown market."
    on = db.get("markets", C.DEFAULT_MARKETS)
    db.put("markets", [m for m in on if m != key] if key in on else on + [key])
    return True, f"{C.MARKETS[key]['name']} is " + ("off." if key in on else "on.")


def rules(key):
    if key not in C.MARKETS or C.MARKETS[key]["mail"] == "open":
        return False, "Not needed for this market."
    ok = db.get("rules_ok", [])
    db.put("rules_ok", [m for m in ok if m != key] if key in ok else ok + [key])
    return True, "Emails are locked again." if key in ok else "Emails are unlocked for this market."
