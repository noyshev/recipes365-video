"""ממיר שורת מתכון מ-Recipes_DB (כפי ש-Make שולח) לקובץ recipe.json שהסקריפט recipe_video.py מקבל.
שימוש: python3 make_json.py payload.json recipe.json"""
import json, sys, re

def num(v):
    m = re.search(r"\d+(\.\d+)?", str(v or ""))
    return float(m.group()) if m else 0          # 0 = לא ידוע, השורה לא תוצג בסרטון

p = json.load(open(sys.argv[1], encoding="utf-8"))
ings = json.loads(p.get("ingredients_json") or "[]")
titles = [t.strip() for t in str(p.get("video_titles", "")).split("|")]
caps = [c.strip() for c in str(p.get("video_captions", "")).split("|")]

steps = []
for t, c in zip(titles, caps):
    text = t + " " + c
    used = [i["name"] for i in ings if i.get("name") and i["name"].split()[0] in text]
    tm = re.search(r"(\d+)\s*(?:-\s*\d+\s*)?דקות", c)
    steps.append({"title": t, "narration": c, "caption": c,
                  "ingredients": ", ".join(used) or "אין",
                  "timer": int(tm.group(1)) if tm else None})

out = {"id": p["recipe_id"], "name": p["name"],
       "servings": p.get("servings") or "לא צוין",
       "total_minutes": num(p.get("prep_minutes")),
       "ingredients": [{"name": i["name"], "qty": i.get("quantity") or "לפי הטעם", "unit": i.get("unit", "")}
                       for i in ings if i.get("name")],
       "steps": steps}
json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("steps:", len(steps), "ingredients:", len(out["ingredients"]))
