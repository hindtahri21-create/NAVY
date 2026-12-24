"""Free AI providers, with a daily counter so the team stops before the limit."""
import json
import re
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

from . import config as C, db


class AIStop(Exception):
    """No request can be made now; the text is shown on the dashboard."""


def providers():
    out = []
    if C.env("GEMINI_API_KEY"):
        out.append(("gemini", C.env_int("GEMINI_DAILY_LIMIT", 450)))
    if C.env("GROQ_API_KEY"):
        out.append(("groq", C.env_int("GROQ_DAILY_LIMIT", 90)))
    return out


def day():
    return datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()  # Gemini's day


def used(p):
    return db.val("select n from usage where provider=? and day=?", p, day()) or 0


def quota():
    return [dict(name=p, used=used(p), limit=lim) for p, lim in providers()]


def _count(p):
    db.run("insert into usage values(?,?,1) on conflict(provider,day) do update set n=n+1", p, day())


def _call(p, prompt):
    if p == "gemini":
        r = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{C.env('GEMINI_MODEL', 'gemini-3.5-flash-lite')}:generateContent",
            headers={"x-goog-api-key": C.env("GEMINI_API_KEY")}, timeout=90,
            json={"contents": [{"role": "user", "parts": [{"text": prompt}]}],
                  "generationConfig": {"responseMimeType": "application/json"}})
        r.raise_for_status()
        parts = r.json()["candidates"][0]["content"]["parts"]
        return "".join(x.get("text", "") for x in parts if not x.get("thought"))
    r = requests.post("https://api.groq.com/openai/v1/chat/completions", timeout=90,
                      headers={"Authorization": "Bearer " + C.env("GROQ_API_KEY")},
                      json={"model": C.env("GROQ_MODEL", "openai/gpt-oss-120b"), "response_format": {"type": "json_object"},
                            "messages": [{"role": "user", "content": prompt}]})
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def parse(text):
    text = re.sub(r"^```(?:json)?|```$", "", (text or "").strip(), flags=re.M).strip()
    v = json.loads(text)
    if not isinstance(v, dict):
        raise ValueError("The answer is not a JSON object")
    return v


def ask(prompt):
    """Returns a dict. Tries each provider that still has requests left today."""
    problem = "No AI key yet. Add GEMINI_API_KEY to the .env file."
    for p, lim in providers():
        for attempt in range(2):
            if used(p) >= lim:
                problem = f"Daily free limit reached for {p} ({lim}). The team continues tomorrow."
                break
            _count(p)
            try:
                return parse(_call(p, prompt))
            except requests.HTTPError as e:
                code = e.response.status_code
                problem = {429: f"{p} says: too many requests. Try again later.",
                           400: f"{p} refused the request. Check the key and the model name in .env.",
                           401: f"{p} refused the key. Check it in .env.",
                           403: f"{p} refused the key. Check it in .env.",
                           404: f"{p} does not know this model. Change its name in .env."}.get(code, f"{p} error {code}.")
                if code not in (429, 500, 502, 503):
                    break
            except requests.RequestException:
                problem = f"Could not reach {p}. Check the internet connection."
            except (ValueError, KeyError, IndexError, TypeError):
                problem = f"{p} sent an unreadable answer."
            if attempt == 0:
                time.sleep(6)
    raise AIStop(problem)
