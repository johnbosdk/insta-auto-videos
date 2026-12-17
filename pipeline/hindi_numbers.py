"""Numbers in Hindi words, for what the voice reads (captions keep the digits).

The free voices read digits in English ("27" -> "twenty seven") even in the middle of a Hindi line, so every
number in a Hindi or Hinglish line is turned into Hindi words before it is spoken:

    5 बजकर 27 पर      -> पाँच बजकर सत्ताईस पर          1903 में  -> उन्नीस सौ तीन में
    5:27              -> पाँच बजकर सत्ताईस मिनट         2021      -> दो हज़ार इक्कीस
    91.6 प्रतिशत      -> इक्यानवे दशमलव छह प्रतिशत      1,20,000  -> एक लाख बीस हज़ार
    22वीं             -> बाईसवीं                        10-15     -> दस से पंद्रह
"""
import re

UPTO_100 = (
    "शून्य एक दो तीन चार पाँच छह सात आठ नौ दस "
    "ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस "
    "इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस "
    "इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस चालीस "
    "इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास "
    "इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ "
    "इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर "
    "इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उन्यासी अस्सी "
    "इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे "
    "इक्यानवे बानवे तिरानवे चौरानवे पचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे सौ"
).split()
assert len(UPTO_100) == 101

UNITS = {"km": "किलोमीटर", "kg": "किलो", "cm": "सेंटीमीटर", "mm": "मिलीमीटर", "°C": "डिग्री सेल्सियस",
         "°": "डिग्री", "km/h": "किलोमीटर प्रति घंटा", "GB": "जीबी", "MB": "एमबी"}


def words(n):
    """Whole number in Indian-system Hindi words: 916 -> नौ सौ सोलह, 120000 -> एक लाख बीस हज़ार."""
    if n < 0:
        return "माइनस " + words(-n)
    if n <= 100:
        return UPTO_100[n]
    out = []
    crore, n = divmod(n, 10 ** 7)
    lakh, n = divmod(n, 10 ** 5)
    thousand, n = divmod(n, 1000)
    hundred, rest = divmod(n, 100)
    if crore:
        out += [words(crore), "करोड़"]
    if lakh:
        out += [UPTO_100[lakh], "लाख"]
    if thousand:
        out += [UPTO_100[thousand], "हज़ार"]
    if hundred:
        out += [UPTO_100[hundred], "सौ"]
    if rest:
        out.append(UPTO_100[rest])
    return " ".join(out)


def year(n):
    """1903 -> उन्नीस सौ तीन (how years before 2000 are said); later years read as plain numbers."""
    if 1100 <= n <= 1999:
        h, r = divmod(n, 100)
        return f"{UPTO_100[h]} सौ" + (f" {UPTO_100[r]}" if r else "")
    return words(n)


def decimal(whole, frac):
    if frac == "5" and whole in ("1", "2"):
        return "डेढ़" if whole == "1" else "ढाई"
    return f"{words(int(whole))} दशमलव " + " ".join(UPTO_100[int(d)] for d in frac)


def spell(text, lang="hi"):
    """Every digit in `text` becomes Hindi words. Text with no digits comes back unchanged."""
    if not re.search(r"\d", text):
        return text
    pct = "परसेंट" if lang == "hinglish" else "प्रतिशत"
    text = re.sub(r"~\s*(?=\d)", "करीब ", text)                                  # ~7:15 -> करीब ...
    text = re.sub(r"(?<=\d),(?=\d{2,3}\b)", "", text)                           # 1,20,000 / 1,200
    text = re.sub(r"(?<=\d),(?=\d{2,3}(?:,|\D|$))", "", text)
    text = re.sub(r"\b(\d{1,2}):(\d{2})\b",
                  lambda m: f"{words(int(m.group(1)))} बजे" if m.group(2) == "00"
                  else f"{words(int(m.group(1)))} बजकर {words(int(m.group(2)))} मिनट", text)
    text = re.sub(r"(\d+)\s*[-–]\s*(\d+)", r"\1 से \2", text)                  # 10-15 -> 10 से 15
    for u in sorted(UNITS, key=len, reverse=True):                              # 35 km -> 35 किलोमीटर
        text = re.sub(rf"(\d)\s*{re.escape(u)}(?![A-Za-z])", rf"\1 {UNITS[u]}", text)
    text = re.sub(r"(\d+(?:\.\d+)?)\s*%", rf"\1 {pct}", text)
    text = re.sub(r"(\d+)\.(\d+)", lambda m: decimal(m.group(1), m.group(2)), text)
    text = re.sub(r"(?<![\d.])(\d{4})(?![\d.])", lambda m: year(int(m.group(1))), text)
    text = re.sub(r"\d+", lambda m: words(int(m.group(0))), text)
    return re.sub(r"\s{2,}", " ", text)


if __name__ == "__main__":
    for t in ("आज सूरज 5 बजकर 27 पर ढलेगा।", "करीब 91.6 प्रतिशत। यानी हज़ार में 916!", "22 बटा 24", "1903 में",
              "1969 में, 2021 में?", "सिर्फ़ 120 फ़ीट", "सबसे लंबी 59 सेकंड", "~7:15 पर", "5:00", "1,20,000 लोग",
              "10-15 मिनट", "35 km", "22वीं सदी", "2.5 घंटे", "50% लोग", "0 डिग्री", "3.14"):
        print(f"{t:40s} -> {spell(t, 'hi')}")
