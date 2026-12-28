"""ממיר שורת מתכון מ-Recipes_DB (כפי ש-Make שולח) לקובץ recipe.json שהסקריפט recipe_video.py מקבל.
שימוש: python3 make_json.py payload.json recipe.json"""
import json, sys, re

def num(v):
    m = re.search(r"\d+(\.\d+)?", str(v or ""))
    return float(m.group()) if m else 0          # 0 = לא ידוע, השורה לא תוצג בסרטון

SKIP = {"שיני", "שן", "צרור", "חבילת", "פחית", "קופסת", "מעט", "חופן", "גבעולי", "עלי", "רסק"}   # לא שם המצרך עצמו

def mentioned(name, text):
    """האם המצרך מוזכר בטקסט השלב, גם עם אות שימוש (בחמאה) או בצורת יחיד/רבים (ביצה/ביצים)."""
    for alt in name.split(" או "):
        ws = [w for w in alt.split() if w not in SKIP] or alt.split()
        if not ws: continue
        for w in ws[:1] + [x for x in ws[1:] if x == "עוף"]:      # "שוקי עוף": גם "שוקיים" וגם "עוף"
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
ings = json.loads(p.get("ingredients_json") or "[]")
titles = [t.strip() for t in str(p.get("video_titles", "")).split("|")]
caps = [c.strip() for c in str(p.get("video_captions", "")).split("|")]

steps = []
for t, c in zip(titles, caps):
    text = t + " " + c
    used = [i["name"] for i in ings if i.get("name") and mentioned(i["name"], text)]
    steps.append({"title": t, "narration": c, "caption": c,
                  "ingredients": ", ".join(used) or "אין",
                  "timer": timer(c)})

out = {"id": p["recipe_id"], "name": p["name"],
       "servings": p.get("servings") or "לא צוין",
       "total_minutes": num(p.get("prep_minutes")),
       "ingredients": [{"name": i["name"], "qty": i.get("quantity") or "לפי הטעם", "unit": i.get("unit", "")}
                       for i in ings if i.get("name")],
       "steps": steps}
json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("steps:", len(steps), "ingredients:", len(out["ingredients"]))
