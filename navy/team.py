"""Ranks, points, firing and promotion. All of this is plain code: no AI requests."""
import json

from . import config as C, db

CHEER = ["Good work so far. One careful, honest job at a time is how you reach the next rank.",
         "The last result was strong. Do it again, with the same care for facts.",
         "Quality first: a true, useful sentence is worth more than ten clever ones."]


def member(role):
    s = db.one("select * from staff where role=?", role)
    s["lessons"] = json.loads(s["lessons"])
    return s


def award(event, why, role=None):
    who = C.POINTS[event]["who"]
    who = {role: who} if role else who
    for r, d in who.items():
        s = member(r)
        db.run("insert into points(role,gen,delta,event,why,at) values(?,?,?,?,?,?)", r, s["gen"], d, event, why, db.now())
        db.run("update staff set points=max(0,points+?) where role=?", d, r)


def revoke(why, new_why):
    """Takes back the points of an action that was undone."""
    for p in db.rows("select * from points where why=?", why):
        db.run("update staff set points=max(0,points-?) where role=? and gen=?", p["delta"], p["role"], p["gen"])
        db.run("update points set why=?, delta=0 where id=?", new_why, p["id"])


def batch(role):
    return C.BATCH[member(role)["rank"]]


def advice(role):
    """What the CEO recommends to the founder."""
    s = member(role)
    bad = db.val("select count(*) from (select delta from points where role=? and gen=? order by id desc limit 6) where delta<0", role, s["gen"])
    if bad >= 4:
        return dict(kind="fire", text=f"{bad} mistakes in the last 6 results. I recommend a replacement.")
    if s["rank"] < 3 and s["points"] >= C.THRESHOLDS[s["rank"] + 1]:
        return dict(kind="promote", text=f"Reached {s['points']} points. I recommend a promotion to {C.RANKS[s['rank'] + 1]}.")
    return None


def promote(role):
    s = member(role)
    if s["rank"] >= 3:
        return False, f"{s['name']} already has the highest rank."
    need = C.THRESHOLDS[s["rank"] + 1] - s["points"]
    if need > 0:
        return False, f"{s['name']} needs {need} more points for a promotion."
    db.run("update staff set rank=rank+1 where role=?", role)
    db.say(role, f"Promoted to {C.RANKS[s['rank'] + 1]}. Thank you!", 0)
    return True, f"{s['name']} is now {C.RANKS[s['rank'] + 1]}."


def fire(role):
    s = member(role)
    if s["busy"]:
        return False, f"{s['name']} is in the middle of a task. Try again in a moment."
    wrong = [r["why"] for r in db.rows("select distinct why from points where role=? and gen=? and delta<0 order by id desc limit 5", role, s["gen"])]
    lessons = (wrong + s["lessons"])[:8]
    db.run("insert into former(role,name,rank,points,gen,left_at) values(?,?,?,?,?,?)", role, s["name"], s["rank"], s["points"], s["gen"], db.now())
    taken = {r["name"] for r in db.rows("select name from staff union select name from former")}
    name = next((n for n in C.NAMES if n not in taken), f"Agent {db.val('select count(*) from former') + 8}")
    start = C.TEAM[role].get("rank", 0)
    db.run("update staff set name=?,rank=?,points=?,gen=gen+1,hired=?,lessons=? where role=?",
           name, start, C.THRESHOLDS[start], db.now(), json.dumps(lessons), role)
    db.say(role, "New here. Reading the lessons of the last person." if lessons else "New here. Ready to work.", 0)
    return True, f"{s['name']} was fired. {name} takes the desk" + (f" with {len(lessons)} lesson{'' if len(lessons) == 1 else 's'} to avoid." if lessons else ".")


def persona(role):
    """The opening of every prompt: rank, points, encouragement and lessons."""
    s, t = member(role), C.TEAM[role]
    nxt = C.THRESHOLDS[s["rank"] + 1] if s["rank"] < 3 else None
    out = [f"You are {s['name']}, {t['title']} at NAVY, a company that designs websites for businesses. Duty: {t['duty']}.",
           f"Your rank: {C.RANKS[s['rank']]}. Points: {s['points']}" + (f" (next promotion at {nxt})." if nxt else ". You are at the top rank: set the example."),
           "Message from the CEO: " + CHEER[s["points"] % len(CHEER)],
           "Points come only from real client results. Invented facts, false promises or copy-paste text cost 50 points and can lead to being replaced."]
    if s["lessons"]:
        out.append("Mistakes made at this desk before, never repeat them: " + " | ".join(s["lessons"]))
    return "\n".join(out)
