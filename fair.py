"""FairFix: transparent rule-based checks (not trained ML models)."""
import re
from datetime import datetime, timedelta

# Demo values: appliance -> (expected life in years, price of a new one in rupees)
NEW = {"ac": (10, 35000), "fridge": (12, 22000), "washing": (10, 18000), "tv": (8, 20000), "ro": (7, 12000), "geyser": (8, 8000)}
SERVICE_MONTHS = {"ac": 6, "fridge": 12, "washing": 6, "tv": 12, "ro": 3, "geyser": 12, "electric": 12, "plumbing": 12}
DANGER = r"\b(spark\w*|smoke|smoking|burning|shock\w*|current lag\w*|gas leak\w*|gas smell|fire|short circuit|burst|flood\w*|aag|dhuan)\b"
FMT = "%d %b %Y, %I:%M %p"

def danger(text, service=""):
    if not re.search(DANGER, text.lower()):
        return None
    if service == "plumbing":
        return "Close the main water valve and keep electrical items away from water."
    return "Switch off the power at the MCB, do not touch the appliance and keep people away. For fire, call 112."

def bill(price, extra, parts_prices):
    """Compare extra charges with the estimate and the service's costliest listed part."""
    top = max(parts_prices)
    if extra <= price * 0.2:
        return "Green", "Extra charges are within 20% of the estimate."
    if extra <= top:
        return "Yellow", f"Extra charges are above 20% of the estimate but within the costliest listed part (₹{top}). Ask for an itemised bill."
    return "Red", f"Extra charges are higher than the costliest listed part (₹{top}). Please verify before paying."

def trust(tickets, complaints, closed_at, services):
    """Score out of 100 for one technician's tickets."""
    done = [t for t in tickets if t["status"] == "Closed"]
    codes = {(t["code"], t["phone"]) for t in tickets}
    comp = len({c["ticket"].upper() for c in complaints if (c["ticket"].upper(), c["phone"]) in codes})
    if not done and not comp:
        return None
    ratings = [t["rating"] for t in done if t["rating"]]
    negative = sum(t["mood"] == "Negative" for t in done)
    late = sum(bool(t["fix"]) and t["code"] in closed_at and
               datetime.strptime(closed_at[t["code"]], FMT) > datetime.fromisoformat(t["fix"]) for t in done)
    red = sum(bill(t["price"], t["extra"], services[t["service"]][3].values())[0] == "Red" for t in done)
    score = 100 - (5 - sum(ratings) / len(ratings) if ratings else 0) * 12 - negative * 5 - late * 7 - comp * 10 - red * 8
    return dict(score=max(0, min(100, round(score))), jobs=len(done), late=late, complaints=comp, red=red)

def advise(key, age, cost, breakdowns):
    life, new = NEW[key]
    points = min(age / life, 1.5) * 40 + min(cost / new, 1) * 80 + min(breakdowns, 5) * 8
    verdict = "Replace" if points >= 70 or cost > new / 2 else "Think before repairing" if points >= 45 else "Repair"
    why = [f"Age is {age} years against an expected life of about {life} years.",
           f"Repair cost is {round(100 * cost / new)}% of a new unit (about ₹{new}).",
           f"Breakdowns in the last year: {breakdowns}."]
    return verdict, min(100, round(points)), why

def next_service(key, closed_text, now):
    due = datetime.strptime(closed_text, FMT) + timedelta(days=30 * SERVICE_MONTHS[key])
    return due.strftime("%d %b %Y"), due < now
