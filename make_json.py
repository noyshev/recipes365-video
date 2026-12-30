"""ממיר שורת מתכון מ-Recipes_DB (כפי ש-Make שולח) לקובץ recipe.json שהסקריפט recipe_video.py מקבל.
שימוש: python3 make_json.py payload.json recipe.json"""
import json, sys, re

def fail(reason):
    """עוצר בלי להפיק סרטון, ושומר את הסיבה כדי שתישלח ל-Make."""
    open("error.txt", "w", encoding="utf-8").write(reason)
    raise SystemExit("לא מפיקים סרטון: " + reason)

def minutes(v):
    """זמן הכנה בדקות: 90, '90 דקות', '1:30', 'שעה וחצי', 'שעתיים', '2 שעות ו-15 דקות'. 0 = לא ידוע, השורה לא תוצג."""
    t = str(v or "").strip()
    m = re.fullmatch(r"(\d+):(\d{2})(?::\d{2})?", t)
    if m: return int(m.group(1)) * 60 + int(m.group(2))
    h = re.search(r"(\d+(?:\.\d+)?)\s*שעות", t)
    total = float(h.group(1)) * 60 if h else 120 if "שעתיים" in t else 60 if re.search(r"(?<!חצי )(?<!רבע )שעה", t) else 0
    if total and "וחצי" in t: total += 30
    if total and "ורבע" in t: total += 15
    if not total and "חצי שעה" in t: total = 30
    if not total and "רבע שעה" in t: total = 15
    rest = t[h.end():] if h else t
    m = re.search(r"\d+(?:\.\d+)?", rest)
    return total + (float(m.group()) if m else 0)

ALSO = {"עוף", "צ'ילי", "שום", "קארי", "קוקוס", "טופו", "מקרוני", "פטה", "שומשום", "סויה", "אורז"}      # מילה שנייה שמספיקה לזיהוי ("פלפלי צ'ילי")
SKIP = {"שיני", "שן", "צרור", "חבילת", "פחית", "קופסת", "מעט", "חופן", "גבעולי", "גבעול", "עלי", "רסק", "מיקס", "קוביות", "נתח", "נתחי", "פילה", "דפי", "גפרורי", "חצאי", "משחת", "מחית", "ממרח", "תמצית", "ראש", "גביע", "שקית", "זרעי", "גרגרי", "גרעיני", "רוטב", "אינסטנט", "אבקת", "גרידת", "מיץ"}   # לא שם המצרך עצמו

def norm(t): return str(t or "").replace("׳", "'").replace("’", "'").replace("״", '"')

# מילים אחרות שבהן שלב מזכיר את המצרך
SYNONYM = [("בקר|אונטריב|סטייק|אנטריקוט|כבש|טלה|אסאדו", "בשר|בקר|נתח"), ("פרגי|שוקי|כרעי|חזה עוף|כנפי|הודו", "עוף|שוקי|פרגי|נתחי"), ("לברק|טילאפיה|דניס|אמנון|דג", "דג(?!נ)"),
           ("תפוחי אדמה|תפוח אדמה", "תפוחי? אדמה"), ("^ביצ", "חלבונ|חלמונ|ביצ"), ("^חלבונ|^חלמונ", "חלבונ|חלמונ|ביצ"), ("משחת עגבניות|רסק עגבניות", "עגבני|רסק"), ("חריף|צ'ילי", "חריף|צ'ילי"), ("מים|ציר|מרק עוף", "ציר|מרק עוף")]
VEG = "גזר|קישוא|בצל|פלפל (?!שחור)|פלפלים|פלפל$|ברוקולי|כרובית|כרוב|סלרי|תפוחי אדמה|בטט|מלפפו|עגבני(?!ות מרוסקות)|פטריות|חציל|חסה|תרד|כריש|מנגולד|אפונה|תירס|שעועית ירוקה|קולורבי|דלעת"
DOUGH = "קמח|שמרים|סוכר|שמן|חמאה|מלח|ביצ|יוגורט|אבקת אפייה|חלמונ|שמנת|סולת|^מים|קקאו"

def mentioned(name, text):
    """האם המצרך מוזכר בטקסט השלב, גם עם אות שימוש (בחמאה) או בצורת יחיד/רבים (ביצה/ביצים)."""
    name, text = norm(name).split(",")[0].strip(), norm(text)          # "פרגיות, חתוכות לרצועות" -> "פרגיות"
    if not name: return False
    if "פלפל שחור" in name: return bool(re.search("פלפל שחור|מלח,? ו?פלפל|סוכר ופלפל", text))
    text = re.sub("פלפל שחור|מלח,? ו?פלפל", "מלח", text).replace("שמן זית", "שמן") if not name.startswith("מלח") else text      # "שמן זית" אינו זיתים
    for pattern, words in SYNONYM:
        if re.search(pattern, name) and re.search(r"(?<![א-ת])[והבלמשכ]{0,3}(" + words + ")", text): return True
    for alt in name.split(" או "):
        ws = [w for w in alt.split() if w not in SKIP] or alt.split()
        if not ws: continue
        for w in ws[:1] + [x for x in ws[1:] if x in ALSO]:      # "שוקי עוף": גם "שוקיים" וגם "עוף"
            stem = re.sub(r"(ים|ות|ה)$", "", w)
            if len(stem) < 3: stem = w
            if re.search(r"(?<![א-ת])[והבלמשכ]{0,3}" + re.escape(stem), text): return True
    return name.split()[0] == "מלח" and "ממליח" in text

def timer(text):
    """משך הזמן בשלב, כפי שיוצג בסרטון: '10 דקות', '3-5 דקות', 'חצי שעה'."""
    m = re.search(r"(\d+(?:\s*[-–]\s*\d+)?)\s*(דקות|שעות)", text)
    if m: return re.sub(r"\s*[-–]\s*", "-", m.group(1)) + " " + m.group(2)
    m = re.search(r"(?<![א-ת])ל?(חצי שעה|רבע שעה|שעתיים|שעה)(?![א-ת])", text)
    return m.group(1) if m else None

p = json.load(open(sys.argv[1], encoding="utf-8"))
if not isinstance(p, dict) or not str(p.get("name") or "").strip(): fail("המתכון לא נמצא בגיליון, או שחסר לו שם")
ings = p.get("ingredients_json") or "[]"
try: ings = json.loads(ings) if isinstance(ings, str) else ings
except ValueError: fail("העמודה ingredients_json לא כתובה כ-JSON תקין")
if not isinstance(ings, list) or not all(isinstance(i, dict) for i in ings): fail("ingredients_json צריך להיות רשימה של מצרכים עם name, quantity, unit")
if not any(i.get("name") for i in ings): fail("אין אף מצרך ב-ingredients_json")
titles = [t.strip() for t in str(p.get("video_titles") or "").split("|")]
caps = [c.strip() for c in str(p.get("video_captions") or "").split("|")]
if len(titles) != 5 or len(caps) != 5: fail(f"צריך בדיוק 5 כותרות ו-5 כיתובים מופרדים ב-|, נמצאו {len(titles)} כותרות ו-{len(caps)} כיתובים")

names = [i["name"] for i in ings if i.get("name")]
texts = [t + " " + c for t, c in zip(titles, caps)]
loose = [n for n in names if not any(mentioned(n, x) for x in texts)]       # מצרכים שאף שלב לא מזכיר בשמם ("מערבבים את חומרי המילוי")
GROUP = r"חומרי|מצרכי|מרכיבי|המרכיבים|החומרים|המצרכים|מילוי|מלית|תערובת|בלילה|בצק|מרינד|רוטב|ירקות|תבלינים"

steps = []
for t, c in zip(titles, caps):
    text = t + " " + c
    used = [i["name"] for i in ings if i.get("name") and mentioned(i["name"], text)]
    if re.search("(מצרכי|מרכיבי|חומרי) הבצק", text):                                        # "לשים את מצרכי הבצק"
        used += [n for n in names if re.search(DOUGH, norm(n)) and n not in used]; loose = [n for n in loose if n not in used]
    elif re.search("כל (המצרכים|החומרים|המרכיבים)", text):
        used += [n for n in names if n not in used]; loose = []
    elif loose and ("שאר המצרכים" in text or (not used and re.search(GROUP, text) or re.search("חומרי|מצרכי|מרכיבי|המרכיבים|החומרים|המצרכים", text)) and not re.search("מוסיפ|יוצק", t)):
        used += [n for n in loose if n != "מים"]; loose = []
    if re.search(r"(?<![א-ת])ו?ה?ירקות", text) and not any(re.search(VEG, norm(n)) for n in used):      # "מוסיפים את הירקות"
        used += [n for n in names if re.search(VEG, norm(n)) and n not in used]
    steps.append({"title": t, "narration": c, "caption": c,
                  "ingredients": ", ".join(n.split(",")[0].strip() for n in used) or "אין",
                  "timer": timer(c)})

out = {"id": p.get("recipe_id") or "recipe", "name": p["name"],
       "servings": p.get("servings") or "לא צוין",
       "total_minutes": minutes(p.get("prep_minutes")),
       "ingredients": [{"name": i["name"], "qty": i.get("quantity") or "לפי הטעם", "unit": i.get("unit", "")}
                       for i in ings if i.get("name")],
       "steps": steps}
json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("steps:", len(steps), "ingredients:", len(out["ingredients"]))
