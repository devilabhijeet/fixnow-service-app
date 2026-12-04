from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

DATA = [
    ("ac not cooling properly", "AC Repair"),
    ("ac gas leak water dripping", "AC Repair"),
    ("split ac makes noise and not starting", "AC Repair"),
    ("ac ki cooling kam hai", "AC Repair"),
    ("ac install karna hai", "AC Repair"),
    ("washing machine not spinning", "Washing Machine"),
    ("washing machine water not draining", "Washing Machine"),
    ("washing machine drum noise", "Washing Machine"),
    ("washing machine start nahi ho rahi", "Washing Machine"),
    ("washer door lock problem", "Washing Machine"),
    ("fridge not cooling", "Refrigerator"),
    ("refrigerator freezer ice jam", "Refrigerator"),
    ("fridge water leaking", "Refrigerator"),
    ("fridge ki cooling nahi ho rahi", "Refrigerator"),
    ("refrigerator compressor noise", "Refrigerator"),
    ("ceiling fan slow speed", "Fan"),
    ("fan not rotating", "Fan"),
    ("fan makes noise capacitor problem", "Fan"),
    ("pankha chalta nahi hai", "Fan"),
    ("table fan regulator issue", "Fan"),
    ("tap leaking water", "Plumbing"),
    ("pipe leakage in bathroom", "Plumbing"),
    ("toilet flush not working", "Plumbing"),
    ("sink drain blocked", "Plumbing"),
    ("nal se paani tapak raha hai", "Plumbing"),
    ("cctv camera installation", "CCTV"),
    ("cctv camera not recording", "CCTV"),
    ("dvr no display camera offline", "CCTV"),
    ("security camera lagwana hai", "CCTV"),
    ("camera night vision not working", "CCTV"),
    ("tv screen not turning on", "TV"),
    ("led tv no picture only sound", "TV"),
    ("tv display lines panel problem", "TV"),
    ("tv ka remote aur sound issue", "TV"),
    ("smart tv wifi not connecting", "TV"),
    ("switch board sparking", "Electrician"),
    ("wiring short circuit", "Electrician"),
    ("mcb keeps tripping", "Electrician"),
    ("light not working new socket", "Electrician"),
    ("bijli ka switch kharab hai", "Electrician"),
]

_texts = [t for t, _ in DATA]
_labels = [c for _, c in DATA]

_model = make_pipeline(
    TfidfVectorizer(ngram_range=(1, 2)),
    LogisticRegression(max_iter=1000),
)
_model.fit(_texts, _labels)

CATEGORIES = sorted(set(_labels))


def predict_category(text):
    return _model.predict([text.lower()])[0]
