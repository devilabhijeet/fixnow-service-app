"""Small Naive Bayes text classifier written in plain Python."""
import math, re
from collections import Counter, defaultdict

def words(t):
    return re.findall(r"\w+", t.lower())

class NaiveBayes:
    def __init__(self, data):
        self.counts, self.docs, self.vocab = defaultdict(Counter), Counter(), set()
        for label, lines in data.items():
            for line in lines.split("|"):
                w = words(line)
                self.counts[label].update(w); self.docs[label] += 1; self.vocab.update(w)

    def predict(self, text):
        w = [x for x in words(text) if x in self.vocab]
        if not w:
            return None, 0
        score = {}
        for c in self.docs:
            total = sum(self.counts[c].values()) + len(self.vocab)
            score[c] = math.log(self.docs[c]) + sum(math.log((self.counts[c][x] + 1) / total) for x in w)
        top = max(score.values())
        best = max(score, key=score.get)
        return best, round(100 / sum(math.exp(v - top) for v in score.values()))

service = NaiveBayes({
 "ac": "ac not cooling|ac thanda nahi kar raha|ac water leaking|ac gas refill|split ac noise|window ac band hai|ac install karna hai|ac se pani gir raha",
 "fridge": "fridge not cooling|refrigerator ice problem|fridge thanda nahi|freezer not working|fridge compressor noise|fridge ka darwaza kharab",
 "washing": "washing machine not spinning|washing machine drain problem|kapde dhone ki machine kharab|washer vibration noise|washing machine water not coming|dryer not working",
 "tv": "tv no display|television screen black|tv sound nahi aa raha|led tv lines on screen|tv wall mount install|tv on nahi ho raha",
 "ro": "ro water purifier leaking|ro filter change|purifier pani nahi de raha|water taste bad ro|ro membrane service|aquaguard not working",
 "geyser": "geyser not heating|geyser pani garam nahi|water heater leaking|geyser install|geyser thermostat problem|geyser se current",
 "electric": "fan not working|switch board spark|wiring short circuit|light nahi jal rahi|mcb trip ho raha|pankha slow chal raha|socket kharab",
 "plumbing": "tap leaking|pipe burst|bathroom drain blocked|nal se pani tapak raha|toilet flush kharab|sink jam|water tank pipe",
})
urgency = NaiveBayes({
 "High": "spark|current lag raha|short circuit|smoke coming|burning smell|jal gaya|pipe burst|flooding|shock|aag|dhuan",
 "Normal": "not cooling|service karna hai|install karna hai|filter change|noise problem|slow chal raha|general checkup|kharab hai",
})
mood = NaiveBayes({
 "Positive": "good service|very nice work|technician was polite|bahut accha kaam|excellent fast|happy satisfied|time par aaya|badhiya",
 "Negative": "bad service|very rude|overcharge kiya|kharab kaam|late aaya|not fixed|problem still there|bekar|paisa zyada liya",
})
