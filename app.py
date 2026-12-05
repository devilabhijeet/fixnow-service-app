import os, sqlite3, secrets
from datetime import datetime, timezone, timedelta
from urllib.parse import urlparse
from flask import Flask, render_template, request, redirect, url_for, g, abort, jsonify, Response
import ml, fair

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
 "Andhra Pradesh": "Visakhapatnam,Vizianagaram,Srikakulam,East Godavari,West Godavari,Krishna,Guntur,Prakasam,SPSR Nellore,Chittoor,Tirupati,YSR Kadapa,Anantapur,Kurnool,NTR".split(","),
 "Arunachal Pradesh": "Tawang,West Kameng,East Kameng,Papum Pare,Lower Subansiri,Upper Subansiri,West Siang,East Siang,Upper Siang,Lower Dibang Valley,Lohit,Anjaw,Changlang,Tirap,Longding".split(","),
 "Assam": "Kamrup Metropolitan,Kamrup,Dibrugarh,Jorhat,Sonitpur,Nagaon,Cachar,Barpeta,Dhubri,Goalpara,Golaghat,Sivasagar,Tinsukia,Nalbari,Karbi Anglong".split(","),
 "Bihar": "Patna,Gaya,Bhagalpur,Muzaffarpur,Darbhanga,Purnia,Nalanda,Rohtas,Begusarai,Bhojpur,Samastipur,Saran,Vaishali,Madhubani,East Champaran".split(","),
 "Chhattisgarh": "Raipur,Bilaspur,Durg,Korba,Raigarh,Rajnandgaon,Bastar,Surguja,Janjgir-Champa,Dhamtari,Mahasamund,Kanker,Koriya,Jashpur,Dantewada".split(","),
 "Goa": "North Goa,South Goa,Kushavati".split(","),
 "Gujarat": "Ahmedabad,Surat,Vadodara,Rajkot,Bhavnagar,Jamnagar,Junagadh,Gandhinagar,Kutch,Anand,Mehsana,Bharuch,Valsad,Navsari,Banaskantha".split(","),
 "Haryana": "Gurugram,Faridabad,Panipat,Ambala,Hisar,Rohtak,Karnal,Sonipat,Yamunanagar,Panchkula,Bhiwani,Sirsa,Kurukshetra,Rewari,Jhajjar".split(","),
 "Himachal Pradesh": "Shimla,Kangra,Mandi,Solan,Kullu,Hamirpur,Una,Bilaspur,Chamba,Sirmaur,Kinnaur,Lahaul and Spiti".split(","),
 "Jharkhand": "Bokaro,Chatra,Deoghar,Dhanbad,Dumka,East Singhbhum,Garhwa,Giridih,Godda,Gumla,Hazaribagh,Jamtara,Khunti,Koderma,Latehar,Lohardaga,Pakur,Palamu,Ramgarh,Ranchi,Sahibganj,Seraikela Kharsawan,Simdega,West Singhbhum".split(","),
 "Karnataka": "Bengaluru Urban,Bengaluru Rural,Mysuru,Dakshina Kannada,Belagavi,Dharwad,Kalaburagi,Ballari,Shivamogga,Tumakuru,Davanagere,Udupi,Hassan,Mandya,Vijayapura".split(","),
 "Kerala": "Thiruvananthapuram,Kollam,Pathanamthitta,Alappuzha,Kottayam,Idukki,Ernakulam,Thrissur,Palakkad,Malappuram,Kozhikode,Wayanad,Kannur,Kasaragod".split(","),
 "Madhya Pradesh": "Bhopal,Indore,Gwalior,Jabalpur,Ujjain,Sagar,Rewa,Satna,Ratlam,Dewas,Chhindwara,Vidisha,Shivpuri,Morena,Katni".split(","),
 "Maharashtra": "Mumbai City,Mumbai Suburban,Pune,Nagpur,Thane,Nashik,Chhatrapati Sambhajinagar,Solapur,Kolhapur,Amravati,Nanded,Sangli,Satara,Jalgaon,Raigad".split(","),
 "Manipur": "Imphal West,Imphal East,Bishnupur,Thoubal,Kakching,Churachandpur,Senapati,Ukhrul,Tamenglong,Chandel,Jiribam,Kangpokpi,Noney,Pherzawl,Tengnoupal".split(","),
 "Meghalaya": "East Khasi Hills,West Khasi Hills,South West Khasi Hills,Eastern West Khasi Hills,Ri Bhoi,West Jaintia Hills,East Jaintia Hills,East Garo Hills,West Garo Hills,South Garo Hills,North Garo Hills,South West Garo Hills".split(","),
 "Mizoram": "Aizawl,Lunglei,Champhai,Kolasib,Serchhip,Mamit,Lawngtlai,Siaha,Hnahthial,Khawzawl,Saitual".split(","),
 "Nagaland": "Kohima,Dimapur,Mokokchung,Mon,Tuensang,Wokha,Zunheboto,Phek,Peren,Longleng,Kiphire,Noklak,Chumoukedima,Niuland,Tseminyu".split(","),
 "Odisha": "Khordha,Cuttack,Puri,Sundargarh,Sambalpur,Ganjam,Balasore,Mayurbhanj,Angul,Jharsuguda,Bhadrak,Jajpur,Koraput,Bolangir,Kendujhar".split(","),
 "Punjab": "Ludhiana,Amritsar,Jalandhar,Patiala,Bathinda,Sahibzada Ajit Singh Nagar,Hoshiarpur,Gurdaspur,Pathankot,Moga,Firozpur,Sangrur,Kapurthala,Rupnagar,Faridkot".split(","),
 "Rajasthan": "Jaipur,Jodhpur,Udaipur,Kota,Ajmer,Bikaner,Alwar,Bharatpur,Bhilwara,Sikar,Pali,Sri Ganganagar,Chittorgarh,Barmer,Jaisalmer".split(","),
 "Sikkim": "Gangtok,Mangan,Namchi,Gyalshing,Pakyong,Soreng".split(","),
 "Tamil Nadu": "Chennai,Coimbatore,Madurai,Tiruchirappalli,Salem,Tirunelveli,Erode,Vellore,Thoothukudi,Thanjavur,Dindigul,Kanchipuram,Chengalpattu,Tiruppur,Kanniyakumari".split(","),
 "Telangana": "Hyderabad,Rangareddy,Medchal-Malkajgiri,Hanumakonda,Warangal,Karimnagar,Nizamabad,Khammam,Nalgonda,Mahabubnagar,Adilabad,Sangareddy,Siddipet,Suryapet,Mancherial".split(","),
 "Tripura": "West Tripura,South Tripura,North Tripura,Dhalai,Gomati,Khowai,Sepahijala,Unakoti".split(","),
 "Uttar Pradesh": "Lucknow,Kanpur Nagar,Varanasi,Prayagraj,Agra,Meerut,Ghaziabad,Gautam Buddha Nagar,Gorakhpur,Bareilly,Aligarh,Moradabad,Jhansi,Ayodhya,Mathura".split(","),
 "Uttarakhand": "Dehradun,Haridwar,Nainital,Udham Singh Nagar,Almora,Pauri Garhwal,Tehri Garhwal,Chamoli,Pithoragarh,Uttarkashi,Rudraprayag,Bageshwar,Champawat".split(","),
 "West Bengal": "Kolkata,Howrah,Hooghly,Paschim Bardhaman,Purba Bardhaman,North 24 Parganas,South 24 Parganas,Nadia,Murshidabad,Darjeeling,Purulia,Birbhum,Malda,Jalpaiguri,Bankura".split(","),
 "Andaman and Nicobar Islands": "South Andaman,North and Middle Andaman,Nicobar".split(","),
 "Chandigarh": "Chandigarh".split(","),
 "Dadra and Nagar Haveli and Daman and Diu": "Dadra and Nagar Haveli,Daman,Diu".split(","),
 "Delhi": "Central Delhi,New Delhi,East Delhi,West Delhi,North Delhi,South Delhi,North East Delhi,North West Delhi,South East Delhi,South West Delhi,Old Delhi,Dwarka,Rohini,Saket,Karol Bagh,Lajpat Nagar,Janakpuri,Pitampura,Shahdara,Narela".split(","),
 "Jammu and Kashmir": "Jammu,Srinagar,Anantnag,Baramulla,Budgam,Kathua,Udhampur,Pulwama,Kupwara,Rajouri,Poonch,Doda,Samba,Reasi,Kulgam".split(","),
 "Ladakh": "Leh,Kargil".split(","),
 "Lakshadweep": "Kavaratti,Agatti,Andrott,Minicoy,Amini".split(","),
 "Puducherry": "Puducherry,Karaikal,Mahe,Yanam".split(","),
}
STATES = dict(sorted(STATES.items()))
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
    create table if not exists history(ticket text, status text, at text);
    create table if not exists complaints(id integer primary key, ticket text, phone text, email text, kind text, detail text);
    """)
    if "state" not in [r[1] for r in c.execute("pragma table_info(tickets)")]:
        c.execute("alter table tickets add column state text")

@app.context_processor
def common():
    return dict(SERVICES=SERVICES, TYPES=TYPES, STATES=STATES, STATUSES=STATUSES)

def log(code, status):
    now = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%d %b %Y, %I:%M %p")
    db().execute("insert into history values(?,?,?)", (code, status, now))

def closed_times():
    return dict(db().execute("select ticket, at from history where status='Closed' order by rowid").fetchall())

def tech_key(t): return (t["tech_phone"] or t["tech"]).strip().lower()

def trust_scores():
    groups = {}
    for t in db().execute("select * from tickets where tech != ''").fetchall():
        groups.setdefault(tech_key(t), []).append(t)
    comp, closed = db().execute("select * from complaints").fetchall(), closed_times()
    return {k: (v[-1]["tech"], fair.trust(v, comp, closed, SERVICES)) for k, v in groups.items()}

def check_bill(t): return fair.bill(t["price"], t["extra"], SERVICES[t["service"]][3].values())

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
        if not all(v[k] for k in v if k != "email") or not s or v["type"] not in TYPES: error = "Please fill in all required details."
        elif not valid_phone(v["phone"]): error = "Enter a valid 10-digit mobile number."
        elif v["city"] not in STATES.get(v["state"], []): error = "Please select a state and city."
        else:
            parts = [p for p in f.getlist("parts") if p in s[3]]
            v.update(code="FX" + secrets.token_hex(3).upper(), parts=", ".join(parts),
                     price=s[2][TYPES.index(v["type"])] + sum(s[3][p] for p in parts),
                     priority="High" if fair.danger(v["problem"]) else ml.urgency.predict(v["problem"])[0] or "Normal")
            db().execute(f"insert into tickets({','.join(v)}) values({','.join(':'+k for k in v)})", v); log(v["code"], "Registered"); db().commit()
            return redirect(url_for("ticket", code=v["code"], phone=v["phone"]))
    return render_template("book.html", error=error, f=f, pick=f.get("service") or request.args.get("service", "ac"))

def find(code, phone):
    return db().execute("select * from tickets where code=? and phone=?", (code.strip().upper(), phone.strip())).fetchone()

@app.route("/track")
def ticket():
    code, phone = request.args.get("code", ""), request.args.get("phone", "")
    t = find(code, phone) if code else None
    times = dict(db().execute("select status, at from history where ticket=? order by rowid", (t["code"],)).fetchall()) if t else {}
    info = {}
    if t:
        info = dict(fairness=check_bill(t), warning=fair.danger(t["problem"], t["service"]),
                    trust=trust_scores().get(tech_key(t), (None, None))[1] if t["tech"] else None)
    return render_template("ticket.html", **info, times=times, t=t, searched=bool(code))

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
        return redirect(url_for("home", msg="Complaint not saved: enter a valid mobile number, email and details."))
    db().execute("insert into complaints(ticket,phone,email,kind,detail) values(?,?,?,?,?)",
                 (f.get("ticket","")[:20], phone, email, f.get("kind","")[:50], detail)); db().commit()
    return redirect(url_for("home", msg="Your complaint has been registered."))

@app.post("/assistant")
def assistant():
    q = str((request.get_json(silent=True) or {}).get("q", ""))[:300]
    low = q.lower()
    key, conf = ml.service.predict(q)
    if "track" in low: return jsonify(a="Open Track in the menu and enter your ticket ID and mobile number.")
    if "complaint" in low or "overcharg" in low: return jsonify(a="Click the Complaint button on the right side.")
    if not key or conf < 35: return jsonify(a="Tell me the appliance and the problem, for example: AC not cooling.")
    name, _, p, _ = SERVICES[key]
    return jsonify(a=f"Detected service: {name}. Service ₹{p[0]}, Repair ₹{p[1]}, Installation ₹{p[2]}. Parts are extra.", service=key)

@app.post("/suggest")
def suggest():
    q = str((request.get_json(silent=True) or {}).get("q", ""))[:500]
    key, conf = ml.service.predict(q)
    return jsonify(service=key, conf=conf, warning=fair.danger(q, key), priority="High" if fair.danger(q) else ml.urgency.predict(q)[0] or "Normal")

@app.route("/admin", methods=["GET", "POST"])
def admin():
    pw = os.environ.get("ADMIN_PASSWORD")
    a = request.authorization
    if not pw: return "Set the ADMIN_PASSWORD environment variable in Render.", 403
    if not a or not secrets.compare_digest((a.password or "").encode(), pw.encode()):
        return Response("Login required", 401, {"WWW-Authenticate": 'Basic realm="admin"'})
    if request.method == "POST":
        if urlparse(request.headers.get("Origin", "")).netloc != request.host: abort(403)
        f = request.form
        if f.get("status") not in STATUSES: abort(400)
        old = db().execute("select * from tickets where id=?", (f.get("id", type=int),)).fetchone()
        if not old: abort(404)
        status, tech = f["status"], f.get("tech", "").strip()
        if status == "Registered" and tech: status = "Technician Assigned"
        db().execute("update tickets set status=?,tech=?,tech_phone=?,visit=?,fix=?,extra=? where id=?",
            (status, tech, f.get("tech_phone",""), f.get("visit",""), f.get("fix",""), max(f.get("extra", 0, type=int), 0), old["id"]))
        if status != old["status"]: log(old["code"], status)
        db().commit()
        return redirect(url_for("admin"))
    return render_template("admin.html", scores=trust_scores(), check_bill=check_bill, rows=db().execute("select * from tickets order by id desc").fetchall(),
        complaints=db().execute("select * from complaints order by id desc").fetchall())

@app.route("/advisor")
def advisor():
    a, result, error = request.args, None, None
    if a:
        key, age, cost, n = a.get("service"), a.get("age", type=int), a.get("cost", type=int), a.get("breakdowns", type=int)
        if key in fair.NEW and all(x is not None and 0 <= x <= 1000000 for x in (age, cost, n)):
            result = fair.advise(key, age, cost, n)
        else: error = "Enter valid numbers in all fields."
    return render_template("advisor.html", result=result, error=error, items=fair.NEW)

@app.route("/health")
def health():
    phone, codes = request.args.get("phone", "").strip(), request.args.get("codes", "")
    cards, closed = [], closed_times()
    now = datetime.now(timezone(timedelta(hours=5, minutes=30))).replace(tzinfo=None)
    for code in dict.fromkeys(c.strip().upper() for c in codes.split(",")[:10] if c.strip()):
        t = find(code, phone)
        if t:
            due = fair.next_service(t["service"], closed[code], now) if t["status"] == "Closed" and code in closed else None
            cards.append((t, due))
    return render_template("health.html", cards=cards, searched=bool(codes))

if __name__ == "__main__":
    app.run()
