"""תבנית סרטון מתכון קבועה (1080x1920, 5 שלבים). שימוש: python3 recipe_video.py recipe.json  (או: python3 recipe_video.py R001 מתוך הטבלה). דורש: Pillow, ffmpeg; openpyxl רק למצב טבלה."""

import sys, os, shutil, importlib.util, re
_miss = [pip for pip, mod in (("pillow","PIL"),) if importlib.util.find_spec(mod) is None]
FFMPEG = shutil.which("ffmpeg")
if not FFMPEG:
    if importlib.util.find_spec("imageio_ffmpeg") is None: _miss.append("imageio-ffmpeg")
    else:
        import imageio_ffmpeg; FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
if _miss:
    raise SystemExit("חסרות חבילות. מריצים בטרמינל:\n    pip install " + " ".join(_miss) + "\nואז מריצים שוב את אותה פקודה.")

from PIL import Image, ImageDraw, ImageFont, features
import math, os
RAQM = features.check("raqm") and not os.environ.get("RECIPE_NO_RAQM")   # Hebrew layout engine; if missing we reorder the text ourselves
_LTR = r"[A-Za-z0-9.%:/+\-×,]+"
def _vis(text):
    """fallback right-to-left: reverse word order and the letters inside Hebrew runs; numbers/Latin keep their order."""
    out = []
    for tok in text.split(" "):
        runs = re.findall(_LTR + r"|[^A-Za-z0-9.%:/+\-×,]+", tok)
        parts = [r if re.fullmatch(_LTR, r) and not r.strip(",") == "" and not r in (",",) else r[::-1] for r in runs]
        out.append("".join(parts[::-1]))
    return " ".join(out[::-1])
def _len(font, text):
    return font.getlength(text, direction="rtl", language="he") if RAQM else font.getlength(_vis(text))

W, H, S = 1080, 1920, 2   # output size, supersampling
import glob
_C = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf","/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
      "/usr/share/fonts/truetype/noto/NotoSansHebrew-Bold.ttf","/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
      "C:/Windows/Fonts/arialbd.ttf","/Library/Fonts/Arial Bold.ttf","/System/Library/Fonts/Supplemental/Arial Bold.ttf"]
_F = [p for p in _C if os.path.exists(p)] or glob.glob("/usr/share/fonts/**/*Bold*.ttf", recursive=True)
assert _F, "לא נמצא גופן עם עברית (חסר גופן מודגש)"
FONT = _F[0]

# ---- fixed palette (never changes) ----
CREAM=(255,244,224); WALL=(255,232,200); WOOD=(222,176,124); WOOD_D=(196,150,100)
TEAL=(31,78,95); ORANGE=(244,129,58); RED=(229,83,61); WHITE=(255,255,255)
SKIN=(240,196,160); HAIR=(70,45,40); GREEN=(110,170,90); STEEL=(150,160,170); DARK=(60,60,70)

def f(size): return ImageFont.truetype(FONT, size*S) if RAQM else ImageFont.truetype(FONT, size*S, layout_engine=ImageFont.Layout.BASIC)

def wrap(text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur+" "+w).strip()
        if _len(font, t) <= maxw*S or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def rtext(d, xy, text, font, fill, anchor="ma"):
    if RAQM: d.text((xy[0]*S, xy[1]*S), text, font=font, fill=fill, direction="rtl", language="he", anchor=anchor)
    else: d.text((xy[0]*S, xy[1]*S), _vis(text), font=font, fill=fill, anchor=anchor)

def rr(d, box, r, fill, outline=None, width=0):
    d.rounded_rectangle([v*S for v in box], r*S, fill=fill, outline=outline, width=width*S)

def ell(d, box, fill): d.ellipse([v*S for v in box], fill=fill)
def poly(d, pts, fill): d.polygon([(x*S,y*S) for x,y in pts], fill=fill)
def line(d, pts, fill, w): d.line([(x*S,y*S) for x,y in pts], fill=fill, width=w*S, joint="curve")

def character(d, pose):
    # body (always the same)
    poly(d, [(420,720),(660,720),(700,1010),(380,1010)], WHITE)          # shirt
    poly(d, [(465,760),(615,760),(640,1010),(440,1010)], ORANGE)         # apron
    rr(d, (470,860,610,930), 18, (226,108,40))                           # apron pocket
    rr(d, (508,650,572,730), 20, SKIN)                                   # neck
    ell(d, (450,420,630,520), HAIR)                                      # hair back
    ell(d, (490,350,590,450), HAIR)                                      # bun
    ell(d, (445,455,635,675), SKIN)                                      # face
    poly(d, [(445,520),(540,470),(635,520),(635,490),(540,440),(445,490)], HAIR)  # fringe
    ell(d, (500,550,520,575), DARK); ell(d, (560,550,580,575), DARK)     # eyes
    ell(d, (470,590,505,615), (246,170,150)); ell(d, (575,590,610,615), (246,170,150))  # cheeks
    d.arc([510*S,570*S,570*S,620*S], 20, 160, fill=RED, width=5*S)       # smile

def arm(d, shoulder, hand):
    line(d, [shoulder, hand], WHITE, 46)
    ell(d, (hand[0]-24,hand[1]-24,hand[0]+24,hand[1]+24), SKIN)

def counter(d):
    rr(d, (0,1000,1080,1290), 0, WOOD)
    d.rectangle([0,1000*S,1080*S,1018*S], fill=WOOD_D)

def scene(d, pose):
    # wall tiles
    d.rectangle([0,420*S,1080*S,1000*S], fill=WALL)
    for x in range(0,1080,120):
        d.line([(x*S,420*S),(x*S,1000*S)], fill=(250,220,180), width=2*S)
    for y in range(420,1000,120):
        d.line([(0,y*S),(1080*S,y*S)], fill=(250,220,180), width=2*S)
    character(d, pose)
    counter(d)
    if pose == "chop":
        rr(d, (330,990,750,1050), 14, (240,215,170))                      # board
        ell(d, (480,930,600,1000), (200,120,160))                         # onion
        arm(d, (440,770), (520,930))
        arm(d, (640,770), (640,900))
        poly(d, [(640,880),(790,860),(790,905),(640,915)], STEEL)         # knife
        rr(d, (610,890,650,925), 8, DARK)
    elif pose in ("pan","pot"):
        rr(d, (300,1000,780,1070), 12, DARK)                              # stove
        top = 880 if pose=="pan" else 840
        rr(d, (360,top,700,1010), 30, DARK)                               # pan / pot
        ell(d, (372,top+8,688,top+70), (200,60,40) if pose=="pan" else (240,140,60))  # food
        rr(d, (700,top+20,880,top+50), 14, DARK)                          # handle
        arm(d, (440,770), (560,860))
        arm(d, (640,770), (860,top+35))
        for x in (440,540,640):                                           # steam
            line(d, [(x,top-30),(x-20,top-80),(x+20,top-130),(x,top-180)], (255,255,255), 10)
    elif pose == "serve":
        ell(d, (360,930,720,1020), WHITE); ell(d, (400,935,680,1000), (235,235,235))
        ell(d, (440,925,640,985), (200,60,40))
        arm(d, (440,770), (400,960)); arm(d, (640,770), (680,960))
    else:  # wave
        arm(d, (440,770), (420,980)); arm(d, (640,770), (760,600))

def frame(title, step, total, caption, timer, pose, path):
    img = Image.new("RGB", (W*S, H*S), CREAM)
    d = ImageDraw.Draw(img)
    # title card
    rr(d, (60,70,1020,320), 50, WHITE)
    rr(d, (60,70,1020,320), 50, None, ORANGE, 8)
    rtext(d, (540,100), "מתכון", f(44), ORANGE)
    rtext(d, (540,160), title, f(96), TEAL)
    scene(d, pose)
    # caption card
    rr(d, (60,1320,1020,1680), 50, WHITE); rr(d, (60,1320,1020,1680), 50, None, TEAL, 8)
    if step:
        ell(d, (860,1350,990,1480), ORANGE)
        rtext(d, (925,1372), str(step), f(92), WHITE)
        rtext(d, (925,1490), "שלב", f(34), TEAL)
        tx, tw = 450, 690
    else:
        tx, tw = 540, 860
    font = f(56)
    lines = wrap(caption, font, tw)
    y = 1385 if step else 1385
    for ln in lines[:3]:
        rtext(d, (tx,y), ln, font, TEAL); y += 72
    if timer:
        rr(d, (90,1570,400,1650), 40, ORANGE)
        ell(d, (105,1582,161,1638), WHITE)
        line(d, [(133,1610),(133,1592)], ORANGE, 6); line(d, [(133,1610),(147,1617)], ORANGE, 6)
        rtext(d, (285,1584), f"{timer} דקות", f(40), WHITE)
    # progress dots
    n = total
    for i in range(n):
        cx = 540 + (i-(n-1)/2)*60
        ell(d, (cx-16,1750,cx+16,1782), ORANGE if i+1==step else (235,215,185))
    img = img.resize((W,H), Image.LANCZOS)
    img.save(path)

import sys, os, math, subprocess, shutil
from PIL import Image, ImageDraw

import tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
def _find_xlsx():
    for d in (os.getcwd(), HERE):
        p = os.path.join(d, "recipe_video_template.xlsx")
        if os.path.exists(p): return p
    raise SystemExit("לא נמצא הקובץ recipe_video_template.xlsx ליד הסקריפט")
XLSX = os.environ.get("RECIPE_XLSX")  # נמצא רק כשצריך (מצב טבלה)
OUT_DIR = os.environ.get("RECIPE_OUT") or os.getcwd()
PHASES, FPS_ANIM = 8, 10

# ---------- fixed rule: step title -> picture ----------
RULES = [("oven", ["אופים", "מכניסים לתנור"]), ("season", ["מתבלים"]), ("tray", ["מסדרים"]),
         ("chop", ["קוצצ", "חותכ"]), ("serve", ["מגיש", "מעבירים"]), ("pot", ["מרתיח", "את הפסטה"])]
def pose_for(title): return "pan"
def heating_only(txt, ings, vessel): return vessel in ("pan","pot") and anyof(txt,("מחממים שמן","מחממים מחבת","מחממים ווק","מחממים שכבה","מחממים סיר")) and not [i for i in ings if i[0] not in ("oil","powder","cream","sauce")]
def anyof(t, keys): return any(k in t for k in keys)
CHOP   = ("קוצצ","חותכ","קולפ","מקלפ","מגרר","מגרד","פורס","חוצ","חורצ","פותחים כיס","משפד","קורע","מגלענ","מוציאים את הגלעינ")
SERVE  = ("מגיש","מוזג","בתיאבון","צלחת","מצלחת","כלי הגשה")
FORM   = ("ממלא","מקפל","סוגר","מגלגל","יוצרים","מעצב","צרים","כדורים","קורצ","עוטפ","משטח","מניחים כף")
ROLL   = ("מרדד","רידוד","משטח","פותחים את הבצק")
DOUGHY = ROLL + ("מגלגל","חורצ","מהדק","יוצרים","מחלק","עיגולים","קורצ","מורח","ממלא","חותכ","מכסים במלבן","לישה")
OVEN   = ("אופים","לתנור","בתנור","ואופים","בגריל התנור")
FRY    = ("מטגנ","צולים","צורב","מזהיב","משחימ","מקפיצ","מחבת","ווק","גריל","פלנצ","מאדים","קולים","מקרמל")
HEAT   = FRY + ("מבשל","מרתיח","רותח","מחממ","ממיס","מאדה","חולט","מצמצמ","כיריים","על אש","להבה","מתבשל","רתיחה")
ADD    = ("מוסיפ","מערבב","מערבל","מקפיצ","מצרפ","מאחד","יוצק","שובר","מתבל","מפזר","מכס","מצמצמ","זורים","מטפטפ","מצפ","מורח","מבריש","מחזיר","מניח","מסיימ","משלב","מפורר","מזלפ","מקפל","דוחפ","מקשט")
MIX    = ("מערבב","מערבל","מעבד","משקשק","טורפ","מקציפ","לשים","ממליח","סוחט","משרים","מכינים","בקערה","קערה","קערות","מילוי","מלית","מרינד","בלילה","בצק","מועכ","מתבל","מקררים","מצננ","מסננ","שוטפ","טובל","מצפ","תערובת")
COLDT  = ("משרים","תערובת","בלילה","בצק","רוטב","מילוי","מלית","גלייז","ציפוי","מרינד","קרם","טחינה","יבשים","ביצים","קצף","חלבונים","שמנת","מסה")
STARCH = ("אטריות","פסטה","ספגטי","נודלס","אורז","פנה","קוסקוס","ניוקי","פתיתים","קינואה","בורגול","מקרוני","עדשים","שעועית","גריסים","פולנטה")
ALLIN  = ("הכול","הכל","יחד","פנימה","לתוך","ברוטב","לסיר","למחבת","כל המצרכים","כל החומרים","כל המרכיבים")
MIXED  = ("רוטב","תערובת","מילוי","מלית","בלילה","בצק","מרינד","העיסה","לעיסה","קרם","קצפת","גלייז","ציפוי","הביצים")
BLEND  = ("בלנדר","למעבד","מעבד מזון","טוחנ","מרסק")
BAKED  = ("pizza","cake","cookies","pancake","latke","bread","pita","bake")
DOUGH  = ("pizza","cake","cookies","bread","borek","bake")
GRAIN = ((235,215,170),(240,210,130),(215,180,120),(240,220,170),(250,215,110))      # quinoa, couscous, bulgur ...: food, not spice
def solid(its): return [i for i in its if i[0] not in ("oil","powder","cream","sauce") or i[1] in GRAIN]
def in_pot(x): return bool(re.search(r"[בל]סיר(?!ו)",x))
def decide(k, t, x, ings, state, prev, dish, unit, formed, salad):
    """(action, vessel) of step k, from its title t, its whole text x, its ingredients and what is already in each vessel."""
    first = x[len(t):].split(" ")[1] if x[len(t):].strip() else ""                 # the first verb of the caption
    hot = state["pan"]+state["pot"]+state["tray"]; heat = anyof(x,HEAT); cook = "pot" if dish=="soup" else "pan"
    own = solid(ings)
    known = [i for i in own if i in hot+state["side"]]
    baking = anyof(x,OVEN) or bool(re.search(r"\d{3} מעלות",x))
    if prev == "plate" and not heat and not ings: return "serve","plate"
    if anyof(x,("מחממים תנור","מחממים את התנור")) and not anyof(x,("אופים",)): return "preheat","oven"
    if state["tray"] and not heat and not baking and (" מעל" in x or "לתחתית" in x) and not anyof(t,SERVE) and not salad: return "tray","tray"
    if dish == "dessert" and anyof(x,("שכבות","כוסות")): return "serve","plate"
    if "פורס" in x and "מגיש" in x and not anyof(t,CHOP): return "serve","plate"
    if anyof(x,BLEND) and not heat and not anyof(t,CHOP): return "cook","blender"
    if state["board"] and not heat and not baking and anyof(x,DOUGHY+ADD) and "תבנית" not in x: return "cook","board"
    if dish in DOUGH and not own and not heat and not baking and anyof(x,ROLL): return "cook","board"
    if anyof(x,ROLL) and anyof(x,("בצק","עיגולים","מלבן")) and not heat and not baking and dish != "pita": return "cook","board"
    if anyof(t,CHOP) and not anyof(t,FRY+OVEN) and not (formed and not ings): return "chop",None
    if anyof(first,CHOP) and not heat and not baking and not anyof(t,ADD) and "מוסיפ" not in x and "מגיש" not in x and own: return "chop",None
    if anyof(t,SERVE) and not anyof(t,HEAT+("מערבב",)) and not (salad and k<5 and "מגיש" not in t) and k>2: return "serve","plate"
    if k==5 and "צלחת" in x and not heat and not salad: return "serve","plate"
    if unit and not formed and anyof(x,FORM) and not heat and not baking and dish not in ("cookies","pancake","latke") and not (dish=="pita" and "עיגולים" not in x and "משטח" not in x): return "form",None
    if baking: return "oven","tray"
    if k==5 and formed and "מגיש" in x and not heat: return "serve","plate"
    if anyof(first,("מורח","מבריש")) and [i for i in ings if i[1] in RAW]: return "tray","tray"
    if salad and not heat: return "cook","bowl"
    if (in_pot(x) or "חולט" in x) and not anyof(t,FRY): return "cook","pot"
    if anyof(x,("תבנית","מגש")) and "מרינד" not in x or "מסדרים" in t and not heat and "קערות" not in x: return "tray","tray"
    if anyof(x,("מחבת","ווק","סוטאז")): return "cook","pan"
    if anyof(x,("בקערה","לקערה")) and not heat: return "cook","bowl"
    if formed and not hot and not heat and anyof(x,ADD+("טובל","מגלגל")): return "cook","tray"            # brushed / coated / sprinkled before cooking
    if prev=="blender" and not heat and anyof(first,("מוסיפ",)): return "cook","blender"
    if dish in BAKED and not state["tray"] and not heat and not (dish in ("pancake","latke","pita") and prev=="pan") and anyof(x,ADD+MIX): return "cook","bowl"
    if anyof(x,("במים","מים רותחים","בליטר","מים מומלחים")) and anyof(x,("מבשל","מרתיח","רותח")) and not anyof(first,ADD): return "cook","pot"
    if hot and (anyof(t,ADD) or anyof(first,ADD) and not (anyof(t,("מכינים","מרכיבים")) and "מוסיפ" not in x)):
        cold = not known and not heat and not anyof(x,ALLIN) and (anyof(t+" "+first,("מערבב","מערבל")) and (own or anyof(t,COLDT)) or anyof(t,("מתבל","מצפ","טובל","משרים")) and [i for i in ings if i[1] in RAW])
        if cold: return "cook","bowl"
        if prev=="pot" and ("מסננ" in x or (dish in ("soup","stew") and not state["pan"])): return "cook","pot"
        if not state["pan"] and any(i[0] in ("sauce","cream") for i in state["pot"]): return "cook","pot"
        if state["pan"] and not (prev=="pot" and dish=="soup") or (anyof(t,("מערבב","מקפיצ")) and dish not in ("soup","stew")): return "cook","pan"
        return "cook", prev if prev in ("pan","pot","tray") else "pot" if state["pot"] else "tray"
    if heat and prev in ("pan","pot") and state[prev] and not [i for i in own if i not in state[prev]] and not anyof(x,FRY): return "cook",prev
    if anyof(x,("מבשל","מרתיח","רותח")) and ("סיר" in x or "מסננ" in x or (anyof(x,STARCH) and not known and "מוסיפ" not in first)): return "cook","pot"
    if anyof(x,MIX) and not heat: return "cook","bowl"
    if heat: return "cook", "pan" if anyof(x,FRY) and not (dish=="soup" and not state["pan"]) else cook if not state["pan"] else "pan"
    if k==5 and not ings: return "serve","plate"
    if unit is None and anyof(x,FORM) and dish == "fillet": return "tray","tray"
    return "cook", prev if prev in ("pan","pot","tray","bowl","blender","board") else "bowl"

def anim_scene(d, pose, ph):
    a = 2*math.pi*ph
    d.rectangle([0,420*S,1080*S,1000*S], fill=WALL)
    for x in range(0,1080,120): d.line([(x*S,420*S),(x*S,1000*S)], fill=(250,220,180), width=2*S)
    for y in range(420,1000,120): d.line([(0,y*S),(1080*S,y*S)], fill=(250,220,180), width=2*S)
    character(d, pose); counter(d)
    s, c = math.sin(a), math.cos(a)
    if pose == "chop":
        ky = 28*max(0, s)
        rr(d,(330,990,750,1050),14,(240,215,170)); ell(d,(480,930,600,1000),(200,120,160))
        arm(d,(440,770),(520,930)); arm(d,(640,770),(640,900+ky))
        poly(d,[(640,880+ky),(790,860+ky),(790,905+ky),(640,915+ky)],STEEL); rr(d,(610,890+ky,650,925+ky),8,DARK)
        for i in range(3):                                   # chopped pieces appear
            if ph > 0.2*(i+1): ell(d,(700+i*30,985,725+i*30,1008),(200,120,160))
    elif pose in ("pan","pot"):
        top = 880 if pose=="pan" else 840
        rr(d,(300,1000,780,1070),12,DARK); rr(d,(360,top,700,1010),30,DARK)
        ell(d,(372,top+8,688,top+70),(200,60,40) if pose=="pan" else (240,140,60))
        rr(d,(700,top+20,880,top+50),14,DARK)
        hx, hy = 560+22*c, 855+10*s
        arm(d,(440,770),(hx,hy)); arm(d,(640,770),(860,top+35))
        line(d,[(hx,hy),(hx-40,hy+70)],(180,130,80),12)      # spoon
        for i in range(3):                                   # bubbles
            bx = 440+i*100; by = top+40+8*math.sin(a+i*2)
            ell(d,(bx-9,by-9,bx+9,by+9),(240,120,90))
        for i,x in enumerate((440,540,640)):                 # steam
            o = 14*math.sin(a+i*1.7)
            line(d,[(x,top-30),(x-20+o,top-80),(x+20-o,top-130),(x+o,top-180)],(255,255,255),10)
    elif pose in ("tray", "season", "oven"):
        POT = (214,170,100); LEG = (190,110,55)
        spots = [(400,972),(470,975),(540,972),(610,975),(680,972),(735,975)]
        def tray_at(x0, n):
            rr(d,(x0,985,x0+420,1015),10,(120,130,140)); rr(d,(x0+6,972,x0+414,992),8,(160,170,180))
            for i in range(n):
                px,py = x0+30+i*66, 960
                if i % 2 == 0: ell(d,(px,py-8,px+54,py+26),POT)
                else:
                    ell(d,(px,py-6,px+56,py+22),LEG); ell(d,(px+48,py-1,px+66,py+17),(250,245,235))
        if pose == "tray":
            n = 1 + int(ph*6); tray_at(330, min(n, 6))
            px = 330+30+(min(n,6)-1)*66
            arm(d,(440,770),(390,960)); arm(d,(640,770),(px+30,880+14*max(0,s)))
        elif pose == "season":
            tray_at(330, 6)
            hx, hy = 680+14*c, 860
            arm(d,(440,770),(395,975)); arm(d,(640,770),(hx,hy))
            for i in range(10):                                  # falling spice
                u = (ph*2 + i/10) % 1
                sx = hx + (i*37 % 90) - 45 + 6*math.sin(a+i); sy = hy + 30 + u*(960-hy-30)
                col = (205,60,35) if i%3 else (230,170,40)
                ell(d,(sx-5,sy-5,sx+5,sy+5),col)
        else:                                                    # oven: tray slides in
            e = min(1.0, ph/0.8); e = e*e*(3-2*e)
            x0 = 330 + e*(690-330)
            rr(d,(700,700,1080,1000),20,DARK); rr(d,(730,740,1060,970),14,(255,175,70))   # oven + glowing inside
            line(d,[(740,900),(1050,900)],(150,100,50),8)                                    # rack
            tray_at(x0, 6)
            rr(d,(700,700,730,1000),0,DARK)                                                  # door frame hides tray edge
            for i,x in enumerate((790,880,970)):                                              # heat
                o = 12*math.sin(a+i*1.7)
                line(d,[(x,690),(x-14+o,650),(x+14-o,610)],(255,255,255),8)
            arm(d,(440,770),(x0+40,985)); arm(d,(640,770),(min(x0+380,690),985))
    elif pose == "serve":
        b = 8*s
        ell(d,(360,930+b,720,1020+b),WHITE); ell(d,(400,935+b,680,1000+b),(235,235,235)); ell(d,(440,925+b,640,985+b),(200,60,40))
        arm(d,(440,770),(400,960+b)); arm(d,(640,770),(680,960+b))
    else:
        arm(d,(440,770),(420,980)); arm(d,(640,770),(760+25*s,600))

# ---------- v2: continuity of contents, visible "add" actions, oven behind her ----------
import random, zlib

KINDS = [  # (keyword in ingredient text, kind, color) - fixed table, first match wins
    ("מרק עוף","cream",(230,200,130)), ("אבקת מרק","powder",(230,190,110)), ("אבקת שום","powder",(255,245,210)), ("לימונים פרסיים","pieces",(120,85,50)), ("חלמונ","cream",(250,200,70)), ("חלבונ","cream",(252,250,244)), ("אונטריב","pieces",(130,75,55)), ("לבבות","pieces",(130,75,55)),
    ("עגבניות מרוסקות","sauce",(205,60,40)), ("רסק עגבניות","sauce",(205,60,40)), ("משחת עגבניות","sauce",(205,60,40)), ("רוטב עגבניות","sauce",(205,60,40)), ("עגבני","pieces",(215,60,50)), ("אריסה","sauce",(190,45,30)), ("פלפל לימון","powder",(230,210,120)),
    ("קדאיף","pasta",(240,205,130)), ("מקרוני","pasta",(235,205,120)), ("קוטג'","cream",(252,250,242)), ("מסקרפונה","cream",(252,248,232)), ("מחית דלעת","cream",(240,150,50)), ("ממרח חלבה","cream",(225,200,155)), ("ממרח תמרים","cream",(105,60,40)), ("פתי בר","powder",(215,165,95)), ("פולנטה","powder",(250,215,110)),
    ("בירה","oil",(225,165,60)), ("ערמונ","pieces",(165,105,65)), ("פיסטוק","pieces",(150,185,95)), ("פקאנ","pieces",(150,95,60)), ("משמש","pieces",(245,165,70)), ("תאנ","pieces",(125,80,95)), ("שזיפ","pieces",(105,50,85)), ("חבוש","pieces",(245,215,130)), ("כריש","pieces",(180,210,130)), ("גרעיני","powder",(215,195,150)), ("זרעי","powder",(110,100,95)), ("עשבי תיבול","leaf",(80,160,70)),
    ("עוף טחון","pieces",(205,150,110)), ("פרגית טחונ","pieces",(205,150,110)), ("הודו טחון","pieces",(205,150,110)), ("מיץ","oil",(245,205,90)), ("שמן שומשום","oil",(205,150,60)),
    ("עלי אגרול","powder",(250,245,235)), ("דפי אורז","powder",(250,245,235)), ("בצק","powder",(250,245,235)), ("דפי פילו","powder",(250,245,235)),
    ("חזה עוף","strip",(196,125,70)), ("פרגי","strip",(196,125,70)), ("חזה הודו","strip",(196,125,70)), ("סלמון","strip",(245,150,115)), ("סטייק","strip",(130,75,55)), ("אנטריקוט","strip",(130,75,55)), ("אטריות אורז","pasta",(245,235,205)),
    ("פלפל שחור","powder",(70,60,55)), ("פלפל לבן","powder",(225,215,195)), ("שומשום","powder",(240,225,185)),
    ("פסטו","sauce",(110,150,60)), ("חומץ","oil",(190,120,70)), ("יין","oil",(140,40,60)), ("סילאן","oil",(110,60,30)), ("מייפל","oil",(190,110,40)), ("סויה","sauce",(95,55,35)),
    ("תפוח עץ","pieces",(225,235,170)), ("תפוחי עץ","pieces",(225,235,170)), ("בננ","pieces",(250,230,130)), ("פירורי","powder",(215,165,95)), ("אבקת","powder",(250,245,235)), ("קקאו","powder",(95,58,42)), ("כרובית","pieces",(245,240,225)),
    ("אטריות","pasta",(235,205,120)), ("נודלס","pasta",(235,205,120)), ("שמנת","cream",(250,245,232)), ("בצל ירוק","leaf",(100,175,80)),
    ("כרוב","pieces",(190,215,140)), ("תרד","leaf",(60,130,60)), ("כוסברה","leaf",(80,160,70)), ("שמיר","leaf",(80,160,70)),
    ("ברוקולי","pieces",(70,140,70)), ("פטריות","pieces",(205,180,150)), ("חציל","pieces",(110,70,120)), ("מלפפ","pieces",(130,190,100)), ("עגבניות שרי","pieces",(215,60,50)),
    ("בטט","pieces",(235,130,60)), ("פטה","pieces",(255,248,232)), ("תירס","pieces",(250,210,70)), ("אפונה","pieces",(120,185,80)), ("גבינ","pieces",(255,240,190)),
    ("בשר","pieces",(130,75,55)), ("סלמון","pieces",(245,150,115)), ("עדשים","pieces",(170,110,60)), ("חומוס","pieces",(235,205,140)),
    ("תפוח אדמה","potato",(214,170,100)), ("קמח","powder",(250,245,235)), ("ביצ","egg",(250,250,245)), ("חלב קוקוס","cream",(245,240,225)), ("עגבני","sauce",(205,60,40)), ("רוטב","sauce",(205,60,40)),
    ("שמן","oil",(240,200,70)), ("מלח","powder",(255,255,255)), ("פפריקה","powder",(205,90,40)), ("כמון","powder",(160,110,60)),
    ("תבלין","powder",(200,150,60)), ("קארי","powder",(230,170,40)), ("בזיליקום","leaf",(80,160,70)), ("פטרוזיליה","leaf",(80,160,70)),
    ("עירית","leaf",(80,160,70)), ("פסטה","pasta",(235,205,120)), ("ספגטי","pasta",(235,205,120)), ("פנה","pasta",(235,205,120)),
    ("אטריות","pasta",(235,205,120)), ("שוקי","chicken",(190,110,55)), ("חזה עוף","chicken",(190,110,55)), ("עוף","chicken",(190,110,55)),
    ("תפוחי אדמה","potato",(214,170,100)), ("בצל","pieces",(245,225,170)), ("שום","powder",(255,245,210)), ("פלפל","pieces",(215,60,50)),
    ("גזר","pieces",(240,140,40)), ("קישוא","pieces",(150,190,90)), ("לימון","pieces",(250,225,80)), ("אורז","pieces",(250,250,240)),
    ("טופו","pieces",(245,235,200)),
    ("חמאה","oil",(250,215,100)), ("סוכר","powder",(255,255,255)), ("בננ","pieces",(250,230,130)), ("שוקולד","pieces",(95,58,42)),
    ("גלידה","scoop",(255,232,190)), ("תות","pieces",(215,50,60)),
    ("מוצרלה","pieces",(255,248,225)), ("פרמזן","powder",(250,230,160)), ("ריקוטה","pieces",(255,252,245)), ("לזניה","pasta",(235,205,120)),
    ("קוסקוס","powder",(240,210,130)), ("בקר","pieces",(130,75,55)), ("קציצ","pieces",(130,75,55)), ("דג","pieces",(240,225,205)),
    ("פילה","pieces",(240,225,205)), ("אצות","leaf",(45,90,60)), ("חסה","leaf",(130,195,90)), ("סלרי","leaf",(150,200,110)),
    ("זיתים","pieces",(75,70,60)), ("לחמני","pieces",(215,165,95)), ("לחם","powder",(215,165,95)), ("שקדים","pieces",(225,190,145)),
    ("אגוז","pieces",(165,115,75)), ("ג'ינג'ר","powder",(240,215,160)), ("צ'ילי","powder",(200,50,35)), ("שמרים","powder",(205,175,130)),
    ("טחינה","cream",(230,210,170)), ("חמאת בוטנים","cream",(200,145,85)), ("מיסו","cream",(195,145,85)), ("יוגורט","cream",(250,248,240)),
    ("חלב","cream",(250,248,240)), ("ציר","cream",(230,200,130)), ("דבש","oil",(235,170,50)), ("מים","cream",(185,220,232)),
    ("כורכום","powder",(230,170,40)), ("קינמון","powder",(150,90,50)), ("אורגנו","powder",(110,130,70)), ("זעתר","powder",(110,130,70)), ("סומק","powder",(150,40,50)), ("בהרט","powder",(130,85,55)), ("הל","powder",(170,160,110)),
    ("מוסקט","powder",(150,110,70)), ("וניל","powder",(240,225,190)), ("סודה","powder",(255,255,255)), ("קורנפלור","powder",(255,255,250)), ("טימין","leaf",(90,140,80)), ("רוזמרין","leaf",(80,130,80)), ("נענע","leaf",(80,170,90)),
    ("רוקט","leaf",(80,150,60)), ("ארוגולה","leaf",(80,150,60)), ("קייל","leaf",(50,110,60)), ("דפנה","leaf",(120,140,80)), ("מנגולד","leaf",(60,130,60)), ("סלק","pieces",(140,30,70)), ("דלעת","pieces",(240,150,50)), ("דלורית","pieces",(240,150,50)),
    ("אספרגוס","pieces",(120,170,80)), ("ארטישוק","pieces",(150,170,110)), ("קולורבי","pieces",(215,230,190)), ("שומר","pieces",(225,235,205)), ("צנון","pieces",(215,60,100)), ("כרישה","pieces",(180,210,130)), ("אבוקדו","pieces",(170,195,90)),
    ("שעועית","pieces",(150,70,55)), ("פול","pieces",(150,120,70)), ("גרגר","pieces",(235,205,140)), ("קינואה","powder",(235,215,170)), ("בורגול","powder",(215,180,120)), ("פתיתים","powder",(240,220,170)), ("שיבולת","powder",(230,210,170)), ("סולת","powder",(245,225,160)),
    ("הודו","chicken",(205,140,90)), ("פרגי","chicken",(195,120,65)), ("כבש","pieces",(125,70,55)), ("טלה","pieces",(125,70,55)), ("נקניק","pieces",(190,80,70)), ("סטייק","pieces",(130,75,55)), ("אנטריקוט","pieces",(130,75,55)), ("טונה","pieces",(215,170,145)), ("לברק","pieces",(240,225,205)),
    ("תפוז","pieces",(245,160,50)), ("מנגו","pieces",(250,185,60)), ("אננס","pieces",(250,220,90)), ("אפרסק","pieces",(250,190,110)), ("ענבים","pieces",(130,60,110)), ("רימון","pieces",(200,35,60)), ("אוכמני","pieces",(75,85,150)), ("תמר","pieces",(105,60,40)), ("צימוק","pieces",(95,60,50)), ("חמוצי","pieces",(170,35,50)), ("תפוח","pieces",(225,235,170)),
    ("קשיו","pieces",(235,210,170)), ("בוטנים","pieces",(215,165,105)), ("צנובר","pieces",(240,220,175)), ("פקאן","pieces",(150,95,60)), ("קוקוס","powder",(255,255,250)), ("שוקולד","pieces",(95,58,42)), ("מיונז","cream",(252,245,215)), ("חרדל","cream",(225,180,60)), ("קטשופ","sauce",(200,45,35)), ("רסק","sauce",(205,60,40)), ("מרק","cream",(230,200,130)), ("מיץ","oil",(245,205,90)), ("מרגרינה","oil",(250,215,100)), ("בצק","pieces",(240,215,165)), ("פיתה","pieces",(230,195,140)), ("טורטי","pieces",(240,215,165)),
]
LIQUID = ("sauce","cream","oil"); WATER = (185,220,232)
UNSEEN = [(225,205,170),(205,150,95),(190,200,130),(225,170,110),(200,120,90),(235,220,150)]; _unseen = []
def norm(t): return str(t or "").replace("׳","'").replace("’","'").replace("״",'"')
def parse_ings(text):
    out = []; text = norm(text)
    if not text or "אין" in str(text): return out
    for part in str(text).split(","):
        for key, kind, col in KINDS:
            if key in part:
                if key in ("פלפל","צ'ילי") and ("ירוק" in part or "צהוב" in part): kind,col = "pieces",((120,175,85) if "ירוק" in part else (245,200,60))
                if (kind,col) not in out: out.append((kind,col))
                break
        else:                                              # never seen before: a fixed colour of its own, and a note in the run log
            if part.strip():
                it=("pieces",UNSEEN[zlib.crc32(part.strip().encode())%len(UNSEEN)])
                if it not in out: out.append(it)
                if part.strip() not in _unseen: _unseen.append(part.strip()); print("מצרך לא מוכר, צויר כקוביות:", part.strip())
    return out

def lerp(a,b,t): return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
def clamp(x,a=0.0,b=1.0): return max(a,min(b,x))

class Shift:
    """draws any shape moved by (dx,dy) and scaled by k around (ax,ay) - lets the same character walk."""
    def __init__(s,d,dx=0,dy=0,k=1.0,ax=0,ay=0): s.d,s.dx,s.dy,s.k,s.ax,s.ay=d,dx*S,dy*S,k,ax*S,ay*S
    def _p(s,x,y): return (s.ax+(x-s.ax)*s.k+s.dx, s.ay+(y-s.ay)*s.k+s.dy)
    def _c(s,c):
        if len(c)>0 and isinstance(c[0],(tuple,list)): return [s._p(x,y) for x,y in c]
        pts=[s._p(c[i],c[i+1]) for i in range(0,len(c),2)]; return [v for p in pts for v in p]
    def rounded_rectangle(s,c,*a,**k): s.d.rounded_rectangle(s._c(c),*a,**k)
    def ellipse(s,c,*a,**k): s.d.ellipse(s._c(c),*a,**k)
    def polygon(s,c,*a,**k): s.d.polygon(s._c(c),*a,**k)
    def line(s,c,*a,**k): s.d.line(s._c(c),*a,**k)
    def arc(s,c,*a,**k): s.d.arc(s._c(c),*a,**k)
    def rectangle(s,c,*a,**k): s.d.rectangle(s._c(c),*a,**k)

def spots(seed, n, box):
    rng = random.Random(seed); cx=(box[0]+box[2])/2; cy=(box[1]+box[3])/2; rx=(box[2]-box[0])/2; ry=(box[3]-box[1])/2
    pts=[]
    for _ in range(n):
        r = math.sqrt(rng.random())*0.82; th = rng.random()*2*math.pi
        pts.append((cx+rx*r*math.cos(th), cy+ry*r*math.sin(th)))
    return pts
PINK=(246,196,180); REDM=(204,88,80)
RAW = {(196,125,70):PINK,(205,150,110):PINK,(190,110,55):PINK,(205,140,90):PINK,(130,75,55):REDM,(125,70,55):REDM,(245,150,115):(250,128,98),(240,225,205):(250,224,218),(138,80,55):(190,95,82)}
UNITS = ("ball","dump","tri","rollup","sushi","stuff","disc")
_COOK = dict(raw=False, prog=1.0, new=(), done=(), deep=False, flip=None)          # how done the food in the current vessel is
def doneness(kind,col): return 1.0 if (kind,col) in _COOK["done"] else 0.0 if _COOK["raw"] else clamp((_COOK["prog"]-0.25)/0.6) if (kind,col) in _COOK["new"] else 1.0
def tone(kind,col):
    r = RAW.get(col); return lerp(r,col,doneness(kind,col)) if r and kind in ("pieces","strip","chicken","ball") else col
def draw_unit(o, kind, col, cook):
    """one filled / shaped piece, about 92 wide, centred on (0,0) of the Pl canvas o. cook 0 = raw dough, 1 = golden."""
    if kind=="ball": ball(o,0,-14,34,col); return
    if kind=="disc":
        c = lerp(RAW[col],col,cook) if col in RAW else lerp(light(col,0.45),col,cook)
        o.e(0,8,48,19,dark(c,0.35)); o.e(0,0,48,19,c); o.e(-2,-2,40,13,lerp(c,dark(c,0.12),cook)); o.e(-14,-6,15,4,light(c,0.35)); return
    gold=(214,140,62); c=lerp(col,(238,190,110),0.45*cook) if kind!="dump" else col
    if kind=="dump":
        top=[(-50+q*5,4-42*math.sin(q*math.pi/20)**0.8) for q in range(21)]
        o.e(0,10,52,11,(120,90,70)); o.pg(top+[(44,14),(0,18),(-44,14)],dark(c,0.13)); o.pg([(x*0.96,y-1) for x,y in top]+[(40,8),(0,12),(-40,8)],c)
        o.pg([(-48,4),(48,4),(43,14),(0,18),(-43,14)],lerp(c,gold,cook))
        for q in range(4,17,2): x,y=top[q]; o.ln([(x,y+1),(x*0.86,y+13)],dark(c,0.24),3.2)
        o.ln([(x,y) for x,y in top[2:19]],light(c,0.5),4)
    elif kind=="tri":
        c=lerp(col,(226,158,76),cook); o.pg([(-50,16),(50,16),(6,-42)],dark(c,0.25)); o.pg([(-50,9),(50,9),(4,-46)],c); o.pg([(-30,3),(-4,-36),(2,-34),(-18,3)],light(c,0.3))
        for x,y in ((-10,-6),(8,-16),(20,0),(2,-28),(-24,2)): o.e(x,y,3.4,2.4,(255,244,215))
    elif kind=="rollup":
        c=col if col==(95,125,70) else lerp(col,(214,146,72),cook); o.r(-52,-14,52,18,16,dark(c,0.3)); o.r(-52,-18,52,12,15,c); o.r(-40,-13,30,-7,3,light(c,0.35)); o.ln([(-20,11),(-6,-17)],dark(c,0.2),3); o.ln([(16,11),(30,-17)],dark(c,0.2),3)
    elif kind=="stuff":
        o.e(0,6,50,24,dark(col,0.35)); o.e(0,0,50,24,col); o.e(0,-5,39,15,light(col,0.55)); o.dome(0,-4,30,20,9,(235,215,175))
        for i,(x,y) in enumerate(((-14,-10),(4,-16),(16,-7),(-4,-4))): o.e(x,y,5,4,(150,85,60) if i%2 else (110,170,80))
    elif kind=="sushi":
        o.pg([(-34,-12)]+[(-34*math.cos(q*math.pi/12),16+13*math.sin(q*math.pi/12)) for q in range(13)]+[(34,-12)],(38,58,48)); o.e(0,-12,34,14,(38,58,48)); o.e(0,-13,30,12,(255,253,246)); o.e(0,-13,14,6,(250,128,98)); o.e(9,-12,6,4,(150,200,100))
COUNT = dict(ball=6, dump=6, tri=6, rollup=5, sushi=6, stuff=5, disc=5, strip=8, pieces=16, powder=18, leaf=7, pasta=9, egg=3, potato=5, chicken=4, scoop=1)
def draw_solid(d, kind, col, x, y):
    if kind in ("dump","tri","rollup","sushi","stuff","disc"): draw_unit(Pl(d,x,y,0.62),kind,col,doneness(kind,col)); return
    cook = doneness(kind,col); col = tone(kind,col)
    if kind=="strip":
        rr(d,(x-27,y-9,x+27,y+13),9,dark(col,0.28)); rr(d,(x-27,y-12,x+27,y+9),9,col); rr(d,(x-17,y-8,x+10,y-4),2,light(col,0.35))
        if cook>0.45:
            for q in (-13,1,15): line(d,[(x+q-4,y+7),(x+q+4,y-9)],lerp(col,(95,50,30),0.75*clamp((cook-0.45)/0.4)),4)
        return
    if kind=="pieces": rr(d,(x-8,y-6,x+8,y+6),3,col)
    elif kind=="powder": ell(d,(x-3,y-3,x+3,y+3),col)
    elif kind=="leaf": ell(d,(x-13,y-6,x+13,y+6),col)
    elif kind=="pasta": line(d,[(x-24,y),(x-11,y-7),(x+1,y+5),(x+13,y-5),(x+25,y)],col,7)
    elif kind=="egg": ell(d,(x-28,y-14,x+28,y+14),col); ell(d,(x-9,y-9,x+9,y+9),(250,190,40))
    elif kind=="potato": ell(d,(x-17,y-11,x+17,y+11),col)
    elif kind=="chicken": ell(d,(x-18,y-9,x+14,y+11),col); ell(d,(x+10,y-5,x+28,y+9),(250,245,235))
    elif kind=="ball": ell(d,(x-25,y-17,x+25,y+19),dark(col,0.3)); ell(d,(x-24,y-19,x+24,y+14),col); ell(d,(x-14,y-14,x+2,y-7),light(col,0.35))
    elif kind=="scoop": ell(d,(x-30,y-34,x+30,y+14),col); ell(d,(x-30,y-6,x+30,y+22),(240,225,200))

def draw_contents(d, E, items, base, shallow=False, plate=False):
    """items = [(kind,color,frac)] ; liquids tint the vessel, solids are scattered on top. Fully deterministic."""
    cur = base; sauce = None
    liq = [k for k,c,f in items if k in LIQUID and c!=WATER and f>0]
    items = [(k,c,f) for k,c,f in items if not (c==WATER and "sauce" in liq)]            # water thins a sauce, it does not turn it blue
    film = [(c,f) for k,c,f in items if k=="oil" and f>0] if not _COOK["deep"] and all(k=="oil" for k in liq) else []
    for kind,col,fr in items:
        if film and kind=="oil": continue
        if kind in LIQUID and fr>0:
            cur = lerp(cur, col, fr*(0.15 if kind=="oil" and sauce else 0.55 if kind=="oil" else 0.6 if col==WATER else 1.0))
            if kind=="sauce": sauce = col
    inset = 30 if shallow else 0
    ell(d,(E[0]+inset,E[1]+inset//3,E[2]-inset,E[3]-inset//3),cur)
    if film:                                                                    # a thin shiny film: the bottom of the pan shows through
        c,f = film[0]; mx,my=(E[0]+E[2])/2,(E[1]+E[3])/2; rx,ry=(E[2]-E[0])/2*(0.35+0.45*f),(E[3]-E[1])/2*(0.3+0.45*f)
        ell(d,(mx-rx,my-ry,mx+rx,my+ry),lerp(cur,c,0.16)); ell(d,(mx-rx*0.62,my-ry*0.75,mx+rx*0.2,my+ry*0.1),lerp(cur,c,0.27))
        line(d,[(mx-rx*0.75,my-ry*0.3),(mx-rx*0.35,my-ry*0.66)],lerp(cur,(255,245,200),0.5),4); line(d,[(mx+rx*0.3,my+ry*0.55),(mx+rx*0.62,my+ry*0.25)],lerp(cur,(255,245,200),0.35),4)
    for kind,col,fr in items:
        if kind in LIQUID or fr<=0: continue
        if kind=="pasta" and sauce: col = lerp(col, sauce, 0.5)      # pasta mixed in sauce takes its colour
        n = COUNT.get(kind,10); show = int(round(n*fr))
        pts = spots(zlib.crc32(f"{kind}{col}".encode()), n, (E[0]+10,E[1]+4,E[2]-10,E[3]-4))
        if kind in UNITS: cx,cy=(E[0]+E[2])/2,(E[1]+E[3])/2; pts=[(cx-78,cy-8),(cx,cy-12),(cx+78,cy-8),(cx-112,cy+8),(cx-38,cy+12),(cx+42,cy+12)]
        if kind=="strip": cx,cy=(E[0]+E[2])/2,(E[1]+E[3])/2; pts=[(cx-88,cy-9),(cx-26,cy-15),(cx+38,cy-13),(cx+98,cy-5),(cx-106,cy+9),(cx-46,cy+8),(cx+14,cy+11),(cx+74,cy+13)]
        if kind=="scoop": pts=[((E[0]+E[2])/2+30,(E[1]+E[3])/2-6)]
        for j,(x,y) in enumerate(pts[:show]):
            if _COOK["flip"] and _COOK["flip"][:3]==(kind,col,j): _COOK["flip"]=(kind,col,j,x,y); continue        # this one is on the spatula
            draw_solid(d,kind,col,x,y)
    return cur

def hand_drop(d, kind, col, hx, hy, ty, cyc):
    """the visible 'adding' action: hand above the vessel, ingredient falling in."""
    if kind not in UNITS: col = tone(kind,col)
    if kind in LIQUID:
        rr(d,(hx-34,hy-46,hx+22,hy+10),8,col); rr(d,(hx-34,hy-46,hx+22,hy-30),6,(255,255,255))
        line(d,[(hx-30,hy+8),(hx-30,ty)],col,9 if kind!="oil" or _COOK["deep"] else 4)
    elif kind=="egg":
        u=(cyc*2)%1; ell(d,(hx-22,hy+20+u*(ty-hy-30),hx+22,hy+54+u*(ty-hy-30)),(250,250,245))
    else:
        for i in range(7):
            u=(cyc*2+i/7)%1; x=hx+((i*29)%70)-35; y=hy+28+u*(ty-hy-28)
            if kind=="powder": ell(d,(x-5,y-5,x+5,y+5),col)
            elif kind=="leaf": ell(d,(x-12,y-6,x+12,y+6),col)
            elif kind=="pasta": line(d,[(x-14,y),(x,y-6),(x+14,y)],col,7)
            elif kind in UNITS:
                if i%3==0: draw_unit(Pl(d,hx,y,0.55),kind,tone(kind,col),0.0 if kind!="ball" else 1.0)
            elif kind=="strip":
                if i%2==0: rr(d,(hx-24,y-9,hx+24,y+9),8,col)
            else: rr(d,(x-9,y-7,x+9,y+7),3,col)

def tray_contents(d, x0, items):
    rr(d,(x0,985,x0+420,1015),10,(120,130,140)); rr(d,(x0+6,972,x0+414,992),8,(160,170,180))
    big=[(k,c,f) for k,c,f in items if k in ("potato","chicken")]
    slots=[]
    for i in range(8): slots.append(("potato" if i%2==0 else "chicken", x0+34+i*48, 962))
    for kind,col,fr in big:
        mine=[sl for sl in slots if sl[0]==kind]; show=int(round(len(mine)*fr))
        for (_,x,y) in mine[:show]: draw_solid(d,kind,col,x,y)
    others=[(k,c,f) for k,c,f in items if k not in ("potato","chicken")]
    others.sort(key=lambda t:t[0] in UNITS or t[0]=="strip")
    for kind,col,fr in others:
        if fr<=0: continue
        if kind in LIQUID:
            ell(d,(x0+14,964,x0+406,992),lerp((160,170,180),col,(0.95 if kind=="cream" else 0.85 if kind=="sauce" else 0.35)*fr)); continue
        n=COUNT.get(kind,10); pts=spots(zlib.crc32(f"{kind}{col}".encode()),n,(x0+14,946,x0+406,994))
        if kind in UNITS or kind=="strip": pts=[(x0+44+i*(334/max(1,n-1)),966) for i in range(n)]
        for (x,y) in pts[:int(round(n*fr))]: draw_solid(d,kind,col,x,y)

def add_end(new): return (0.06,0.34,0.5,0.62)[len(new)] if len(new)<4 else 0.72
def windows(new, lo=0.08, hi=0.72):
    hi = add_end(new)
    m=len(new); w=(hi-lo)/max(1,m)
    return [(lo+i*w, lo+(i+1)*w) for i in range(m)]

# ---------- the finished dish: one fixed drawing per dish type, chosen by the recipe name ----------
DISHES = [("fillet",["חזה עוף ממולא","עוף ממולא","פרגית ממולאת"]), ("skewers",["שיפוד","יקיטורי","סאטה"]), ("dessert",["בכוסות","טרייפל","טירמיסו"]), ("pita",["פיתות","פיתה","לאפה","פוקצ'ות","נאן","ג'פטי"]), ("dump",["גיוז","דאמפלינג","כיסונ","קרפל","וונטון","וואנטון","ורניק","פירוג","מנטי","מומו"]), ("borek",["בורקס","סמבוס","אמפנד","בוריק"]), ("rolls",["אגרול","אגרולים","ספרינג","סיגרים","נאמס","עלי גפן"]), ("sushi",["סושי","מאקי"]),
          ("drink",["שייק","סמוזי","משקה","לימונדה"]), ("pizza",["פיצה","פוקצ"]), ("burger",["המבורגר","בורגר"]), ("sandwich",["כריך","סנדוויץ","טוסט","סביח","פריקס","שווארמה","טורטי","טאקו","בוריטו","ראפ"]),
          ("balls",["קציצ","כדורי","פלאפל","קבב","קובה","גומבוץ","ניוקי","סופגני","כופתא","קניידל"]), ("bake",["לזניה","פשטיד","מוסקה","קיש(?!ו)","מאפה","קוגל"]), ("soup",["מרק","דייס"]), ("shak",["שקשוקה"]), ("omelet",["אומלט","חבית","פריטטה"]),
          ("stuffed",["ממולא","סירות קישואים","סירות חצילים","קישואים במילוי","פלפלים במילוי","חצילים במילוי"]), ("latke",["לביב","קציצות ירק"]), ("pancake",["פנקייק","בלינצ","קרפ"]), ("cookies",["עוגיות","עוגיית","קרקר","ביסקוטי"]), ("cake",["עוגה","עוגת","בראוני","מאפינ","קאפקייק","טארט","טורט(?!י)","קינוחי","מאפה מתוק"]),
          ("dessert",["מוס(?![א-ת])","פודינג","גלידה","מלבי","קרם","קינוח","^יוגורט","גרנולה","פנקוטה"]), ("bread",["לחם","לחמני","חלה","חלות","ג'בטה","באגט"]),
          ("pasta",["פסטה","ספגטי","נודלס","אטריות","פנה(?![א-ת])","רביולי","פטוצ'יני","לינגוויני","פאד תאי","מקרוני"]), ("salad",["סלט","טאבולה"]),
          ("stew",["תבשיל","גולאש","קארי","קדרה","קדרת","קדירה","נזיד","חמין","צ'ולנט","צ'ילי קון","חריימה","צלי"]), ("rice",["אורז","ריזוטו","קוסקוס","מג'דרה","קינואה","פתיתים","בורגול","פאייה"]),
          ("mound",["מוקפ"]), ("dip",["^חומוס","^ממרח","^טחינה","^מטבוחה","^גוואקמולי","^פסטו","^רוטב","^ריבת"]), ("fillet",["דג(?!נ)","דגי(?!ם? ?ני)","סלמון","לברק","דניס","אמנון","שניצל","סטייק","טונה","פילה","פרגית","פרגיות","אנטריקוט"]),
          ("chicken",["עוף","שוקי","כרעי","כנפי","הודו"])]
def dish_for(name, items=()):
    """dish type from the recipe name; if the name says nothing, from its ingredients; otherwise a neat general heap."""
    name = norm(name)
    for dish, keys in DISHES:
        for k in keys:
            if re.search((k[0] if k[0]=="^" else r"(?<![א-ת])[והבלמש]?")+k.lstrip("^"), str(name).strip()): return dish
    kinds=[a for a,_ in items]
    if "pasta" in kinds: return "pasta"
    if ("pieces",(250,250,240)) in items: return "rice"
    if re.search("בקר|כבש|טלה|אסאדו|אוסובוקו|אונטריב",name) or ("sauce" in kinds and kinds.count("pieces")>=3): return "stew"
    if "chicken" in kinds: return "chicken"
    if kinds.count("leaf")>=2 and "sauce" not in kinds: return "salad"
    return "mound"
UNIT_OF = dict(dump=("dump",(248,234,200)), borek=("tri",(246,226,176)), pancake=("disc",(232,170,88)), latke=("disc",(214,150,70)), pita=("disc",(236,196,128)), cookies=("disc",(222,165,98)), rolls=("rollup",(244,224,178)), sushi=("sushi",(250,250,245)), stuffed=("stuff",(196,145,85)), balls=("ball",(138,80,55)), burger=("disc",(138,80,55)))
def unit_of(name):
    u = UNIT_OF.get(dish_for(name)); n = norm(name)
    if re.search("ניוקי",n): return ("ball",(240,186,104))
    if re.search("סופגני|פריקס",n): return ("ball",(222,160,85))
    if u and "פלאפל" in n: return ("ball",(168,120,58))
    if u and u[0]=="ball" and re.search("תמר|שוקולד|קקאו|אנרגיה",n): return ("ball",(110,70,50))
    if u and u[0]=="ball" and re.search("גומבוץ|כופתא|קניידל|גבינה|תפוח",n): return ("ball",(232,196,128))
    if u and u[0]=="ball" and re.search("עוף|פרגי|הודו|דג|דגים",n): return ("ball",(196,140,88))
    if u and u[0]=="ball" and "קדאיף" in n: return ("ball",(226,176,92))
    if u and u[0]=="disc" and dish_for(name)=="cookies" and re.search("שוקולד|קקאו",n): return ("disc",(110,70,50))
    if u and "גפן" in n: return ("rollup",(95,125,70))
    if u and u[0]=="stuff": return ("stuff",(205,55,45) if "פלפל" in n else (125,170,80) if "קישוא" in n or "כרוב" in n else (110,70,120) if "חציל" in n else (225,70,50) if "עגבני" in n else (196,145,85))
    return u
def dark(c,t=0.25): return lerp(c,(45,30,25),t)
def light(c,t=0.35): return lerp(c,(255,255,250),t)

class Pl:
    """draws in dish units: (0,0) = plate centre, plate half-width 300; the same drawing is used small (serving) and big (final)."""
    def __init__(s,d,cx,cy,k): s.d,s.cx,s.cy,s.k=d,cx,cy,k
    def p(s,x,y): return ((s.cx+x*s.k)*S,(s.cy+y*s.k)*S)
    def e(s,x,y,rx,ry,c): a=s.p(x-rx,y-ry); b=s.p(x+rx,y+ry); s.d.ellipse([a[0],a[1],b[0],b[1]],fill=c)
    def pg(s,pts,c): s.d.polygon([s.p(x,y) for x,y in pts],fill=c)
    def ln(s,pts,c,w): s.d.line([s.p(x,y) for x,y in pts],fill=c,width=max(1,int(w*s.k*S)),joint="curve")
    def r(s,x0,y0,x1,y1,rad,c): a=s.p(x0,y0); b=s.p(x1,y1); s.d.rounded_rectangle([a[0],a[1],b[0],b[1]],rad*s.k*S,fill=c)
    def dome(s,x,y,rx,h,ry,c):      # heap: high round top, flat round bottom
        s.pg([(x+rx*math.cos(t*math.pi/30),y-(h if t<30 else -ry)*abs(math.sin(t*math.pi/30))) for t in range(60)],c)

def turned(x,y,pts,ang):
    c,s=math.cos(ang),math.sin(ang); return [(x+a*c-b*s,y+a*s+b*c) for a,b in pts]
def leaf(o,x,y,col,ang,L=24):
    pts=[(-L,0),(-L*0.4,-L*0.42),(L*0.4,-L*0.36),(L,0),(L*0.4,L*0.36),(-L*0.4,L*0.42)]
    o.pg(turned(x,y+3,pts,ang),dark(col,0.3)); o.pg(turned(x,y,pts,ang),col); o.ln(turned(x,y,[(-L*0.8,0),(L*0.7,0)],ang),light(col,0.35),2.5)
def bit(o,kind,col,x,y,ang,z=1.0):
    if kind=="leaf": leaf(o,x,y,col,ang,22*z)
    elif kind=="powder": o.e(x,y,4*z,3.4*z,col)
    elif kind=="pieces":
        q=[(-15*z,-10*z),(15*z,-10*z),(15*z,10*z),(-15*z,10*z)]
        o.pg([(a,b+5*z) for a,b in turned(x,y,q,ang)],dark(col,0.28)); o.pg(turned(x,y,q,ang),col); o.ln(turned(x,y,[(-9*z,-5*z),(7*z,-5*z)],ang),light(col,0.5),3*z)
def ball(o,x,y,r,col,glaze=None):
    o.e(x+3,y+r*0.75,r*1.02,r*0.35,dark(col,0.55)); o.e(x,y,r,r*0.92,dark(col,0.22)); o.e(x-r*0.05,y-r*0.08,r*0.9,r*0.8,col)
    for i in range(6):
        t=i*1.9+x; o.e(x+r*0.55*math.cos(t),y+r*0.45*math.sin(t),3.4,2.8,dark(col,0.35))
    if glaze:
        o.pg([(x+r*0.93*math.cos(a*math.pi/12),y-r*0.12-r*0.78*math.sin(a*math.pi/12)) for a in range(13)]+[(x-r*0.55,y+r*0.22),(x-r*0.2,y),(x+r*0.15,y+r*0.3),(x+r*0.5,y+r*0.02)],glaze)
    o.e(x-r*0.32,y-r*0.45,r*0.24,r*0.13,light(glaze or col,0.55))
def fried(o,x,y,z=1.0):
    o.e(x,y+3*z,62*z,27*z,(225,215,205)); o.e(x,y,62*z,27*z,(254,253,249)); o.e(x+20*z,y+6*z,46*z,20*z,(254,253,249))
    o.e(x,y-3*z,24*z,16*z,(236,160,30)); o.e(x-1,y-6*z,22*z,14*z,(252,193,48)); o.e(x-8*z,y-10*z,7*z,4*z,(255,235,170))
def drum(o,x,y,col,flip=1):
    o.ln([(x+30*flip,y+4),(x+88*flip,y+18)],(215,200,180),19); o.ln([(x+30*flip,y+3),(x+88*flip,y+17)],(255,252,244),14); o.e(x+92*flip,y+11,12,10,(255,252,244)); o.e(x+92*flip,y+24,12,10,(255,252,244))
    o.e(x,y+6,54,36,dark(col,0.35)); o.e(x,y,53,35,col); o.e(x-14*flip,y-12,24,10,light(col,0.4))
def spread(seed,n,rx,h,ry,gap):     # evenly spaced points inside a heap, back to front
    rng=random.Random(seed); pts=[]
    for _ in range(n*40):
        if len(pts)>=n: break
        x=(rng.random()*2-1)*rx; top=-h*math.sqrt(max(0,1-(x/rx)**2)); y=top+rng.random()*(ry*math.sqrt(max(0,1-(x/rx)**2))-top)
        if all((x-a)**2+((y-b)*1.3)**2>gap*gap for a,b in pts): pts.append((x,y))
    return sorted(pts,key=lambda t:t[1])
def meat_strip(o,x,y,col,ang,z=1.0):
    q=[(-30*z,-9*z),(26*z,-11*z),(31*z,0),(24*z,10*z),(-28*z,9*z)]
    o.pg([(a,b+6*z) for a,b in turned(x,y,q,ang)],dark(col,0.35)); o.pg(turned(x,y,q,ang),col); o.ln(turned(x,y,[(-19*z,-4*z),(12*z,-5*z)],ang),light(col,0.4),3.4*z)
    for t in (-10,4,18): o.ln(turned(x,y,[(t*z-4*z,7*z),(t*z+3*z,-7*z)],ang),dark(col,0.45),3.2*z)
def topping(o,items,rx,h,ry,n,gap,z=1.0,seed=5,kinds=("pieces","leaf"),y0=0):
    pal=[(k,c) for k,c in items if k in kinds]
    if pal:
        for i,(x,y) in enumerate(spread(seed,n,rx,h,ry,gap)): bit(o,*pal[(i*7+i//len(pal))%len(pal)],x,y+y0,i*1.3,z)
    pw=[c for k,c in items if k=="powder" and sum(c)<600]          # visible spices only (not salt / flour)
    if pw and "powder" not in kinds:
        for i,(x,y) in enumerate(spread(seed+9,16,rx*0.9,h*0.9,ry*0.8,22)): o.e(x,y+y0,3.6,3,pw[i%len(pw)])
def bowl(o,col=(120,170,190)):
    o.e(0,52,170,24,(196,160,115)); o.pg([(-268*math.cos(t*math.pi/24),-46+112*math.sin(t*math.pi/24)) for t in range(25)],col)
    o.pg([(-268*math.cos(t*math.pi/24),-46+112*math.sin(t*math.pi/24)) for t in range(3,9)]+[(-150,-10),(-215,-30)],light(col,0.22)); o.r(-95,52,95,72,8,dark(col,0.18))
    o.e(0,-46,268,62,light(col,0.45)); o.e(0,-43,250,53,dark(col,0.2))
def wood(o): o.e(0,14,322,74,(150,105,65)); o.e(0,4,322,74,(188,140,92)); o.e(0,4,300,66,(202,155,106))

def draw_dish(d,cx,cy,k,name,items):
    try: _dish(d,cx,cy,k,name,items,dish_for(name,items))
    except Exception as e: print("dish fallback:",repr(e)); _dish(d,cx,cy,k,name,items,"mound")
def _dish(d,cx,cy,k,name,items,t):
    items=[("chicken" if a=="strip" and c==(196,125,70) else "pieces" if a=="strip" else a,c) for a,c in items if a not in UNITS]
    o=Pl(d,cx,cy,k); has=lambda kd:[c for a,c in items if a==kd]
    sauce=(has("sauce") or [None])[0]
    if not sauce and ("pieces",(215,60,50)) in items and "עגבני" in norm(name) and t in ("soup","stew","pasta","balls"): sauce=(205,60,40)
    cream=(has("cream") or [None])[0]; leaves=has("leaf"); green=leaves[0] if leaves else None
    if t not in ("soup","stew","salad","pizza","shak","bread"):
        o.e(0,16,312,80,(196,160,115)); o.e(0,4,304,76,(205,205,214)); o.e(0,0,300,74,WHITE); o.e(0,3,232,54,(240,240,244))
    def garnish(pts,L=26):
        if green:
            for i,(x,y) in enumerate(pts): leaf(o,x,y,green,i*2.1-0.5,L)
    if t=="balls":
        falafel="פלאפל" in str(name); kebab="קבב" in str(name); col=(unit_of(name) or ("ball",(138,80,55)))[1]
        side=[(a,c) for a,c in items if a in("pieces","leaf") and c!=(130,75,55)]
        if sauce: o.e(0,8,226,54,dark(sauce,0.2)); o.e(0,3,222,50,sauce); o.e(-90,-12,60,12,light(sauce,0.25))
        elif cream: o.e(0,6,200,44,cream); o.e(-60,-8,60,10,light(cream,0.5))
        if kebab:
            for x,y in ((-85,-34),(70,-38),(-120,4),(20,2),(140,0)):
                o.r(x-72,y-22,x+72,y+28,25,dark(col,0.35)); o.r(x-72,y-26,x+72,y+22,24,col); o.r(x-50,y-20,x+30,y-12,4,light(col,0.35))
                for q in (-35,0,35): o.ln([(x+q-8,y+12),(x+q+8,y-14)],dark(col,0.5),6)
        else:
            for x,y in ((-108,-42),(0,-50),(108,-42),(-54,-88),(54,-88),(-160,4),(-54,6),(54,6),(160,4)): ball(o,x,y,50,col,sauce)
        garnish([(-20,-128),(24,-122)] if not kebab else [(-10,-60),(30,-56)],30); garnish([(-100,-70),(112,-68),(4,-36)],16)
    elif t=="burger":
        bun=(224,160,82)
        o.dome(0,20,170,10,34,dark(bun,0.2)); o.r(-170,-14,170,24,18,bun)
        o.r(-180,-52,180,-10,20,(105,62,45)); o.r(-170,-50,120,-42,4,(140,88,65))
        if cream or any(c==(255,240,190) for c in has("pieces")): o.pg([(-176,-58),(176,-58),(120,-34),(60,-54),(-20,-26),(-90,-54)],(255,205,85))
        o.pg([(-186+i*31,-62-(10 if i%2 else -6)) for i in range(13)]+[(186,-76),(-186,-76)],(130,190,85)); o.r(-160,-92,160,-72,10,(215,60,50))
        o.dome(0,-88,178,112,12,dark(bun,0.15)); o.dome(-3,-92,172,106,6,bun); o.e(-60,-160,60,16,light(bun,0.35))
        for x,y in spread(3,16,130,88,0,28): o.e(x,y-100,7,4.5,(255,244,215))
    elif t=="bake":
        s0=sauce or (205,60,40); layers=[(235,205,120),s0,(255,246,222)]*3
        if "לזניה" not in str(name) and "מוסקה" not in str(name): layers=[(214,160,90)]+[(250,222,130)]*8
        for i,c in enumerate(layers): y=24-i*15; o.pg([(-170,y-16),(110,y+2),(110,y-14),(-170,y-32)],c); o.pg([(110,y+2),(190,y-30),(190,y-46),(110,y-14)],dark(c,0.16))
        o.pg([(-170,-128),(-84,-160),(190,-142),(110,-110)],(250,205,110))
        for i,(x,y) in enumerate(((-90,-140),(-20,-136),(50,-140),(110,-130),(10,-124),(-120,-132))): o.e(x,y,22,6,(222,140,60) if i%2 else (255,232,165))
        topping(o,[(a,c) for a,c in items if a=="pieces" and c!=(255,248,225)][:4],100,8,10,7,34,0.7,y0=-134); garnish([(14,-150),(46,-146)],22)
        if layers[1]==layers[2]:
            pc=[(a,c) for a,c in items if a in('pieces','leaf')]
            for i,(x,y) in enumerate(((-140,-70),(-90,-40),(-40,-66),(10,-28),(60,-52),(-120,-24),(90,-14))):
                if pc: bit(o,*pc[i%len(pc)],x,y,i*1.3,0.8)
    elif t in ("soup","stew"):
        bowl(o,(205,105,75) if t=="stew" else (120,170,190))
        meat=any(c==(130,75,55) for c in has("pieces")); base=sauce or cream or ((165,80,45) if meat or t=="stew" else (238,190,95))
        if cream==(185,220,232) and not sauce: base=(238,195,105)
        if any(c==(230,170,40) for _,c in items): base=lerp(cream or base,(236,175,50),0.65)
        o.e(0,-41,244,50,dark(base,0.18)); o.e(0,-44,240,46,base); o.e(-90,-64,80,12,light(base,0.25))
        solid=[(a,c) for a,c in items if a in("pieces","leaf")]+[("pieces",c) for a,c in items if a in("potato","chicken")]
        topping(o,solid,205,20 if t=="soup" else 58,30,16 if t=="soup" else 30,40 if t=="soup" else 32,1.0,y0=-44)
        if has("pasta"):
            for i in range(5): x=-120+i*60; o.ln([(x+q*7,-40+9*math.sin(q*0.8+i)) for q in range(12)],(245,220,145),6)
        garnish([(6,-62 if t=="soup" else -96),(42,-56 if t=="soup" else -88)],24)
        if cream and t=="soup" and base!=cream and cream!=(185,220,232): o.ln([(-70+q*6,-34+8*math.sin(q*0.5)) for q in range(24)],light(cream,0.6),6)
    elif t=="shak":
        s0=sauce or (205,60,40); o.e(0,20,300,80,(150,110,75)); o.r(270,-16,400,14,14,DARK); o.e(0,8,286,76,(45,45,52)); o.e(0,-2,286,72,(75,75,84)); o.e(0,0,262,62,dark(s0,0.25)); o.e(0,-3,258,58,s0)
        topping(o,[(a,c) for a,c in items if a=="pieces"] ,225,44,44,22,38,0.75); 
        for x,y in ((-140,-12),(0,-32),(140,-12),(-62,24),(72,24)): fried(o,x,y,0.98)
        garnish([(-74,-30),(78,-32),(6,4),(-190,10),(190,12)],19)
    elif t=="pizza":
        wood(o); o.e(0,2,276,60,(196,125,60)); o.e(0,-5,274,58,(236,178,100)); o.e(0,-6,240,47,sauce or (205,60,40)); o.e(0,-8,228,43,(255,226,150))
        for i,(x,y) in enumerate(spread(4,13,195,34,34,52)): o.e(x,y-7,28,9,(255,248,228) if i%3 else (216,70,45))
        for a in range(4): q=a*math.pi/4+0.35; o.ln([(-268*math.cos(q),-6-56*math.sin(q)),(268*math.cos(q),-6+56*math.sin(q))],(190,125,65),3)
        topping(o,[(a,c) for a,c in items if a=="pieces" and c!=(255,248,225)],180,28,28,8,55,0.7,y0=-9); garnish([(-110,-16),(20,-30),(120,-4),(-20,14)],22)
    elif t=="omelet":
        c=(250,205,90); o.pg([(-190+q*9.5,20-118*math.sin(q*math.pi/40)**0.7) for q in range(41)]+[(190,24),(0,44),(-190,24)],dark(c,0.22)); o.pg([(-184+q*9.2,14-112*math.sin(q*math.pi/40)**0.7) for q in range(41)]+[(0,32)],c)
        for x,y in ((-90,-40),(-20,-66),(60,-48),(110,-14),(-40,-14)): o.e(x,y,24,8,(232,165,60))
        topping(o,[(a,c2) for a,c2 in items if a in("pieces","leaf")],185,2,18,12,30,0.75,y0=22); garnish([(-10,-82),(26,-78)],20)
    elif t=="stuffed":
        for x,y in ((-105,-30),(105,-30),(0,8)):
            n=str(name); v=(205,55,45) if "פלפל" in n else (125,170,80) if "קישוא" in n or "כרוב" in n or "גפן" in n else (110,70,120) if "חציל" in n else (225,70,50) if "עגבני" in n else (196,145,85)
            fill=(255,214,110) if v==(196,145,85) else (245,232,200)
            o.e(x,y+10,92,42,dark(v,0.3)); o.e(x,y,92,40,v); o.e(x,y-6,74,27,light(v,0.6)); o.dome(x,y-6,56,34,16,fill); o.e(x-14,y-28,18,6,(255,240,180))
            topping(o,[(a,c) for a,c in items if a in("pieces","leaf") and c!=(255,240,190)],44,24,8,4,24,0.55,y0=y-8) if x==0 else garnish([(x,y-34)],15)
    elif t=="latke":
        cheese=[c for a,c in items if c in ((255,240,190),(252,250,242),(255,248,232),(255,252,245),(252,248,232))]; specks=[c for a,c in items if a in ("leaf","pieces") and c not in cheese] or [(170,105,45)]
        for i,(x,y) in enumerate(((-120,-30),(40,-40),(-40,-66),(130,-22),(-70,14),(70,18))):
            rim=[(x+(92+6*math.sin(q*2.3+i))*math.cos(q*math.pi/12),y+(33+3*math.sin(q*3.1+i))*math.sin(q*math.pi/12)) for q in range(24)]
            o.pg([(a,b+12) for a,b in rim],(142,86,36)); o.pg(rim,(190,122,52)); o.e(x,y-3,78,25,(222,160,78)); o.e(x-20,y-10,34,7,(238,188,112))
            for q in range(9):
                a=q*2.4+i; o.e(x+56*math.cos(a)*(0.4+0.6*((q*37)%10)/10),y-3+17*math.sin(a),7,3.6,(specks+[(172,104,42)])[q%(len(specks)+1)])
        if cheese:                                                                # a spoon of soft white cheese and grated cheese on top
            o.dome(-10,-74,50,34,14,(228,224,212)); o.dome(-12,-78,48,34,12,(255,253,247)); o.dome(-6,-100,24,20,7,(255,254,250))
            for x,y in spread(6,18,170,58,20,24): o.ln([(x-8,y-18),(x+7,y-14)],(255,228,140),4)
        if green:
            for i in range(7): o.e(-44+i*12,-108+8*math.sin(i*2.2)+abs(i-3)*5,6,3.4,green)
    elif t=="pancake":
        for i in range(5): y=16-i*20; o.e(0,y+9,168,36,(196,125,60)); o.e(0,y,168,36,(238,180,100)); o.e(0,y-2,148,28,(222,152,72))
        o.e(10,-68,90,18,(190,95,30)); o.r(-24,-94,28,-72,6,(255,232,140)); topping(o,[(a,c) for a,c in items if a=="pieces"],180,2,14,8,40,0.8,y0=26)
    elif t=="cookies":
        for i,(x,y) in enumerate(((-130,-20),(0,-34),(130,-20),(-68,14),(68,14),(0,-66))):
            o.e(x,y+9,76,30,(170,110,60)); o.e(x,y,76,29,(222,165,98))
            for q in range(6): o.e(x+44*math.cos(q*1.1+i),y+15*math.sin(q*1.1+i),9,5.5,(85,50,38) if "שוקולד" in str(name) or ("pieces",(95,58,42)) in items else (190,130,70))
    elif t=="cake":
        choc=any(c==(95,58,42) for _,c in items); b=(105,64,45) if choc else (240,200,125); top=(70,40,32) if choc else (255,246,228)
        o.pg([(-170,10),(120,40),(120,-90),(-170,-118)],b); o.pg([(120,40),(190,-6),(190,-132),(120,-90)],dark(b,0.2)); o.pg([(-170,-46),(120,-16),(120,-34),(-170,-64)],top)
        o.pg([(-170,-118),(120,-90),(190,-132),(-70,-156)],top); o.pg([(-170,-118),(120,-90),(120,-72),(60,-66),(0,-84),(-70,-78),(-120,-96),(-170,-94)],top); topping(o,[(a,c) for a,c in items if a=="pieces"],110,10,10,6,40,0.9,y0=-126)
    elif t=="pasta":
        c=(238,206,122); soy=sauce==(95,55,35); c=lerp(c,sauce,0.3 if soy else 0.18) if sauce else c; sauce=None if soy else sauce; rng=random.Random(11)
        o.dome(0,16,214,132,36,dark(c,0.3))
        for i,(x,y) in enumerate(spread(6,64,186,112,28,17)):
            r=rng.uniform(34,62); a0=rng.uniform(0,6.28); col=(c,light(c,0.3),dark(c,0.12))[i%3]
            o.ln([(x+r*math.cos(a0+q*0.28),y+r*0.42*math.sin(a0+q*0.28)) for q in range(12)],col,9)
        if sauce:
            o.pg([(-128,-58),(-100,-100),(-40,-126),(40,-126),(104,-98),(130,-54),(100,-34),(76,-58),(44,-22),(8,-50),(-30,-20),(-62,-52),(-98,-30)],dark(sauce,0.15)); o.pg([(-116,-64),(-92,-100),(-38,-121),(38,-121),(96,-98),(116,-62),(76,-68),(44,-36),(8,-60),(-30,-34),(-62,-62)],sauce); o.e(-40,-106,34,7,light(sauce,0.35))
        solid=[(a,c2) for a,c2 in items if a=="pieces"]
        topping(o,solid,100 if sauce else 180,34 if sauce else 108,14 if sauce else 24,9 if sauce else 26,34,0.85,y0=-70 if sauce else 0); 
        if has("chicken"):
            for i,(x,y) in enumerate(((-96,-62),(-22,-96),(62,-84),(118,-40),(-140,-14),(-52,-42),(30,-46),(-86,12),(10,2),(92,8))): meat_strip(o,x,y,has("chicken")[0],(i*0.9)%1.6-0.8,1.05)
        garnish([(-22,-132),(20,-138),(4,-118)],27)
        if not sauce and leaves: garnish([(-110,-50),(100,-60),(-40,-20),(70,-8)],18)
    elif t=="salad":
        bowl(o); g=green or (130,195,90); 
        for i,(x,y) in enumerate(spread(8,22,222,92,30,34)): leaf(o,x,y-40,light(g,0.12*(i%3)),i*1.7,40)
        solid=[(a,c) for a,c in items if a=="pieces"]+([("pieces",(215,60,50))] if sauce==(205,60,40) else [])+[("pieces",c) for a,c in items if a in("chicken","potato")]; topping(o,solid,212,96,26,34,31,1.05,y0=-42)
        if has("pasta"):
            for i,(x,y) in enumerate(spread(3,12,170,70,10,36)): o.ln([(x+30*math.cos(q*0.4+i),y-44+13*math.sin(q*0.4+i)) for q in range(11)],(240,212,130),7)
        o.pg([(-268*math.cos(q*math.pi/24),-46+62*math.sin(q*math.pi/24)) for q in range(25)]+[(268*math.cos(q*math.pi/24),-46+74*math.sin(q*math.pi/24)) for q in range(25)],light((120,170,190),0.45))
    elif t=="skewers":
        mc=[c for a,c in items if c in RAW][:1] or [(130,75,55)]; vg=[c for a,c in items if a=="pieces" and c not in RAW][:2]
        for j,(x0,y0) in enumerate(((-190,-46),(-160,-8),(-190,30))):
            o.ln([(x0-46,y0+8),(x0+400,y0-22)],(205,165,110),6)
            for i in range(6):
                x=x0+16+i*58; y=y0+4-i*4; c=vg[(i//2)%len(vg)] if vg and i%3==2 else mc[0]
                o.r(x-25,y-17,x+25,y+21,9,dark(c,0.35)); o.r(x-25,y-20,x+25,y+16,9,c); o.r(x-16,y-15,x+8,y-10,3,light(c,0.4))
                for q in (-9,6): o.ln([(x+q-4,y+12),(x+q+4,y-14)],dark(c,0.4),4)
        garnish([(196,-30),(214,8)],24)
    elif t=="pita":
        uc=(236,196,128)
        for i,(x,y) in enumerate(((-60,18),(70,10),(-30,-14),(60,-30),(0,-58))):
            o.e(x,y+9,150,40,dark(uc,0.3)); o.e(x,y,150,40,uc); o.e(x-6,y-4,128,29,light(uc,0.2))
            for q in range(7): o.e(x-90+q*30,y-6+9*math.sin(q*2.1+i),11,4,(190,125,65))
        for x,y in spread(5,26,110,18,18,17): o.e(x,y-60,5,3,(110,130,70) if int(x)%2 else (245,228,190))
    elif t in ("dump","borek","rolls","sushi"):
        uk,uc = unit_of(name) if unit_of(name) else ("dump",(248,234,200))
        for i,(x,y) in enumerate(((-128,-34),(-22,-42),(-176,8),(-70,2),(36,-2),(-116,40),(-8,38))): draw_unit(Pl(d,cx+x*k,cy+y*k,k*1.08),uk,uc,1.0)
        sc = (235,225,195) if t=="borek" else (95,55,35)                                   # a small dipping bowl
        o.e(172,31,44,11,(200,200,210)); o.pg([(112+q*10,-6+38*math.sin(q*math.pi/12)) for q in range(13)],(120,170,190)); o.e(172,-6,60,17,light((120,170,190),0.45)); o.e(172,-5,52,13,sc); o.e(158,-9,18,3,light(sc,0.4))
        if t=="dump" or t=="sushi":
            for i,(x,y) in enumerate(spread(4,20,190,58,30,24)): o.e(x-40,y-6,6,3.2,(100,175,80) if i%2 else (250,238,205))
        else: garnish([(60,-46),(84,-40)],22)
    elif t=="sandwich":
        fl=[(a,c) for a,c in items if a in("pieces","leaf") and c not in((215,165,95),(230,195,140),(240,215,165))]
        for sx in (-1,1):
            q=lambda x,y:(sx*x+sx*6,y)
            o.pg([q(16,34),q(196,2),q(196,-30),q(16,2)],(205,150,90)); o.pg([q(16,2),q(196,-30),q(196,-44),q(16,-14)],(130,190,85)); o.pg([q(16,-14),q(196,-44),q(196,-58),q(16,-30)],(215,60,50)); o.pg([q(16,-30),q(196,-58),q(196,-72),q(16,-46)],(255,220,120))
            o.pg([q(16,-46),q(196,-72),q(196,-104),q(16,-80)],(205,150,90)); o.pg([q(16,-80),q(196,-104),q(70,-136)],(238,196,130)); o.ln([q(40,-90),q(150,-104)],(215,165,95),5)
            for i in range(5):
                if fl: x=36+i*34; bit(o,*fl[i%len(fl)],*q(x,-20-(x-16)*0.16),i*1.3,0.7)
    elif t=="bread":
        wood(o); c=(214,150,80); o.dome(0,-2,222,122,28,dark(c,0.25)); o.dome(-4,-8,214,114,22,c)
        for i in range(4): x=-125+i*78; o.pg([(x-10,-26),(x+38,-92),(x+52,-86),(x+8,-22)],(245,215,160))
        o.e(-90,-88,44,10,light(c,0.35))
    elif t in ("drink","dessert"):
        fr=[c for a,c in items if a=="pieces"]; c=lerp(cream or (252,240,225),fr[0],0.55) if fr else (cream or (250,225,190))
        o.e(0,8,76,18,(200,215,225)); o.r(-9,-40,9,6,3,(215,228,236)); o.pg([(-104,-190),(104,-190),(66,-38),(-66,-38)],(222,234,241)); o.e(0,-40,66,16,(222,234,241))
        o.pg([(-92,-170),(92,-170),(58,-44),(-58,-44)],c); o.e(0,-44,58,13,c); o.pg([(-80,-160),(-62,-160),(-44,-60),(-52,-60)],light(c,0.5)); o.e(0,-172,92,20,light(c,0.3))
        if t=="drink": o.ln([(20,-176),(52,-262),(84,-270)],(229,83,61),11)
        else: o.dome(0,-172,72,44,12,(255,252,245)); o.dome(-6,-196,44,34,8,(255,253,248))
        topping(o,[(a,c2) for a,c2 in items if a=="pieces"],60,8,8,5,30,0.8,y0=-182 if t=="drink" else -198); garnish([(-34,-190)],22)
    elif t=="rice":
        c=(240,212,135) if "קוסקוס" in str(name) else (232,205,150) if "מג'דרה" in str(name) else (252,246,226); c=lerp(c,cream,0.3) if cream and cream!=(185,220,232) else c
        o.dome(0,16,212,128,36,dark(c,0.16)); o.dome(-4,8,204,122,32,c); rng=random.Random(2)
        for i,(x,y) in enumerate(spread(12,120,196,114,30,12)): a=rng.uniform(0,3.1); o.ln([(x-6*math.cos(a),y-3*math.sin(a)),(x+6*math.cos(a),y+3*math.sin(a))],(light(c,0.6),dark(c,0.2))[i%2],5)
        solid=[(a,c2) for a,c2 in items if a=="pieces" and c2!=(250,250,240)]+[("pieces",c2) for a,c2 in items if a=="chicken"]
        topping(o,solid,192,112,28,30,33,0.95); garnish([(-16,-118),(20,-122)],26)
    elif t=="dip":
        c=(236,208,150) if "חומוס" in str(name) else (sauce or cream or (230,210,170))
        o.e(0,2,226,54,dark(c,0.14)); o.e(0,-6,222,50,c); o.e(0,-10,168,34,dark(c,0.1)); o.e(0,-6,150,28,c); o.e(0,-9,96,17,(214,170,45)); o.e(-20,-12,46,6,(245,215,110))
        for i,(x,y) in enumerate(((-24,-14),(14,-18),(40,-8),(0,-4),(-46,-6))): ball(o,x,y,13,(232,196,120))
        for i in range(26): q=i*0.24; o.e(190*math.cos(q),-6+41*math.sin(q),4,2.6,(195,75,40))
        garnish([(-120,-22),(118,-20),(0,-42)],20)
    elif t=="fillet":
        sch="שניצל" in str(name); salmon="סלמון" in str(name); steak="סטייק" in str(name); c=(222,150,62) if sch else (245,148,112) if salmon else (120,68,50) if steak else (246,226,190)
        side=[(a,c2) for a,c2 in items if a=="pieces" and c2 not in((245,150,115),(240,225,205),(250,225,80))]+[("pieces",c2) for a,c2 in items if a=="potato"]
        if sauce: o.e(20,8,214,48,sauce)
        for i,(x,y) in enumerate(spread(7,17,92,62,24,30)):
            if side: bit(o,*side[i%len(side)],x+122,y-6,i*1.3,1.05)
        b=[(-205,-6),(-186,-52),(-120,-78),(-30,-74),(50,-48),(76,-14),(40,18),(-50,34),(-150,26)]
        o.pg([(x,y+13) for x,y in b],dark(c,0.35)); o.pg(b,c); o.pg([(-180,-22),(-160,-52),(-110,-66),(-40,-62),(-80,-46),(-140,-34)],light(c,0.3))
        for i in range(5): x=-150+i*42; o.ln([(x,16),(x+22,-16),(x+30,-48)],light(c,0.45) if salmon else dark(c,0.22 if not sch else 0.12),5)
        if sch:
            for x,y in spread(5,26,190,50,20,22): o.e(x*0.6-68,y-8,5,3.6,(246,200,120))
        if any(c2==(250,225,80) for _,c2 in items) or sch: o.e(-60,-34,34,19,(245,200,50)); o.e(-60,-36,28,14,(255,240,150)); [o.ln([(-60,-36),(-60+26*math.cos(q),-36+13*math.sin(q))],(245,205,70),3) for q in (0.3,1.35,2.4,3.45,4.5,5.55)]
        garnish([(-112,-42),(-4,-32)],20)
    elif t=="chicken":
        c=(196,112,52); po=[(a,c2) for a,c2 in items if a=="potato"]; side=po or [(a,c2) for a,c2 in items if a=="pieces"]
        for i,(x,y) in enumerate(spread(9,22,205,80,32,42)):
            if side: 
                if side[i%len(side)][0]=="potato": o.e(x,y+5,30,19,dark((226,176,92),0.3)); o.e(x,y,30,18,(232,184,98)); o.e(x-7,y-6,13,5,(250,222,150))
                else: bit(o,*side[i%len(side)],x,y,i*1.3,1.1)
        for x,y,fl in ((-70,-58,-1),(70,-62,1),(-96,-4,-1),(92,-6,1)): drum(o,x,y,c,fl)
        topping(o,[(a,c2) for a,c2 in items if a=="powder"],10,1,1,0,30); garnish([(0,-34),(-20,-86),(30,-88)],20)
        if any(c2==(250,225,80) for _,c2 in items): o.e(4,14,34,18,(245,200,50)); o.e(4,12,28,13,(255,240,150)); [o.ln([(4,12),(4+26*math.cos(q),12+12*math.sin(q))],(245,205,70),3) for q in (0.3,1.35,2.4,3.45,4.5,5.55)]
    else:
        c=sauce or cream or (232,205,150); o.dome(0,16,210,112,36,dark(c,0.2)); o.dome(-3,8,204,106,32,c)
        solid=[(a,c2) for a,c2 in items if a in("pieces","leaf")]+[("pieces",c2) for a,c2 in items if a in("potato","chicken")]
        topping(o,solid,190,98,28,36,31,1.05); garnish([(-14,-106),(20,-108)],24)

FLIP = UNITS+("strip",); BEATEN=(250,210,100)
def tool_for(vessel, txt, items):
    """what the working hand does once everything is in: stir, flip, whisk, knead or simply wait."""
    kinds = [k for k,_,f in items if f>0]
    if vessel=="bowl":
        if anyof(txt,("לשים","לישה")) or ("בצק" in txt and anyof(txt,("מערבל","מאחד","מערבב","מעבד","מכינים"))): return "knead"
        if anyof(txt,("טורפ","מקציפ","קצף","קצפת")): return "whisk"
        return "spoon" if anyof(txt,("מערבב","מערבל","מתבל","מקפל","משקשק","מאחד","מועכ","מוסיפ","מכינים","מצפ","טובל","מנער")) else "rest"
    if vessel=="pan":
        if any(k in FLIP for k in kinds) and not any(k=="pasta" for k in kinds): return "spoon" if anyof(txt,("מערבב","מקפיצ")) and not any(k in UNITS for k in kinds) else "rest" if any(k in ("sauce","cream") for k in kinds) or anyof(txt,("מכסים",)) else "flip"
        if not [k for k in kinds if k not in LIQUID]: return "spoon" if any(k in ("sauce","cream") for k in kinds) else "rest"        # only oil: nothing to stir
        if "egg" in kinds and not anyof(txt,("מערבב","מקשקש","מקפיצ")): return "rest"
        return "spoon"
    if vessel=="pot": return "spoon" if anyof(txt,("מערבב","בוחש","ממיס","מצמצמ","מוסיפ","סמיך")) and not any(k in UNITS for k in kinds) else "rest"
    return "rest"
def towel(d, drop, rise):
    """a thin kitchen towel laid over the bowl; it lifts as the dough rises. drop 0..1 = lowered, rise 0..1."""
    dy=-150*(1-drop); h=70+24*rise; hem=[(728-x*(396/22),962+dy+7*math.sin(x*1.25)) for x in range(23)]
    top=[(332+x*(396/22),912+dy-h*math.sin(x*math.pi/22)**0.8) for x in range(23)]
    poly(d,[(a,b+7) for a,b in top+hem],(205,205,212)); poly(d,top+hem,(252,250,245))
    for off,cl in ((18,(229,120,80)),(28,(120,170,190))):
        line(d,[(728-x*(396/22),962-off+dy+7*math.sin(x*1.25)) for x in range(23)],cl,5)
    for x in (400,470,610,680): line(d,[(x,918+dy-h*0.45),(x+(x-540)*0.09,940+dy)],(226,224,220),4)
def dough_ball(d, col, size, squash):
    rx=(96+34*size)*(1+0.07*squash); h=(34+34*size)*(1-0.18*squash); o=Pl(d,540,926,1.0)
    o.dome(0,2,rx,h,13,dark(col,0.16)); o.dome(-4,-1,rx-5,h-5,10,col); o.e(-rx*0.35,-h*0.62,rx*0.3,h*0.13,light(col,0.5))
    o.ln([(rx*0.1,-h*0.35),(rx*0.4,-h*0.22)],dark(col,0.13),4)
def vessel_is(ctx,v): return ctx.get("vessel")==v
def anim_scene2(d, pose, prog, cyc, ctx):
    a=2*math.pi*cyc; s,c=math.sin(a),math.cos(a)
    d.rectangle([0,420*S,1080*S,1000*S], fill=WALL)
    for x in range(0,1080,120): d.line([(x*S,420*S),(x*S,1000*S)], fill=(250,220,180), width=2*S)
    for y in range(420,1000,120): d.line([(0,y*S),(1080*S,y*S)], fill=(250,220,180), width=2*S)
    prev = [(k,col,1.0) for k,col in ctx.get("prev",[])]
    new  = ctx.get("new",[])
    inst = pose in ("oven",)
    wins = windows(new)
    newf = [(k,col, 1.0 if inst else clamp((prog-w0)/(w1-w0))) for (k,col),(w0,w1) in zip(new,wins)]
    items = prev+newf
    ctx["after"] = add_end(new)
    active = None
    if not inst:
        for (k,col),(w0,w1) in zip(new,wins):
            if w0 <= prog < w1: active=(k,col)
    # ------------------------------------------------ oven (behind her), she walks over and comes back
    if pose=="oven":
        # background oven on the wall (right)
        rr(d,(660,470,1050,850),24,DARK); rr(d,(690,560,1020,800),16,(255,175,70) if prog>0.5 else (90,90,100))
        for i in range(3): ell(d,(720+i*70,505,760+i*70,545),(200,200,210))
        line(d,[(700,740),(1010,740)],(150,100,50),8)
        if 0.38<=prog<0.66:   # door open: flap drawn folded down
            rr(d,(690,800,1020,830),8,(120,120,130))
        # walk: stand -> walk right with tray -> slide tray into oven -> walk back happily
        if prog<0.12: dx=0
        elif prog<0.40: dx=170*(prog-0.12)/0.28
        elif prog<0.72: dx=170
        else: dx=170*(1-(prog-0.72)/0.28)
        bob = 10*abs(math.sin(prog*40)) if (0.12<=prog<0.40 or prog>=0.72) else 0
        inside = prog>=0.62
        if prog<0.40: Tdx,Tdy,k = dx,-bob*0.6,1.0
        elif prog<0.62:
            u=clamp((prog-0.40)/0.22); u=u*u*(3-2*u); Tdx,Tdy,k = 170+(315-170)*u,-310*u,1-0.5*u
        else: Tdx,Tdy,k = 315,-310,0.5
        T = Shift(d,Tdx,Tdy,k,540,990)
        if inside:
            tray_contents(T,330,items); rr(d,(690,560,1020,800),16,None,(210,230,240),6)
        P = Shift(d,dx,-bob)
        character(P,"x"); counter(d)
        if not inside:
            arm(P,(440,770),(430,945)); arm(P,(640,770),(650,945))
            tray_contents(T,330,items) if not ctx.get("preheat") else None
        elif prog>=0.72:
            arm(P,(440,770),(400,980-90*abs(math.sin(prog*30)))); arm(P,(640,770),(680,600+25*s))
        else:
            arm(P,(440,770),(430,960)); arm(P,(640,770),(650,960))
        for i,x in enumerate((780,870,960)):
            o=12*math.sin(a+i*1.7); line(d,[(x,455),(x-14+o,415),(x+14-o,375)],(255,255,255),8)
        return
    character(d,pose); counter(d)
    # ------------------------------------------------ chop
    if pose=="chop":
        col = (new[0][1] if new else (200,120,160)); kind=(new[0][0] if new else "pieces")
        ky = 28*max(0,s); col = RAW.get(col,col) if kind in ("pieces","strip","chicken") else col
        rr(d,(330,990,750,1050),14,(240,215,170))
        if prog<0.75: draw_solid(d,"potato" if kind=="potato" else "pieces",col,540,975) if kind in("potato","pieces") else ell(d,(480,940,600,1000),col)
        arm(d,(440,770),(520,930)); arm(d,(640,770),(640,900+ky))
        poly(d,[(640,880+ky),(790,860+ky),(790,905+ky),(640,915+ky)],STEEL); rr(d,(610,890+ky,650,925+ky),8,DARK)
        for i in range(6):
            if prog>0.1+0.12*i: rr(d,(560+i*32,978,586+i*32,1000),5,col)
        return
    if vessel_is(ctx,"board"):
        prev_d = bool(ctx.get("prev")); g = clamp(prog/0.6); rolling = ctx.get("rolling")
        w = 150+(150*g if rolling else 150 if prev_d else 60*g); h = 30-8*g if rolling else 24; dc = ctx.get("dough") or (246,226,176)
        rr(d,(196,1000,884,1052),14,(240,215,170))
        ell(d,(540-w,1004-h+8,540+w,1004+h+4),dark(dc,0.2)); ell(d,(540-w,1000-h,540+w,1000+h-2),dc); ell(d,(540-w*0.8,1000-h*0.7,540+w*0.3,1000-h*0.1),light(dc,0.35))
        for kind,col,fr in items:
            if fr<=0 or kind in UNITS or col==WATER or (kind,col) in (("cream",dc),): continue
            if kind in LIQUID: ell(d,(540-w*0.8*fr,1000-h*0.62,540+w*0.8*fr,1000+h*0.52),col); continue
            for (x,y) in spots(zlib.crc32(f"{kind}{col}".encode()),COUNT.get(kind,10),(540-w*0.75,1000-h*0.7,540+w*0.75,1000+h*0.5))[:int(COUNT.get(kind,10)*fr)]: draw_solid(d,kind,col,x,y)
        if ctx.get("cut") and prog>0.3:
            for i in range(-2,3): line(d,[(540+i*w*0.36,1000-h+4),(540+i*w*0.36,1000+h-6)],dark(dc,0.35),4)
        if active and prog>0.08:
            k,col=active; hxx=540+60*c; arm(d,(440,770),(400,965)); arm(d,(640,770),(hxx+90,830)); hand_drop(d,k,col,hxx+90,830,975,cyc)
        elif rolling:
            px=540+w*0.5*math.sin(prog*22); rr(d,(px-105,948,px+105,984),17,(205,150,95)); rr(d,(px-140,958,px-100,974),8,(165,110,65)); rr(d,(px+100,958,px+140,974),8,(165,110,65)); rr(d,(px-90,953,px+80,960),3,(232,190,140))
            arm(d,(440,770),(px-124,955)); arm(d,(640,770),(px+124,955))
        else: arm(d,(440,770),(455+22*c,965+6*s)); arm(d,(640,770),(625-22*c,965-6*s))
        return
    if pose=="form":
        uk,uc = ctx["unit"]; n=5; k0=min(n-1,int(prog/0.92*n)); fill=[c2 for k2,c2 in ctx["fill"] if k2 in("pieces","leaf","strip","chicken")][:3] or [(205,150,110)]
        rr(d,(236,992,844,1052),14,(240,215,170)); ell(d,(250,1000,830,1024),(250,236,206))
        ell(d,(866,962,1002,1002),(95,145,165)); d.pieslice([870*S,930*S,998*S,1046*S],0,180,fill=(120,170,190)); ell(d,(866,964,1002,1006),light((120,170,190),0.4)); ell(d,(876,968,992,1002),tone("pieces",fill[0]) if RAW.get(fill[0]) else fill[0])
        for i,(x,y) in enumerate(spots(7,14,(884,966,984,1000))): rr(d,(x-7,y-5,x+7,y+5),3,lerp(PINK,fill[i%len(fill)],0.0 if RAW.get(fill[i%len(fill)]) else 1.0))
        for i in range(n):
            x=300+i*120; t=clamp(prog/0.92*n-i)
            if t>=0.72: draw_unit(Pl(d,x,986,1.0),uk,uc if uk!="ball" else RAW.get(uc,uc),0.0)
            elif uk!="ball" or t>0.1:
                if uk!="ball": ell(d,(x-48,972,x+48,1008),dark(uc,0.12)); ell(d,(x-48,968,x+48,1003),uc)
                if t>0.25:
                    for (px,py),j in zip(spots(i+3,7,(x-24,974,x+24,996)),range(7)): c2=fill[j%len(fill)]; rr(d,(px-7,py-5,px+7,py+5),3,RAW.get(c2,c2))
        x=300+k0*120; t=clamp(prog/0.92*n-k0); sq=16*abs(math.sin(a*2))
        if prog>0.92: arm(d,(440,770),(420,930)); arm(d,(640,770),(660,930))
        elif t<0.45: arm(d,(440,770),(x-34,948)); u=t/0.45; arm(d,(640,770),(930+(x+30-930)*u,930-60*math.sin(u*math.pi)))
        else: arm(d,(440,770),(x-46+sq,950)); arm(d,(640,770),(x+46-sq,950))
        return
    # ------------------------------------------------ pan / pot / plate / tray vessels
    vessel = ctx.get("vessel") or "pan"
    _COOK.update(raw=vessel=="bowl" or not ctx.get("heat",True), prog=prog, new=tuple(new), done=tuple(ctx.get("done",())), deep=anyof(ctx.get("txt",""),("עמוק","שמן חם")) and vessel in ("pan","pot"), flip=None)
    txt=ctx.get("txt",""); after=ctx.get("after",0.72); tool=tool_for(vessel,txt,items) if not active else None; u=clamp((prog-after)/max(0.05,1-after))
    if pose=="serve": vessel="plate"
    if pose=="tray": vessel="tray"
    if vessel=="tray":
        tray_contents(d,330,items)
        E=(330,950,750,1000); ty=975; hx=540
    elif vessel=="plate":
        b=0
        draw_dish(d,540,972,0.6,ctx.get("title",""),ctx.get("seen",[])+[(k,col) for k,col,fr in items if fr>0.5 and (k,col) not in ctx.get("seen",[])])
        E=(400,935,680,1000); ty=965; hx=560
    elif vessel=="blender":
        grind = ctx.get("grind"); mix = clamp((prog-0.3)/0.5) if grind else 0.0
        cols=[c2 for k2,c2,f2 in items if f2>0.5 and c2!=(255,255,255)]; avg=tuple(sum(c2[i] for c2 in cols)/max(1,len(cols)) for i in range(3)) if cols else (225,235,240)
        jx = 4*math.sin(prog*160) if grind and 0.2<prog<0.85 else 0
        rr(d,(455,930,625,1012),18,DARK); ell(d,(520,955,560,995),ORANGE if grind else STEEL)
        poly(d,[(440+jx,740),(640+jx,740),(612+jx,932),(468+jx,932)],(214,228,236)); top=930-min(150,40+30*len(items))
        w=lambda y:(28*(932-y)/192)
        poly(d,[(470-w(top)+jx,top),(610+w(top)+jx,top),(610+jx,926),(470+jx,926)],lerp((232,240,244),avg,0.35+0.65*mix) if items else (226,236,242))
        if mix<0.9:
            for k2,c2,f2 in items:
                if k2 in LIQUID or f2<=0: continue
                for (x,y) in spots(zlib.crc32(f"{k2}{c2}".encode()),9,(474,top+8,606,924))[:int(9*f2*(1-mix))]: draw_solid(d,"pieces" if k2 in UNITS else k2,lerp(c2,avg,mix),x+jx,y)
        rr(d,(432+jx,724,648+jx,746),8,DARK) if grind else None; line(d,[(638+jx,765),(672+jx,775),(662+jx,860),(622+jx,868)],(190,205,215),11)
        ty=top; hx=560
    elif vessel=="bowl":
        d.pieslice([360*S,800*S,720*S,1030*S],0,180,fill=(120,170,190)); rr(d,(480,1015,600,1032),6,(95,145,165))
        E=(360,885,720,945); ell(d,E,(150,195,212)); E=(374,891,706,939); ty=915; hx=560
        if tool=="whisk" and u>0.3: items=[("cream",BEATEN,f2) if k2=="egg" else (k2,c2,f2) for k2,c2,f2 in items]
        dc=ctx.get("dough_c"); made=ctx.get("dough_made"); m=1.0 if made else clamp(u/0.45) if dc else 0.0
        if m<1: draw_contents(d,E,[(k2,c2,f2*(1-m)) for k2,c2,f2 in items] if m>0 else items,(228,238,242))
        else: ell(d,E,(228,238,242)); [draw_solid(d,k2,c2,x,y-26) for k2,c2,f2 in items if made and (k2,c2) in new and k2 not in LIQUID for x,y in spots(5,int(8*f2),(470,896,610,922))] if active else None
        cover=ctx.get("cover"); cu=clamp((prog-after)/0.18) if cover else 0.0; rise=clamp((prog-after-0.2)/max(0.05,0.75-after)) if cover else 0.0
        if m>0: dough_ball(d,dc,0.25+0.45*m+(0.5*rise if ctx.get("rising") else 0),abs(math.sin(prog*26)) if tool=="knead" else 0)
        if cover and not active and prog>=after:
            towel(d,cu,rise if ctx.get("rising") else 0.25)
            if cu<1: arm(d,(440,770),(352,900-150*(1-cu))); arm(d,(640,770),(708,900-150*(1-cu)))
            else: arm(d,(440,770),(330,985)); arm(d,(640,770),(750,985))
            return
    else:
        top = 880 if vessel=="pan" else 840
        if vessel=="pan":                                                      # a shallow frying pan on a burner
            rr(d,(318,988,742,1070),12,(74,74,84)); rr(d,(380,976,680,992),6,(40,40,46)); ell(d,(690,1018,716,1044),(200,90,60))
            rr(d,(690,top+24,885,top+50),13,DARK); poly(d,[(362,top+40),(698,top+40),(652,top+98),(408,top+98)],DARK); ell(d,(358,top,702,top+80),DARK); ell(d,(364,top+3,696,top+75),(86,86,96))
        else:
            rr(d,(300,1000,780,1070),12,DARK); rr(d,(360,top,700,1010),30,DARK); rr(d,(700,top+20,880,top+50),14,DARK)
        E=(372,top+8,688,top+70); ty=top+40; hx=560
        base = (170,210,225) if vessel=="pot" and ctx.get("water",True) else (62,58,62)
        if tool=="flip" and u>0.12:
            fk=[(k2,c2) for k2,c2,f2 in items if k2 in FLIP][0]; v=(u-0.12)/0.88*3; j=(1,4,2)[min(2,int(v))]; _COOK["flip"]=(fk[0],fk[1],j); fv=v-int(v)
        cur = draw_contents(d,E,items,base)
        if _COOK["deep"] and prog>0.2:
            for i in range(9): bx=410+((i*61)%240); by=top+26+((i*17)%30); br=4+2*math.sin(a*3+i*1.7); ell(d,(bx-br,by-br,bx+br,by+br),light((240,200,70),0.55))
        if any(k in LIQUID or k=="pasta" for k,_,_ in items) and prog>0.25 and not (ctx.get("lid") and prog>0.72):
            for i,x in enumerate((362,712)):          # steam rises beside her, not over the white shirt
                o=14*math.sin(a+i*1.7); line(d,[(x,top-10),(x-20+o,top-60),(x+20-o,top-110),(x+o,top-160)],(255,255,255),10)
        if ctx.get("lid") and prog>0.72:
            lift = 150*(1-clamp((prog-0.72)/0.16))
            ell(d,(352,top-30-lift,708,top+60-lift),(150,160,170)); rr(d,(510,top-52-lift,550,top-26-lift),8,DARK)
    # hand + actions
    left_hand = (860,top+35) if vessel in("pan","pot") else (672,820) if vessel=="blender" else (715,915) if vessel=="bowl" else (400,975)
    hs, as_ = ((640,770),(440,770)) if vessel in("pan","pot","bowl","blender") else ((440,770),(640,770))   # holding arm / working arm: never crossed
    if active:
        k,col = active
        hy = 800 if vessel!="tray" else 840
        if vessel=="blender": hy = 690
        if k in ("potato","chicken") and vessel=="tray" and False:
            wi=[w for (kk,cc),w in zip(new,wins) if kk==k][0]; fr=clamp((prog-wi[0])/(wi[1]-wi[0]))
            n=int(round(4*fr)); px=330+34+max(0,min(7,2*max(0,n-1)+(0 if k=="potato" else 1)))*48
            arm(d,hs,left_hand); arm(d,as_,(px+10,900+16*max(0,s)))
        else:
            hxx=hx+20*c
            arm(d,hs,left_hand); arm(d,as_,(hxx,hy))
            if (k,col) in ctx.get("src",[]): rr(d,(hxx-70,hy-34,hxx+4,hy+26),10,DARK); rr(d,(hxx-66,hy-30,hxx,hy-12),6,(170,210,225))
            hand_drop(d,k,col,hxx,hy,ty,cyc)
    elif vessel=="blender":
        arm(d,hs,left_hand); arm(d,as_,(500,735) if ctx.get("grind") else (420,975))
    elif tool=="flip" and _COOK["flip"] and len(_COOK["flip"])==5:
        fk,fc,_,x,y=_COOK["flip"]; lift=46*math.sin(math.pi*fv); hxx,hyy=x+66,y-96-lift*0.5
        arm(d,hs,left_hand); line(d,[(hxx,hyy),(x+20,y+4-lift)],(70,70,80),9); rr(d,(x-32,y+6-lift,x+30,y+14-lift),4,(150,160,170))
        if 0.3<fv<0.7: d.ellipse([(x-24)*S,(y-lift-8)*S,(x+24)*S,(y-lift+4)*S],fill=dark(tone(fk,fc),0.12))                # seen edge-on while it turns over
        else: draw_solid(d,fk,fc,x,y-lift-4)
        arm(d,as_,(hxx,hyy))
    elif tool=="knead" and vessel=="bowl":
        q=9*math.sin(prog*26); arm(d,(440,770),(498+q,884+abs(q)*0.8)); arm(d,(640,770),(584+q,884+abs(q)*0.8))
    elif tool=="whisk":
        hxx,hyy=560+34*math.cos(a*2),838+8*math.sin(a*2); arm(d,hs,left_hand)
        for w in (-15,-5,5,15): line(d,[(hxx-14,hyy+34),(hxx-26+w,hyy+58),(hxx-32+w*0.4,hyy+80)],(165,175,185),4)
        line(d,[(hxx,hyy),(hxx-15,hyy+36)],(95,100,110),11); arm(d,as_,(hxx,hyy))
    elif tool=="spoon" and vessel in ("pan","pot","bowl") and prog>after and not (ctx.get("lid") and prog>0.66):
        hxx,hyy=560+22*c,855+10*s
        arm(d,hs,left_hand); line(d,[(hxx,hyy),(hxx-40,hyy+70)],(180,130,80),12); arm(d,as_,(hxx,hyy))
    elif tool=="rest" and vessel in ("pan","pot","bowl") and not ctx.get("lid"):
        arm(d,hs,left_hand); arm(d,as_,(350,top-8) if vessel!="bowl" else (362,898))
    elif pose=="serve":
        arm(d,(440,770),(400,960)); arm(d,(640,770),(680,960))
    else:
        arm(d,hs,left_hand if vessel!="tray" else (390,960)); arm(d,as_,(350,top-8) if vessel in ("pan","pot") else (362,898) if vessel=="bowl" else (700,940))

def top_card(d, title):
    rr(d,(60,70,1020,320),50,WHITE); rr(d,(60,70,1020,320),50,None,ORANGE,8)
    rtext(d,(540,100),"מתכון",f(44),ORANGE); sz = 96
    while sz > 52 and _len(f(sz), title) > 880*S: sz -= 4
    if _len(f(sz), title) <= 880*S: rtext(d,(540,160+(96-sz)//2),title,f(sz),TEAL); return
    for sz in range(56,23,-4):                             # long name: two lines, never outside the card
        lines = wrap(title,f(sz),880)
        if len(lines) <= 2 and all(_len(f(sz),l) <= 880*S for l in lines): break
    for i,ln in enumerate(lines[:2]): rtext(d,(540,158+int(i*sz*1.25)),ln,f(sz),TEAL)

def dots(d, step, n=5):
    for i in range(n):
        cx = 540+(i-(n-1)/2)*60
        ell(d,(cx-16,1750,cx+16,1782),ORANGE if i+1==step else (235,215,185))

def bottom_card(d, step, caption, timer):
    rr(d,(60,1320,1020,1680),50,WHITE); rr(d,(60,1320,1020,1680),50,None,TEAL,8)
    ell(d,(860,1350,990,1480),ORANGE); rtext(d,(925,1372),str(step),f(92),WHITE); rtext(d,(925,1490),"שלב",f(34),TEAL)
    for size, lh, most, y in ((56,72,2,1385),(44,58,3,1385),(38,46,4,1372),(32,38,5,1366),(26,31,6,1364)):   # smaller type instead of cutting text
        font = f(size); lines = wrap(caption,font,690)
        if len(lines) <= most and all(_len(font,l) <= 690*S for l in lines): break
    for ln in lines:
        rtext(d,(450,y),ln,font,TEAL); y += lh
    if timer:
        rr(d,(90,1570,400,1650),40,ORANGE); ell(d,(105,1582,161,1638),WHITE)
        line(d,[(133,1610),(133,1592)],ORANGE,6); line(d,[(133,1610),(147,1617)],ORANGE,6)
        rtext(d,(285,1584),timer if isinstance(timer,str) else f"{timer:g} דקות",f(40 if len(str(timer))<10 else 34),WHITE)

def new():
    img = Image.new("RGB",(W*S,H*S),CREAM); return img, ImageDraw.Draw(img)
def done(img, path): img.resize((W,H),Image.LANCZOS).save(path)

def f_title(title, total_min, steps, ph, path):
    img,d = new(); top_card(d,title); anim_scene(d,"wave",ph)
    rr(d,(60,1320,1020,1680),50,WHITE); rr(d,(60,1320,1020,1680),50,None,TEAL,8)
    rtext(d,(540,1380),f"מכינים ב־{steps} שלבים",f(64),TEAL)
    if total_min: rtext(d,(540,1480),f"זמן הכנה: {total_min:g} דקות",f(56),ORANGE)
    dots(d,0,steps); done(img,path)

def f_ingredients(title, items, path):
    img,d = new(); top_card(d,title)
    rr(d,(60,380,1020,1680),50,WHITE); rr(d,(60,380,1020,1680),50,None,TEAL,8)
    rtext(d,(540,420),"מצרכים",f(72),ORANGE)
    def label(name,amt,unit):
        unit = str(unit or "").strip()
        if isinstance(amt,(int,float)): amt = f"{amt:g}"
        amt = str(amt).strip()
        return f"{name}  ·  {amt}" if amt == "לפי הטעם" else f"{name}  ·  {amt} {unit}".strip()
    texts = [label(*i) for i in items]
    if len(texts) > 14: texts = texts[:13]+[f"ועוד {len(items)-13} מצרכים"]
    for size in (52,48,44,40,36,32):                       # largest size at which everything fits the card
        font = f(size); gap = 100 if size==52 else int(size*1.75); lh = int(size*1.25)
        blocks = [wrap(t,font,790) for t in texts]
        if sum(gap+(len(b)-1)*lh for b in blocks) <= 1090: break
    y = 560
    for lines in blocks:
        ell(d,(930,y+size*0.35,962,y+size*0.35+32),ORANGE)
        for j,ln in enumerate(lines): rtext(d,(900,y+j*lh),ln,font,TEAL,anchor="ra")
        y += gap+(len(lines)-1)*lh
    dots(d,0); done(img,path)

def f_step(title, n, caption, timer, pose, prog, cyc, ctx, path):
    img,d = new(); top_card(d,title); anim_scene2(d,pose,prog,cyc,ctx); bottom_card(d,n,caption,timer); dots(d,n); done(img,path)


def anim_final(d, title, items, prog, cyc):
    a=2*math.pi*cyc
    d.rectangle([0,420*S,1080*S,1000*S], fill=WALL)
    for x in range(0,1080,120): d.line([(x*S,420*S),(x*S,1000*S)], fill=(250,220,180), width=2*S)
    for y in range(420,1000,120): d.line([(0,y*S),(1080*S,y*S)], fill=(250,220,180), width=2*S)
    character(d,"x"); counter(d)
    draw_dish(d,540,1165,1.12,title,items)              # the finished dish, on the counter in front of her
    arm(d,(440,770),(330,985)); arm(d,(640,770),(750,985))
    for i,(sx,sy) in enumerate([(300,720),(790,690),(230,860),(860,860)]):   # sparkles
        r = 16+10*math.sin(a+i*1.6)
        poly(d,[(sx,sy-r*1.6),(sx+r*0.45,sy-r*0.45),(sx+r*1.6,sy),(sx+r*0.45,sy+r*0.45),(sx,sy+r*1.6),(sx-r*0.45,sy+r*0.45),(sx-r*1.6,sy),(sx-r*0.45,sy-r*0.45)],(255,205,70))

def f_final(title, items, prog, cyc, path):
    img,d = new(); top_card(d,title); anim_final(d,title,items,prog,cyc)
    rr(d,(60,1320,1020,1680),50,WHITE); rr(d,(60,1320,1020,1680),50,None,TEAL,8)
    rtext(d,(540,1400),"בתיאבון!",f(110),ORANGE); rtext(d,(540,1560),"כך נראית המנה המוכנה",f(50),TEAL)
    done(img,path)

def words(s): return len(str(s).split())


# ---------- fixed background music: generated by code, no copyright, same for every video ----------
def make_music(path, seconds):
    """Light 'kitchen cafe' bossa-style loop: plucked chords on the off-beat, walking bass, shaker, small wood-block ticks."""
    import wave, struct, random
    random.seed(7)                                   # same music every time
    sr = 44100; bpm = 112; beat = 60/bpm
    n = int(seconds*sr); buf = [0.0]*n
    # one bar per chord: Cmaj7  Am7  Dm7  G7  (classic cheerful loop)
    bars = [
      dict(root=130.81, ch=(261.63,329.63,392.00,493.88), mel=(659.26,587.33,523.25,392.00)),
      dict(root=110.00, ch=(220.00,261.63,329.63,392.00), mel=(659.26,523.25,440.00,523.25)),
      dict(root=146.83, ch=(220.00,293.66,349.23,440.00), mel=(587.33,523.25,440.00,349.23)),
      dict(root=98.00,  ch=(196.00,246.94,293.66,349.23), mel=(493.88,587.33,392.00,493.88)),
    ]
    def add(start, dur, fn):
        for k in range(int(dur*sr)):
            idx = start+k
            if idx >= n: break
            buf[idx] += fn(k/sr, k)
    def pluck(f, d, a):   # warm plucked string
        return lambda tt,k: a*math.exp(-tt/d)*min(1.0,k/(0.003*sr))*(math.sin(2*math.pi*f*tt)+0.35*math.sin(2*math.pi*2*f*tt)+0.12*math.sin(2*math.pi*3*f*tt))
    bar = 0
    while bar*4*beat < seconds:
        B = bars[bar % 4]; t0 = bar*4*beat
        for q in range(4):                                         # walking bass: root, fifth, root, fifth(up)
            f = B["root"]*(1.5 if q in (1,3) else 1.0)
            add(int((t0+q*beat)*sr), 0.5, pluck(f, 0.18, 0.55))
        for q in range(8):                                         # bossa comping: swung off-beat chord stabs
            if q in (1,3,4,6):
                st = int((t0+q*beat/2+(0.04 if q%2 else 0))*sr)
                for f in B["ch"]: add(st, 0.3, pluck(f, 0.09, 0.14))
        for q in range(8):                                         # shaker on every eighth
            add(int((t0+q*beat/2)*sr), 0.05, lambda tt,k,a=(0.07 if q%2 else 0.04): a*math.exp(-80*tt)*(random.random()*2-1))
        for q, f in enumerate(B["mel"]):                           # sparse sweet melody, one note a beat
            if q in (0,2,3):
                add(int((t0+q*beat)*sr), 0.5, pluck(f, 0.14, 0.22))
        add(int((t0+3.5*beat)*sr), 0.05, lambda tt,k: 0.25*math.exp(-60*tt)*math.sin(2*math.pi*1400*tt))   # wood-block tick
        bar += 1
    peak = max(1e-9, max(abs(x) for x in buf))
    fade = int(1.5*sr)
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        frames = bytearray()
        for j, x in enumerate(buf):
            g = min(1.0, j/fade, (n-j)/fade)
            frames += struct.pack("<h", int(32767*0.9*g*x/peak))
        w.writeframes(bytes(frames))

def load_recipe(arg):
    """קלט: קובץ JSON עם מתכון, או מזהה מתכון מתוך הטבלה. מחזיר rid, rows, ing."""
    if arg.lower().endswith(".json"):
        import json
        with open(arg, encoding="utf-8") as fh: d = json.load(fh)
        rid = str(d.get("id") or os.path.splitext(os.path.basename(arg))[0])
        steps = d.get("steps") or []
        rows = [[rid, d.get("name"), d.get("servings"), d.get("total_minutes"), k, st.get("title"),
                 st.get("narration"), st.get("caption"), st.get("ingredients"), st.get("timer")]
                for k, st in enumerate(steps, start=1)]
        ing = [(i.get("name"), i.get("qty"), i.get("unit")) for i in (d.get("ingredients") or [])]
        return rid, rows, ing
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise SystemExit("לקריאה מטבלה צריך: pip install openpyxl. אפשר גם להפעיל עם קובץ מתכון: python recipe_video.py recipe.json")
    rid = arg
    wb = load_workbook(XLSX or _find_xlsx(), data_only=True)
    rows = [[c.value for c in r] for r in wb["שלבים"].iter_rows(min_row=2) if r[0].value == rid]
    ing = [(r[1].value, r[2].value, r[3].value) for r in wb["מצרכים"].iter_rows(min_row=2) if r[0].value == rid]
    return rid, rows, ing

def run(arg):
    rid, rows, ing = load_recipe(arg)
    # ---- בדיקת שלמות: אם חסר פרט, לא מפיקים סרטון ושואלים ----
    missing = []
    empty = lambda v: v is None or str(v).strip() == ""
    if len(rows) != 5: missing.append(f"צריך בדיוק 5 שלבים, נמצאו {len(rows)}")
    if not ing: missing.append("אין אף מצרך ברשימת המצרכים")
    for k, r in enumerate(rows, start=1):
        for idx, label in ((1,"שם המתכון"),(2,"מספר מנות"),(3,"זמן הכנה כולל"),(5,"כותרת השלב"),
                           (6,"קריינות"),(7,"כתובית"),(8,"מצרכים בשלב")):
            if empty(r[idx]): missing.append(f"שלב {k}: חסר '{label}'")
        if not empty(r[6]) and len(str(r[6]).split()) > 25: missing.append(f"שלב {k}: הקריינות ארוכה מ-25 מילים")
        if not empty(r[7]) and len(str(r[7]).split()) > 12: missing.append(f"שלב {k}: הכתובית ארוכה מ-12 מילים")
    for name, qty, unit in ing:
        if empty(name): missing.append("יש שורה ברשימת המצרכים בלי שם מצרך")
        elif empty(qty): missing.append(f"למצרך '{name}' חסרה כמות (אפשר לכתוב 'לפי הטעם')")
    if missing:
        open("error.txt","w",encoding="utf-8").write("; ".join(missing))     # the workflow sends this reason to Make
        raise SystemExit("לא מפיקים סרטון: חסרים פרטים. יש לשאול את המשתמשת ולמלא:\n  - " + "\n  - ".join(missing))
    title, total_min = rows[0][1], rows[0][3]
    work = os.path.join(tempfile.gettempdir(), f"recipe_work_{rid}")
    shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    scenes = []  # (png pattern or single, duration, animated)
    for i in range(PHASES): f_title(title,total_min,5,i/PHASES,f"{work}/s1_{i}.png")
    scenes.append(("s1", 3.0, True))
    f_ingredients(title,ing,f"{work}/s2_0.png"); scenes.append(("s2", 6.0, False))
    def blend(items):
        """batter / dough: eggs, flour, sugar and melted things become one mass."""
        if dish_for(title) not in BAKED+("borek","balls") or not any(k=="egg" or c==(250,245,235) for k,c in items) or (dish_for(title)=="balls" and any(c in RAW for _,c in items)): return items
        choc = any(c==(95,58,42) for _,c in items)
        return [("cream",(120,75,52) if choc else (248,224,160))]+[x for x in items if x[0] in ("pieces","leaf","sauce") and x[1]!=(95,58,42) or x[1] in ((225,200,155),(105,60,40))]
    def dedupe(lst):
        out = []
        for x in lst:
            if x not in out: out.append(x)
        return out
    aroma = [] if "שום" in str(title) or "ג'ינג'ר" in norm(title) else [("powder",(255,245,210)),("powder",(240,215,160))]      # garlic, ginger: not visible on the plate
    everything = [i for i in parse_ings(", ".join(str(i[0]).split(",")[0] for i in ing)) if i not in aroma]
    dish, unit = dish_for(title, everything), unit_of(title)
    state = {"pan":[], "pot":[], "tray":[], "bowl":[], "blender":[], "board":[], "side":[]}; pending = []; prev_vessel = None; formed = False; cooked = []; dough_made = False; beaten = False
    will_form = any(anyof(norm(r[5])+" "+norm(r[6]),FORM) and not anyof(norm(r[5])+" "+norm(r[6]),HEAT+OVEN) and dish not in ("cookies","pancake","latke") for r in rows)
    salad = dish == "salad" or "סלט" in str(title); UW = ("קציצ","כדור","כיסונ","קובה","קובות","לביב","פיתות","בורקס","ממולא","הירקות","גיוז","אותם","אותן")
    for k,r in enumerate(rows, start=1):
        step_title, narr, caption, timer, step_ings = norm(r[5]), norm(r[6]), r[7], r[9], r[8]
        dur = max(4.0, 1.5 + words(narr)/2.3); txt = step_title+" "+narr
        ings = parse_ings(step_ings); heat = anyof(txt,HEAT)
        if anyof(narr,("מגישים עם","מגישים על","ומגישים לצד")):                 # a side dish goes on the plate, not into the pan
            side = re.split("מגישים עם|מגישים על|ומגישים לצד",narr,maxsplit=1)[1]; ings = [i for i in ings if i not in parse_ings(re.sub(r"[.,]"," ",side)) or i[0] in ("leaf","powder")]
        action, vessel = decide(k, step_title, txt, ings, state, prev_vessel, dish, unit, formed, salad)
        pose = {"cook":vessel,"chop":"chop","serve":"serve","oven":"oven","tray":"tray","form":"form","preheat":"oven"}[action]
        if action == "preheat":
            ctx = dict(vessel=None, prev=[], new=[], preheat=True)
        elif action == "chop":
            ctx = dict(vessel=None, prev=[], new=ings); pending += ings
        elif action == "form":
            if dish == "stuffed": state["tray"] = []
            fill = state["bowl"] or state["blender"] or state["pan"] or pending or ings or everything; state["pan"] = []; state["blender"] = []
            ctx = dict(vessel=None, prev=[], new=[], unit=unit, fill=fill); state["bowl"] = []; pending = [unit]; formed = True
        elif action == "serve":
            ctx = dict(title=title, seen=everything, vessel="plate", prev=[], new=[], src=[]); prev_vessel = "plate"
        else:
            prep = "מגש" in txt and not heat and vessel == "tray"                 # a tray being prepared: nothing is moved into it
            moved = []
            if not prep:
                own = solid(ings); first = narr.split(" ")[0] if narr else ""
                heating = anyof(txt,("מחממים שמן","מחממים מחבת","מחממים ווק","מחממים שכבה","מחממים סיר")) and not own and vessel in ("pan","pot")
                if vessel in ("pot","pan") and state[vessel] and heat and not anyof(first,ADD) and not anyof(txt,ALLIN+MIXED) and own and not [i for i in own if i in state[vessel]] and dish != "soup" and (vessel=="pot" or anyof(first,("מטגנ","צולים","צורב","קולים")) and "מוסיפ" not in txt and dish not in ("stew","shak")):
                    state["side"] += state[vessel]; state[vessel] = []                                    # that part is ready and set aside
                if vessel == "pot" and state["pot"] and dish != "soup" and anyof(first,("ממיס","מטגנ")) and not anyof(txt,ALLIN): state["side"] += state["pot"]; state["pot"] = []
                for v in ("side","board","bowl","blender","pan","pot","tray"):
                    if v == vessel or not state[v]: continue
                    if heating: continue                                                    # only heating the pan / the oil
                    shared = [i for i in solid(ings) if i in state[v]]
                    if salad and vessel == "bowl": go = shared or anyof(txt,ALLIN)
                    elif vessel == "blender": go = v in ("bowl","side") and (not own or (shared and not salad)) or anyof(txt,ALLIN)
                    elif v == "blender": go = shared or anyof(txt,MIXED+ALLIN) or anyof(first,ADD)
                    elif vessel in ("pan","pot") and v == "tray" and formed and unit in state[v]: go = not own
                    elif v in ("pan","pot","bowl") and vessel == "tray" and anyof(first,("יוצק","מוזג","שופכ")): go = True
                    elif v in ("pan","pot") and vessel == "tray" and "רוטב" in txt: go = True
                    elif v in ("tray","pan") and vessel == "bowl" and dish in BAKED+("balls",): go = (shared and dish in BAKED) or anyof(txt,("מחית","מועכ")) or v == "pan" and not solid([i for i in state[v] if i[1] != (95,58,42)])
                    elif v == "board": go = vessel in ("tray","pan","pot","bowl")
                    elif v == "side": go = shared or anyof(txt,ALLIN)
                    elif vessel == "board": go = v == "bowl"
                    elif v == "bowl": go = shared or anyof(txt,MIXED+ALLIN) and vessel != "bowl" or (not own and not solid(pending))
                    else: go = shared and vessel != "bowl" or anyof(txt,ALLIN) and vessel != "bowl" and heat | anyof(step_title,("מערבב","מקפיצ","מאחד")) or (vessel == "bowl" and dish in BAKED and v == "pan") or (vessel == "tray" and not state["tray"] and not own)
                    if go:
                        stuff = state[v]
                        if v in ("bowl","board") and vessel not in ("bowl","blender"): stuff = [("cream",BEATEN) if i[0]=="egg" and beaten and dish not in BAKED and unit is None and not any(j[1]==(250,245,235) for j in stuff) else i for i in stuff]; stuff = [("powder",(250,215,120)) if i[0]=="egg" and len(state[v])>1 and dish not in ("omelet","shak") else i for i in blend(stuff)]
                        if vessel == "pot" and v == "pan" and dish not in ("soup","stew"): continue
                        moved += stuff; state[v] = []
            sauce_only = vessel == "bowl" and any(i[0] in LIQUID for i in ings) and not solid([i for i in ings if i != ("pieces",(250,225,80))])
            use = [] if prep or sauce_only or heating_only(txt,ings,vessel) else pending
            if use and not formed and (vessel == "blender" or vessel == "bowl" and dish in ("dessert","cake","drink")) and ings and not anyof(txt,ALLIN) and not [i for i in use if i in ings]: use = []      # cut fruit waits for its own step
            if use and formed and pending == [unit] and solid(ings) and not anyof(txt,UW+ALLIN) and vessel != "tray": use = []      # shaped pieces wait until they are called for
            if use is pending: pending = []
            incoming = dedupe(use+moved+ings)
            if ("cream",BEATEN) in incoming: incoming = [i for i in incoming if i[0]!="egg"]
            if vessel == "tray" and dish not in ("shak",): incoming = [("powder",(250,215,120)) if i[0]=="egg" else i for i in incoming]
            if unit and unit[0]=="disc" and dish=="cookies" and action!="oven": will = True
            else: will = will_form
            if unit and not formed and not will and vessel in ("pan","tray","pot") and (solid(incoming) or dish=="cookies" and (incoming or state["tray"])) and (use or moved or anyof(txt,UW)) and anyof(txt,FORM+FRY+OVEN+("קציצ","מסדרים")) and "קוצצ" not in txt:
                incoming = [unit]+[i for i in incoming if i[0] in ("oil","sauce") and dish!="cookies"]; formed = True
                if dish=="cookies": state["tray"] = []
            if formed and vessel == "pan" and "מים" in txt: incoming.append(("cream",WATER))
            prev = list(state[vessel]) if not prep else []
            if any(i[1]==WATER for i in prev) and any(i[0]=="sauce" for i in prev+incoming): prev = [i for i in prev if i[1]!=WATER]
            new = [i for i in incoming if i not in prev]
            new.sort(key=lambda i: 0 if i[0]=="oil" and anyof(txt,FRY) else 1)              # oil first, then the food
            if not prep: state[vessel] = dedupe(prev+new)
            ctx = dict(title=title, seen=everything, vessel=vessel, prev=prev, new=new, src=[i for i in moved if i in new], done=list(cooked), rolling=anyof(txt,ROLL), cut=anyof(txt,("חורצ","חותכ")), dough=next((i[1] for i in prev+new if i[0]=="cream"),None), grind="טוחנ" in txt or "מרסק" in txt or "חלק" in txt, lid="מכסים" in txt,
                       heat=heat or vessel=="pot" or (bool(state["pan"]) and vessel=="pan" and bool(prev)), water=vessel!="pot" or anyof(txt,("מים","מסננ")) or anyof(txt,STARCH) or dish=="soup")
            if vessel=="bowl" and anyof(txt,("טורפ","מקציפ","מקשקש")): beaten = True
            FL = (250,245,235); is_dough = vessel=="bowl" and any(i[1]==FL for i in state["bowl"]) and (dough_made or "בצק" in txt or "לשים" in txt) and not any(i[1] in RAW for i in state["bowl"])
            ctx.update(txt=txt, dough_c=((120,78,55) if any(i[1]==(95,58,42) for i in state["bowl"]) else (246,226,176)) if is_dough else None, dough_made=dough_made and is_dough,
                       cover=vessel=="bowl" and (anyof(txt,("מתפיח","מכסים","עוטפים","לנוח","לתפוח")) or is_dough and "מקרר" in txt), rising=anyof(txt,("תפיח","תפוח ","לתפוח")))
            dough_made = is_dough if vessel=="bowl" else dough_made
            if vessel in ("pan","pot") and (heat or vessel=="pot") or action == "oven": cooked += [i for i in state[vessel] if i not in cooked]
            prev_vessel = vessel
        ctx["title"] = title
        nfr = max(2, int(round(dur*FPS_ANIM))+1)
        for i in range(nfr): f_step(title,k,caption,timer,pose,i/(nfr-1),(i%FPS_ANIM)/FPS_ANIM,ctx,f"{work}/s{k+2}_{i}.png")
        scenes.append((f"s{k+2}", dur, True))
    # fixed final scene: the finished dish on a serving plate
    final_items = everything
    nfr = int(round(4.0*FPS_ANIM))+1
    for i in range(nfr): f_final(title,final_items,i/(nfr-1),(i%FPS_ANIM)/FPS_ANIM,f"{work}/s8_{i}.png")
    scenes.append(("s8", 4.0, True))
    parts = []
    for name, dur, animated in scenes:
        tmp, final = f"{work}/{name}.tmp.mp4", f"{work}/{name}.mp4"
        fade = f"fade=t=in:st=0:d=0.3:color=0xFFF4E0,fade=t=out:st={dur-0.3:.2f}:d=0.3:color=0xFFF4E0"
        if animated:
            inp = ["-loop","1","-framerate",str(FPS_ANIM),"-i",f"{work}/{name}_%d.png"]
        else:
            inp = ["-loop","1","-framerate","30","-i",f"{work}/{name}_0.png"]
        cmd = [FFMPEG,"-y","-loglevel","error"]+inp+["-t",f"{dur:.2f}","-vf",f"fps=30,format=yuv420p,{fade}",
               "-c:v","libx264","-crf","18","-preset","veryfast","-pix_fmt","yuv420p","-r","30",tmp]
        subprocess.run(cmd, check=True); os.rename(tmp, final); parts.append(final)
    lst = f"{work}/list.txt"
    open(lst,"w").write("".join(f"file '{p}'\n".replace("\\","/") for p in parts))
    out = f"{OUT_DIR}/{rid}.mp4"; tmpout = f"{OUT_DIR}/{rid}.tmp.mp4"
    subprocess.run([FFMPEG,"-y","-loglevel","error","-f","concat","-safe","0","-i",lst,"-c","copy",tmpout], check=True)
    wav = f"{work}/music.wav"; total = sum(d for _,d,_ in scenes); make_music(wav, total)
    subprocess.run([FFMPEG,"-y","-loglevel","error","-i",tmpout,"-i",wav,"-map","0:v","-map","1:a","-c:v","copy",
                    "-c:a","aac","-b:a","128k","-af","volume=0.35","-shortest",tmpout.replace(".tmp.mp4",".music.mp4")], check=True)
    os.remove(tmpout); os.rename(tmpout.replace(".tmp.mp4",".music.mp4"), out)
    print("saved", out, "scenes:", [(n, round(d,1)) for n,d,_ in scenes])

if __name__ == "__main__":
    run(sys.argv[1])
