import os, sqlite3, secrets
from urllib.parse import urlparse
from flask import Flask, render_template, request, redirect, url_for, g, abort, jsonify, Response
import ml

app = Flask(__name__)
DB = os.environ.get("DB_PATH", "fixnow.db")

# Demo charges in rupees: change these to your real rates
SERVICES = {
 "ac": ("AC", "❄️", (499, 699, 1499), {"Capacitor": 450, "Gas refill": 2500, "Remote": 350}),
 "fridge": ("Refrigerator", "🧊", (399, 599, 499), {"Thermostat": 550, "Relay": 300, "Door gasket": 700}),
 "washing": ("Washing Machine", "🧺", (449, 599, 499), {"Drain pump": 900, "Belt": 350, "Inlet valve": 500}),
 "tv": ("TV", "📺", (299, 499, 399), {"Remote": 300, "Power board": 1200, "Wall mount": 450}),
 "ro": ("RO Purifier", "💧", (349, 449, 599), {"Filter set": 800, "Membrane": 1600, "Pump": 1400}),
 "geyser": ("Geyser", "🔥", (349, 499, 599), {"Heating element": 650, "Thermostat": 400, "Safety valve": 250}),
 "electric": ("Electrical", "💡", (199, 299, 399), {"Switch": 80, "MCB": 250, "Fan capacitor": 120}),
 "plumbing": ("Plumbing", "🚿", (199, 349, 449), {"Tap": 350, "Flush kit": 600, "Pipe fitting": 200}),
}
TYPES = ["Service", "Repair", "Installation"]
STATES = {
 "Jharkhand": "Bokaro,Chatra,Deoghar,Dhanbad,Dumka,East Singhbhum,Garhwa,Giridih,Godda,Gumla,Hazaribagh,Jamtara,Khunti,Koderma,Latehar,Lohardaga,Pakur,Palamu,Ramgarh,Ranchi,Sahibganj,Seraikela Kharsawan,Simdega,West Singhbhum".split(","),
 "Bihar": "Patna,Gaya,Bhagalpur,Muzaffarpur,Darbhanga,Purnia,Nalanda,Rohtas,Begusarai,Bhojpur,Samastipur,Saran,Vaishali".split(","),
 "West Bengal": "Kolkata,Howrah,Hooghly,Paschim Bardhaman,Purba Bardhaman,North 24 Parganas,South 24 Parganas,Nadia,Murshidabad,Darjeeling,Purulia,Birbhum".split(","),
 "Uttar Pradesh": "Lucknow,Kanpur Nagar,Varanasi,Prayagraj,Agra,Meerut,Ghaziabad,Gautam Buddha Nagar,Gorakhpur,Bareilly,Aligarh,Moradabad".split(","),
 "Odisha": "Khordha,Cuttack,Puri,Sundargarh,Sambalpur,Ganjam,Balasore,Mayurbhanj,Angul,Jharsuguda".split(","),
}
STATUSES = ["Registered", "Technician Assigned", "On the Way", "In Progress", "Closed"]

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB); g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close(_):
    if "db" in g: g.db.close()

with sqlite3.connect(DB) as c:
    c.executescript("""
    create table if not exists tickets(id integer primary key, code text unique, name text, phone text, email text,
      city text, pin text, address text, service text, type text, parts text, problem text, slot text,
      priority text, price integer, status text default 'Registered', tech text default '', tech_phone text default '',
      visit text default '', fix text default '', extra integer default 0, rating integer, feedback text, mood text);
    create table if not exists complaints(id integer primary key, ticket text, phone text, email text, kind text, detail text);
    """)
    if "state" not in [r[1] for r in c.execute("pragma table_info(tickets)")]:
        c.execute("alter table tickets add column state text")

@app.context_processor
def common():
    return dict(SERVICES=SERVICES, TYPES=TYPES, STATES=STATES, STATUSES=STATUSES)

def valid_phone(p): return len(p) == 10 and p.isdigit() and p[0] in "6789"

@app.route("/")
def home():
    return render_template("index.html", msg=request.args.get("msg"))

@app.route("/book", methods=["GET", "POST"])
def book():
    error = None
    f = request.form
    if request.method == "POST":
        v = {k: f.get(k, "").strip()[:500] for k in ("name","phone","email","state","city","address","service","type","problem","slot")}
        s = SERVICES.get(v["service"])
        if not all(v[k] for k in v if k != "email") or not s or v["type"] not in TYPES: error = "Saari zaroori details bharo."
        elif not valid_phone(v["phone"]): error = "10 digit ka sahi mobile number daalo."
        elif v["city"] not in STATES.get(v["state"], []): error = "State aur city chuno."
        else:
            parts = [p for p in f.getlist("parts") if p in s[3]]
            v.update(code="FX" + secrets.token_hex(3).upper(), parts=", ".join(parts),
                     price=s[2][TYPES.index(v["type"])] + sum(s[3][p] for p in parts),
                     priority=ml.urgency.predict(v["problem"])[0] or "Normal")
            db().execute(f"insert into tickets({','.join(v)}) values({','.join(':'+k for k in v)})", v); db().commit()
            return redirect(url_for("ticket", code=v["code"], phone=v["phone"]))
    return render_template("book.html", error=error, f=f, pick=f.get("service") or request.args.get("service", "ac"))

def find(code, phone):
    return db().execute("select * from tickets where code=? and phone=?", (code.strip().upper(), phone.strip())).fetchone()

@app.route("/track")
def ticket():
    code, phone = request.args.get("code", ""), request.args.get("phone", "")
    t = find(code, phone) if code else None
    return render_template("ticket.html", t=t, searched=bool(code))

@app.post("/feedback")
def feedback():
    t = find(request.form.get("code", ""), request.form.get("phone", ""))
    rating = request.form.get("rating", type=int)
    if not t or t["status"] != "Closed" or rating not in range(1, 6): abort(400)
    text = request.form.get("feedback", "")[:500]
    m = ml.mood.predict(text)[0] or ("Positive" if rating >= 4 else "Negative" if rating <= 2 else "Neutral")
    db().execute("update tickets set rating=?, feedback=?, mood=? where id=?", (rating, text, m, t["id"])); db().commit()
    return redirect(url_for("ticket", code=t["code"], phone=t["phone"]))

@app.post("/complaint")
def complaint():
    f = request.form
    phone, email, detail = f.get("phone","").strip(), f.get("email","").strip()[:100], f.get("detail","").strip()[:800]
    if not valid_phone(phone) or "@" not in email or not detail:
        return redirect(url_for("home", msg="Complaint save nahi hui: sahi mobile, email aur detail daalo."))
    db().execute("insert into complaints(ticket,phone,email,kind,detail) values(?,?,?,?,?)",
                 (f.get("ticket","")[:20], phone, email, f.get("kind","")[:50], detail)); db().commit()
    return redirect(url_for("home", msg="Aapki complaint register ho gayi."))

@app.post("/assistant")
def assistant():
    q = str((request.get_json(silent=True) or {}).get("q", ""))[:300]
    low = q.lower()
    key, conf = ml.service.predict(q)
    if "track" in low: return jsonify(a="Menu mein Track kholo, ticket ID aur mobile number daalo.")
    if "complaint" in low or "overcharg" in low: return jsonify(a="Right side ka Complaint button dabao.")
    if not key or conf < 35: return jsonify(a="Appliance aur problem batao, jaise: AC thanda nahi kar raha.")
    name, _, p, _ = SERVICES[key]
    return jsonify(a=f"Ye {name} ka kaam lag raha hai. Service ₹{p[0]}, Repair ₹{p[1]}, Installation ₹{p[2]}. Parts alag.", service=key)

@app.post("/suggest")
def suggest():
    q = str((request.get_json(silent=True) or {}).get("q", ""))[:500]
    key, conf = ml.service.predict(q)
    return jsonify(service=key, conf=conf, priority=ml.urgency.predict(q)[0] or "Normal")

@app.route("/admin", methods=["GET", "POST"])
def admin():
    pw = os.environ.get("ADMIN_PASSWORD")
    a = request.authorization
    if not pw: return "Render mein ADMIN_PASSWORD environment variable set karo.", 403
    if not a or not secrets.compare_digest((a.password or "").encode(), pw.encode()):
        return Response("Login chahiye", 401, {"WWW-Authenticate": 'Basic realm="admin"'})
    if request.method == "POST":
        if urlparse(request.headers.get("Origin", "")).netloc != request.host: abort(403)
        f = request.form
        if f.get("status") not in STATUSES: abort(400)
        db().execute("update tickets set status=?,tech=?,tech_phone=?,visit=?,fix=?,extra=? where id=?",
            (f["status"], f.get("tech",""), f.get("tech_phone",""), f.get("visit",""), f.get("fix",""),
             max(f.get("extra", 0, type=int), 0), f.get("id", type=int))); db().commit()
        return redirect(url_for("admin"))
    return render_template("admin.html", rows=db().execute("select * from tickets order by id desc").fetchall(),
        complaints=db().execute("select * from complaints order by id desc").fetchall())

if __name__ == "__main__":
    app.run()
