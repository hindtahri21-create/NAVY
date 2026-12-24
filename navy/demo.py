"""Demo office: invented companies, invented answers, nothing leaves the computer."""
import json
import random
import time

from . import config as C, db, team

FAKE = [("Copper Spoon Kitchen", "restaurants", "us", "Austin"), ("Bright Leaf Books", "shops", "us", "Portland"), ("Harbor & Pine Legal", "offices", "us", "Denver"),
        ("Saffron Courtyard", "restaurants", "in", "Jaipur"), ("Blue Lotus Studio", "fitness", "in", "Bengaluru"), ("Maison Petit Jardin", "hotels", "fr", "Lyon"),
        ("Dar Zitoun", "hotels", "ma", "Tangier"), ("Velvet Comb", "beauty", "us", "Chicago"), ("Marigold Threads", "shops", "in", "Mumbai"),
        ("Atelier Lumen", "offices", "fr", "Bordeaux"), ("North Porch Cafe", "restaurants", "us", "Denver"), ("Quiet River Yoga", "fitness", "us", "Portland")]
PAUSE = 1.6
ISSUES = [["No website is listed on the business's public OpenStreetMap entry"],
          ["The website has no mobile viewport setting, so phones may show it very small"],
          ["The website opens without a secure https connection", "The home page has no description for search engines"]]


def ask(kind, lead, prompt):
    time.sleep(PAUSE)
    n, m = lead["name"], C.MARKETS[lead["market"]]
    issue = json.loads(lead["issues"])[0]
    if kind == "price":
        return dict(price=random.randint(*m["price"]), monthly=random.randint(*m["monthly"]))
    if kind == "email":
        if lead["language"] == "French":
            body = f"Bonjour,\n\nJe vous écris au sujet de {n}. En regardant vos informations publiques, nous avons noté un point à améliorer pour votre présence en ligne. Un site clair aide les visiteurs à trouver vos services et à vous contacter facilement.\n\nNous pouvons créer un nouveau site pour ${lead['price']}, avec un suivi mensuel facultatif à ${lead['monthly']} par mois.\n\nSouhaitez-vous recevoir une première idée ?"
            return dict(subject=f"Une idée pour le site de {n}", body=body, english_summary=f"Offers {n} a new website and asks if they want a first idea.")
        body = f"Hello,\n\nI looked at the public information of {n} in {lead['city']}. One thing we noticed: {issue[0].lower() + issue[1:]}. A clear page helps visitors find what you offer and contact you quickly.\n\nWe can design a new website for ${lead['price']}, with optional monthly care for ${lead['monthly']} per month.\n\nWould you like to see a first idea?"
        return dict(subject=f"A website idea for {n}", body=body, english_summary=f"Points out one issue and asks {n} if they want to see a first idea.")
    if kind == "check":
        return dict(ok=True, invented=False, problem="")
    if kind == "copy":
        return dict(headline=f"Welcome to {n}", intro=f"A friendly place in {lead['city']}. Get in touch, we are happy to help.", description=f"{n} in {lead['city']}: services, location and contact.",
                    button="Contact us", sections=[dict(title="What we offer", text="A warm welcome and careful service, from the first message to your visit."),
                                                   dict(title="Visit us", text=f"Find us in {lead['city']}. Write or call before your visit and we will answer your questions."),
                                                   dict(title="Get in touch", text="Send us a message. We are happy to hear from you.")],
                    ask_client=["Do you have photos we can use?", "What are your opening hours?", "Which services should come first?", "What is your exact address?"])
    return dict(style=random.choice(["modern", "classic"]), main=random.choice(["#1f4d46", "#7a2f2f", "#243b6b"]), background="#f6f4ef")


def add(i, status="found"):
    n, s, m, c = FAKE[i % len(FAKE)]
    if i >= len(FAKE):
        n += f" {i // len(FAKE) + 1}"
    db.run("insert or ignore into leads(ref,name,sector,market,city,email,phone,website,issues,language,status,found_at) values(?,?,?,?,?,?,?,?,?,?,?,?)",
           f"demo/{i}", n, s, m, c, f"hello{i}@example.com", "+1 555 01%02d" % i, "", json.dumps(ISSUES[i % 3]), C.MARKETS[m]["lang"], status, db.now())
    return db.one("select * from leads where ref=?", f"demo/{i}")


def find(limit, progress):
    progress("Looking at the demo map")
    time.sleep(2)
    # answer one demo email, so the whole path can be tried
    l = db.one("select * from leads where status='sent' order by id limit 1")
    if l:
        db.run("update leads set status='replied', reply='Hi, this sounds useful. Can you show us an example?', reply_at=? where id=?", db.now(), l["id"])
    n = db.val("select count(*) from leads")
    for i in range(limit):
        add(n + i)
    return limit, f"Found {limit} demo companies"


def seed():
    if db.val("select count(*) from leads"):
        return
    global PAUSE
    PAUSE = 0
    try:
        from . import work
        for i in range(7):
            add(i)
        for l in db.rows("select * from leads"):
            work.price_step(l, ask)
            work.email_step(db.one("select * from leads where id=?", l["id"]), ask, True)
        db.run("update leads set status='sent', sent_at=? where id<=5", db.now())
        db.run("update leads set status='replied', reply='Hello, yes, please send us an example.', reply_at=? where id=4", db.now())
        from . import desk
        desk.interested(1), desk.deposit(1)
        desk.interested(2), desk.deposit(2)
        work.build_step(db.one("select * from projects where lead_id=1"), ask)
        for r, p in dict(sales=140, researcher=128, writer=64, designer=92, developer=71, qa=88, accountant=40, ceo=420).items():
            db.run("update staff set points=? where role=?", p, r)
        team.award("error", "The email had a link that nobody checked", "sales")
        db.run("update staff set busy=0, status='Ready to work'")
    finally:
        PAUSE = 1.6
