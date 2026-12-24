import json
import sqlite3
import threading
from datetime import datetime

from . import config as C

lock = threading.RLock()
_con = None

SCHEMA = """
create table if not exists settings(k text primary key, v text);
create table if not exists staff(role text primary key, name text, rank int, points int, gen int, hired text, lessons text, status text, busy int);
create table if not exists former(id integer primary key, role text, name text, rank int, points int, gen int, left_at text);
create table if not exists points(id integer primary key, role text, gen int, delta int, event text, why text, at text);
create table if not exists activity(id integer primary key, role text, text text, at text);
create table if not exists leads(id integer primary key, ref text unique, name text, sector text, market text, city text,
 email text, phone text, website text, issues text, price int, monthly int, subject text, body text, summary text,
 language text, status text, note text, reply text, found_at text, sent_at text, reply_at text, msgid text);
create table if not exists projects(id integer primary key, lead_id int unique, status text, price int, monthly int,
 folder text, note text, created text, delivered text, sub_active int default 0);
create table if not exists payments(id integer primary key, project_id int, kind text, amount int, at text, invoice text);
create table if not exists usage(provider text, day text, n int, primary key(provider, day));
create table if not exists optouts(email text primary key, at text);
"""


def now():
    return datetime.now().isoformat(timespec="seconds")


def open_db(path):
    global _con
    path.parent.mkdir(parents=True, exist_ok=True)
    _con = sqlite3.connect(str(path), check_same_thread=False)
    _con.row_factory = sqlite3.Row
    _con.executescript(SCHEMA)
    for i, (role, t) in enumerate(C.TEAM.items()):
        run("insert or ignore into staff values(?,?,?,?,?,?,?,?,?)", role, C.NAMES[i], t.get("rank", 0),
            t.get("points", 0), 1, now(), "[]", "Ready to work", 0)
    # nothing can still be running right after a start
    run("update staff set busy=0, status='Ready to work' where busy=1")
    run("update leads set status='failed', note='The app closed while sending. Look in your Gmail Sent folder before trying again.' where status='sending'")


def rows(sql, *a):
    with lock:
        return [dict(r) for r in _con.execute(sql, a).fetchall()]


def one(sql, *a):
    r = rows(sql, *a)
    return r[0] if r else None


def val(sql, *a):
    with lock:
        r = _con.execute(sql, a).fetchone()
        return r[0] if r else None


def run(sql, *a):
    with lock:
        cur = _con.execute(sql, a)
        _con.commit()
        return cur


def get(k, default=None):
    v = val("select v from settings where k=?", k)
    return default if v is None else json.loads(v)


def put(k, v):
    run("insert or replace into settings values(?,?)", k, json.dumps(v))


def say(role, text, busy=1):
    """What an agent is doing right now (shown above the desk) and in the log."""
    run("update staff set status=?, busy=? where role=?", text, busy, role)
    run("insert into activity(role,text,at) values(?,?,?)", role, text, now())


def rest(role, text=None):
    if text:
        run("update staff set status=?, busy=0 where role=?", text, role)
    else:
        run("update staff set busy=0 where role=?", role)
