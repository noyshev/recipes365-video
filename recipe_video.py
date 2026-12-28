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
STARCH = ("אטריות","פסטה","ספגטי","נודלס","אורז","מרק")
HEAT = ("מטגנ","מבשל","מחממ","מקפיצ","צולים","מאדים","מזהיב","אופים","מרתיח","כיריים","מחבת","סיר")
COLD = ("ממליח","סוחט","משרים","לשים","טורפים","בקערה")
def pose_for(title):
    if "מבשל" in title and any(k in title for k in STARCH): return "pot"
    for pose, keys in RULES:
        if any(k in title for k in keys): return pose
    return "pan"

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
    ("פלפל שחור","powder",(70,60,55)), ("פלפל לבן","powder",(225,215,195)), ("שומשום","powder",(240,225,185)),
    ("פסטו","sauce",(110,150,60)), ("חומץ","oil",(190,120,70)), ("יין","oil",(140,40,60)), ("סילאן","oil",(110,60,30)), ("מייפל","oil",(190,110,40)), ("סויה","sauce",(95,55,35)),
    ("תפוח עץ","pieces",(225,235,170)), ("תפוחי עץ","pieces",(225,235,170)), ("בננ","pieces",(250,230,130)), ("פירורי","powder",(215,165,95)), ("אבקת","powder",(250,245,235)), ("קקאו","powder",(95,58,42)), ("כרובית","pieces",(245,240,225)),
    ("אטריות","pasta",(235,205,120)), ("נודלס","pasta",(235,205,120)), ("שמנת","cream",(250,245,232)), ("בצל ירוק","leaf",(100,175,80)),
    ("כרוב","pieces",(190,215,140)), ("תרד","leaf",(60,130,60)), ("כוסברה","leaf",(80,160,70)), ("שמיר","leaf",(80,160,70)),
    ("ברוקולי","pieces",(70,140,70)), ("פטריות","pieces",(205,180,150)), ("חציל","pieces",(110,70,120)), ("מלפפ","pieces",(130,190,100)), ("עגבניות שרי","pieces",(215,60,50)),
    ("בטטה","pieces",(235,130,60)), ("תירס","pieces",(250,210,70)), ("אפונה","pieces",(120,185,80)), ("גבינ","pieces",(255,240,190)),
    ("בשר","pieces",(130,75,55)), ("סלמון","pieces",(245,150,115)), ("עדשים","pieces",(170,110,60)), ("חומוס","pieces",(235,205,140)),
    ("תפוח אדמה","potato",(214,170,100)), ("קמח","powder",(250,245,235)), ("ביצ","egg",(250,250,245)), ("חלב קוקוס","cream",(245,240,225)), ("עגבני","sauce",(205,60,40)), ("רוטב","sauce",(205,60,40)),
    ("שמן","oil",(240,200,70)), ("מלח","powder",(255,255,255)), ("פפריקה","powder",(205,90,40)), ("כמון","powder",(160,110,60)),
    ("תבלין","powder",(200,150,60)), ("קארי","powder",(230,170,40)), ("בזיליקום","leaf",(80,160,70)), ("פטרוזיליה","leaf",(80,160,70)),
    ("עירית","leaf",(80,160,70)), ("פסטה","pasta",(235,205,120)), ("ספגטי","pasta",(235,205,120)), ("פנה","pasta",(235,205,120)),
    ("אטריות","pasta",(235,205,120)), ("שוקי","chicken",(190,110,55)), ("חזה עוף","chicken",(190,110,55)), ("עוף","chicken",(190,110,55)),
    ("תפוחי אדמה","potato",(214,170,100)), ("בצל","pieces",(245,225,170)), ("שום","pieces",(255,245,210)), ("פלפל","pieces",(215,60,50)),
    ("גזר","pieces",(240,140,40)), ("קישוא","pieces",(150,190,90)), ("לימון","pieces",(250,225,80)), ("אורז","pieces",(250,250,240)),
    ("טופו","pieces",(245,235,200)),
    ("חמאה","oil",(250,215,100)), ("סוכר","powder",(255,255,255)), ("בננ","pieces",(250,230,130)), ("שוקולד","pieces",(95,58,42)),
    ("גלידה","scoop",(255,232,190)), ("תות","pieces",(215,50,60)),
    ("מוצרלה","pieces",(255,248,225)), ("פרמזן","powder",(250,230,160)), ("ריקוטה","pieces",(255,252,245)), ("לזניה","pasta",(235,205,120)),
    ("קוסקוס","powder",(240,210,130)), ("בקר","pieces",(130,75,55)), ("קציצ","pieces",(130,75,55)), ("דג","pieces",(240,225,205)),
    ("פילה","pieces",(240,225,205)), ("אצות","leaf",(45,90,60)), ("חסה","leaf",(130,195,90)), ("סלרי","leaf",(150,200,110)),
    ("זיתים","pieces",(75,70,60)), ("לחמני","pieces",(215,165,95)), ("לחם","powder",(215,165,95)), ("שקדים","pieces",(225,190,145)),
    ("אגוז","pieces",(165,115,75)), ("ג'ינג'ר","pieces",(235,210,150)), ("צ'ילי","powder",(200,50,35)), ("שמרים","powder",(205,175,130)),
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
LIQUID = ("sauce","cream","oil")
UNSEEN = [(225,205,170),(205,150,95),(190,200,130),(225,170,110),(200,120,90),(235,220,150)]; _unseen = []
def parse_ings(text):
    out = []
    if not text or "אין" in str(text): return out
    for part in str(text).split(","):
        for key, kind, col in KINDS:
            if key in part:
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
COUNT = dict(ball=6, pieces=16, powder=18, leaf=7, pasta=9, egg=3, potato=5, chicken=4, scoop=1)
def draw_solid(d, kind, col, x, y):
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
    for kind,col,fr in items:
        if kind in LIQUID and fr>0:
            cur = lerp(cur, col, fr*(0.55 if kind=="oil" else 1.0))
            if kind=="sauce": sauce = col
    inset = 30 if shallow else 0
    ell(d,(E[0]+inset,E[1]+inset//3,E[2]-inset,E[3]-inset//3),cur)
    for kind,col,fr in items:
        if kind in LIQUID or fr<=0: continue
        if kind in ("potato","chicken") and not plate: continue
        if kind=="pasta" and sauce: col = lerp(col, sauce, 0.5)      # pasta mixed in sauce takes its colour
        n = COUNT.get(kind,10); show = int(round(n*fr))
        pts = spots(zlib.crc32(f"{kind}{col}".encode()), n, (E[0]+10,E[1]+4,E[2]-10,E[3]-4))
        if kind=="ball": cx,cy=(E[0]+E[2])/2,(E[1]+E[3])/2; pts=[(cx-78,cy-8),(cx,cy-12),(cx+78,cy-8),(cx-112,cy+8),(cx-38,cy+12),(cx+42,cy+12)]
        if kind=="scoop": pts=[((E[0]+E[2])/2+30,(E[1]+E[3])/2-6)]
        for (x,y) in pts[:show]: draw_solid(d,kind,col,x,y)
    return cur

def hand_drop(d, kind, col, hx, hy, ty, cyc):
    """the visible 'adding' action: hand above the vessel, ingredient falling in."""
    if kind in LIQUID:
        rr(d,(hx-34,hy-46,hx+22,hy+10),8,col); rr(d,(hx-34,hy-46,hx+22,hy-30),6,(255,255,255))
        line(d,[(hx-30,hy+8),(hx-30,ty)],col,9)
    elif kind=="egg":
        u=(cyc*2)%1; ell(d,(hx-22,hy+20+u*(ty-hy-30),hx+22,hy+54+u*(ty-hy-30)),(250,250,245))
    else:
        for i in range(7):
            u=(cyc*2+i/7)%1; x=hx+((i*29)%70)-35; y=hy+28+u*(ty-hy-28)
            if kind=="powder": ell(d,(x-5,y-5,x+5,y+5),col)
            elif kind=="leaf": ell(d,(x-12,y-6,x+12,y+6),col)
            elif kind=="pasta": line(d,[(x-14,y),(x,y-6),(x+14,y)],col,7)
            elif kind=="ball":
                if i%3==0: ell(d,(hx-22,y-18,hx+22,y+16),col)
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
    for kind,col,fr in others:
        if fr<=0: continue
        if kind in LIQUID:
            ell(d,(x0+14,964,x0+406,992),lerp((160,170,180),col,(0.95 if kind=="cream" else 0.35)*fr)); continue
        n=COUNT.get(kind,10); pts=spots(zlib.crc32(f"{kind}{col}".encode()),n,(x0+14,946,x0+406,994))
        for (x,y) in pts[:int(round(n*fr))]: draw_solid(d,kind,col,x,y)

def windows(new, lo=0.08, hi=0.72):
    m=len(new); w=(hi-lo)/max(1,m)
    return [(lo+i*w, lo+(i+1)*w) for i in range(m)]

# ---------- the finished dish: one fixed drawing per dish type, chosen by the recipe name ----------
DISHES = [("drink",["שייק","סמוזי","משקה","לימונדה"]), ("pizza",["פיצה","פוקצ"]), ("burger",["המבורגר","בורגר"]), ("sandwich",["כריך","סנדוויץ","טוסט","סביח","שווארמה","טורטי","טאקו","בוריטו","ראפ"]),
          ("balls",["קציצ","כדורי","פלאפל","קבב","קובה"]), ("bake",["לזניה","פשטיד","מוסקה","קיש(?!ו)","מאפה","קוגל","בורקס"]), ("soup",["מרק","דייס"]), ("shak",["שקשוקה"]), ("omelet",["אומלט","חבית","פריטטה"]),
          ("stuffed",["ממולא"]), ("pancake",["פנקייק","לביב","בלינצ","קרפ"]), ("cookies",["עוגיות","עוגיית","כדורי שוקולד"]), ("cake",["עוגה","עוגת","בראוני","מאפינ","קאפקייק","טארט"]),
          ("dessert",["מוס(?![א-ת])","פודינג","גלידה","מלבי","קרם","קינוח","יוגורט","גרנולה","פנקוטה"]), ("bread",["לחם","לחמני","חלה","חלות","פיתות","פיתה","ג'בטה","באגט"]),
          ("pasta",["פסטה","ספגטי","נודלס","אטריות","פנה(?![א-ת])","ניוקי","רביולי","פטוצ'יני","לינגוויני","פאד תאי"]), ("salad",["סלט","טאבולה"]),
          ("stew",["תבשיל","גולאש","קארי","קדרה","קדירה","נזיד","חמין","צ'ולנט","צ'ילי קון","חריימה","צלי"]), ("rice",["אורז","ריזוטו","קוסקוס","מג'דרה","קינואה","פתיתים","בורגול","פאייה"]),
          ("dip",["^חומוס","^ממרח","^טחינה","^מטבוחה","^גוואקמולי","^פסטו","^רוטב","^ריבת"]), ("fillet",["דג(?!נ)","דגי(?!ם? ?ני)","סלמון","לברק","דניס","אמנון","שניצל","סטייק","טונה","פילה","פרגית","פרגיות","אנטריקוט"]),
          ("chicken",["עוף","שוקי","כרעי","כנפי","הודו"])]
def dish_for(name, items=()):
    """dish type from the recipe name; if the name says nothing, from its ingredients; otherwise a neat general heap."""
    for dish, keys in DISHES:
        for k in keys:
            if re.search((k[0] if k[0]=="^" else r"(?<![א-ת])[והבלמש]?")+k.lstrip("^"), str(name).strip()): return dish
    kinds=[a for a,_ in items]
    if "pasta" in kinds: return "pasta"
    if ("pieces",(250,250,240)) in items: return "rice"
    if "chicken" in kinds: return "chicken"
    if kinds.count("leaf")>=2 and "sauce" not in kinds: return "salad"
    return "mound"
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
    o=Pl(d,cx,cy,k); has=lambda kd:[c for a,c in items if a==kd]
    sauce=(has("sauce") or [None])[0]; cream=(has("cream") or [None])[0]; leaves=has("leaf"); green=leaves[0] if leaves else None
    if t not in ("soup","stew","salad","pizza","shak","bread"):
        o.e(0,16,312,80,(196,160,115)); o.e(0,4,304,76,(205,205,214)); o.e(0,0,300,74,WHITE); o.e(0,3,232,54,(240,240,244))
    def garnish(pts,L=26):
        if green:
            for i,(x,y) in enumerate(pts): leaf(o,x,y,green,i*2.1-0.5,L)
    if t=="balls":
        falafel="פלאפל" in str(name); kebab="קבב" in str(name); col=(168,120,58) if falafel else (138,80,55)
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
        solid=[(a,c2) for a,c2 in items if a=="pieces"]+[("pieces",c2) for a,c2 in items if a=="chicken"]
        topping(o,solid,100 if sauce else 180,34 if sauce else 108,14 if sauce else 24,9 if sauce else 26,34,0.85,y0=-70 if sauce else 0); garnish([(-22,-132),(20,-138),(4,-118)] ,27)
        if not sauce and leaves: garnish([(-110,-50),(100,-60),(-40,-20),(70,-8)],18)
    elif t=="salad":
        bowl(o); g=green or (130,195,90); 
        for i,(x,y) in enumerate(spread(8,22,222,92,30,34)): leaf(o,x,y-40,light(g,0.12*(i%3)),i*1.7,40)
        solid=[(a,c) for a,c in items if a=="pieces"]+([("pieces",(215,60,50))] if sauce==(205,60,40) else [])+[("pieces",c) for a,c in items if a in("chicken","potato")]; topping(o,solid,212,96,26,34,31,1.05,y0=-42)
        if has("pasta"):
            for i,(x,y) in enumerate(spread(3,12,170,70,10,36)): o.ln([(x+30*math.cos(q*0.4+i),y-44+13*math.sin(q*0.4+i)) for q in range(11)],(240,212,130),7)
        o.pg([(-268*math.cos(q*math.pi/24),-46+62*math.sin(q*math.pi/24)) for q in range(25)]+[(268*math.cos(q*math.pi/24),-46+74*math.sin(q*math.pi/24)) for q in range(25)],light((120,170,190),0.45))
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
            tray_contents(T,330,items)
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
        ky = 28*max(0,s)
        rr(d,(330,990,750,1050),14,(240,215,170))
        if prog<0.75: draw_solid(d,"potato" if kind=="potato" else "pieces",col,540,975) if kind in("potato","pieces") else ell(d,(480,940,600,1000),col)
        arm(d,(440,770),(520,930)); arm(d,(640,770),(640,900+ky))
        poly(d,[(640,880+ky),(790,860+ky),(790,905+ky),(640,915+ky)],STEEL); rr(d,(610,890+ky,650,925+ky),8,DARK)
        for i in range(6):
            if prog>0.1+0.12*i: rr(d,(560+i*32,978,586+i*32,1000),5,col)
        return
    # ------------------------------------------------ pan / pot / plate / tray vessels
    vessel = ctx.get("vessel") or "pan"
    if pose=="serve": vessel="plate"
    if pose=="tray": vessel="tray"
    if vessel=="tray":
        tray_contents(d,330,items)
        E=(330,950,750,1000); ty=975; hx=540
    elif vessel=="plate":
        b=0
        draw_dish(d,540,972,0.6,ctx.get("title",""),ctx.get("seen",[])+[(k,col) for k,col,fr in items if fr>0.5 and (k,col) not in ctx.get("seen",[])])
        E=(400,935,680,1000); ty=965; hx=560
    elif vessel=="bowl":
        d.pieslice([360*S,800*S,720*S,1030*S],0,180,fill=(120,170,190)); rr(d,(480,1015,600,1032),6,(95,145,165))
        E=(360,885,720,945); ell(d,E,(150,195,212)); E=(374,891,706,939); ty=915; hx=560
        draw_contents(d,E,items,(228,238,242))
    else:
        top = 880 if vessel=="pan" else 840
        rr(d,(300,1000,780,1070),12,DARK); rr(d,(360,top,700,1010),30,DARK); rr(d,(700,top+20,880,top+50),14,DARK)
        E=(372,top+8,688,top+70); ty=top+40; hx=560
        base = (170,210,225) if vessel=="pot" else (62,58,62)
        cur = draw_contents(d,E,items,base)
        if any(k in LIQUID or k=="pasta" for k,_,_ in items) and prog>0.25 and not ctx.get("lid"):
            for i,x in enumerate((362,712)):          # steam rises beside her, not over the white shirt
                o=14*math.sin(a+i*1.7); line(d,[(x,top-10),(x-20+o,top-60),(x+20-o,top-110),(x+o,top-160)],(255,255,255),10)
        if ctx.get("lid"):
            lift = 90*(1-clamp((prog-0.1)/0.3))
            ell(d,(352,top-30-lift,708,top+60-lift),(150,160,170)); rr(d,(510,top-52-lift,550,top-26-lift),8,DARK)
    # hand + actions
    left_hand = (860,top+35) if vessel in("pan","pot") else (715,915) if vessel=="bowl" else (400,975)
    hs, as_ = ((640,770),(440,770)) if vessel in("pan","pot","bowl") else ((440,770),(640,770))   # holding arm / working arm: never crossed
    if active:
        k,col = active
        hy = 800 if vessel!="tray" else 840
        if k in ("potato","chicken") and vessel=="tray":
            wi=[w for (kk,cc),w in zip(new,wins) if kk==k][0]; fr=clamp((prog-wi[0])/(wi[1]-wi[0]))
            n=int(round(4*fr)); px=330+34+max(0,min(7,2*max(0,n-1)+(0 if k=="potato" else 1)))*48
            arm(d,hs,left_hand); arm(d,as_,(px+10,900+16*max(0,s)))
        else:
            hxx=hx+20*c
            arm(d,hs,left_hand); arm(d,as_,(hxx,hy))
            if (k,col) in ctx.get("src",[]): rr(d,(hxx-70,hy-34,hxx+4,hy+26),10,DARK); rr(d,(hxx-66,hy-30,hxx,hy-12),6,(170,210,225))
            hand_drop(d,k,col,hxx,hy,ty,cyc)
    elif vessel in ("pan","pot","bowl") and prog>0.72 and not ctx.get("lid"):
        hxx,hyy=560+22*c,855+10*s
        arm(d,hs,left_hand); arm(d,as_,(hxx,hyy)); line(d,[(hxx,hyy),(hxx-40,hyy+70)],(180,130,80),12)
    elif pose=="serve":
        arm(d,(440,770),(400,960)); arm(d,(640,770),(680,960))
    else:
        arm(d,hs,left_hand if vessel!="tray" else (390,960)); arm(d,as_,(520,900) if vessel in("pan","pot","bowl") else (700,940))

def top_card(d, title):
    rr(d,(60,70,1020,320),50,WHITE); rr(d,(60,70,1020,320),50,None,ORANGE,8)
    rtext(d,(540,100),"מתכון",f(44),ORANGE); sz = 96
    while sz > 40 and _len(f(sz), title) > 880*S: sz -= 4
    rtext(d,(540,160+(96-sz)//2),title,f(sz),TEAL)

def dots(d, step, n=5):
    for i in range(n):
        cx = 540+(i-(n-1)/2)*60
        ell(d,(cx-16,1750,cx+16,1782),ORANGE if i+1==step else (235,215,185))

def bottom_card(d, step, caption, timer):
    rr(d,(60,1320,1020,1680),50,WHITE); rr(d,(60,1320,1020,1680),50,None,TEAL,8)
    ell(d,(860,1350,990,1480),ORANGE); rtext(d,(925,1372),str(step),f(92),WHITE); rtext(d,(925,1490),"שלב",f(34),TEAL)
    font = f(56); y = 1385; lh = 72
    if len(wrap(caption,font,690)) > 2: font = f(44); lh = 58   # long caption: smaller so it doesn't hit the timer
    for ln in wrap(caption,font,690)[:3]:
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
        return f"{name}  ·  {amt} {unit}".strip() if amt[:1].isdigit() or amt[:1] in "½¼¾⅓⅔" else f"{name}  ·  {amt}"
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
        raise SystemExit("לא מפיקים סרטון: חסרים פרטים. יש לשאול את המשתמשת ולמלא:\n  - " + "\n  - ".join(missing))
    title, total_min = rows[0][1], rows[0][3]
    work = os.path.join(tempfile.gettempdir(), f"recipe_work_{rid}")
    shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    scenes = []  # (png pattern or single, duration, animated)
    for i in range(PHASES): f_title(title,total_min,5,i/PHASES,f"{work}/s1_{i}.png")
    scenes.append(("s1", 3.0, True))
    f_ingredients(title,ing,f"{work}/s2_0.png"); scenes.append(("s2", 6.0, False))
    seen = []                                              # everything used so far: this is what the finished dish shows
    def blend(items):
        """batter / dough: eggs, flour, sugar and melted things become one mass."""
        if dish_for(title) not in ("cake","cookies","pancake","bread","bake") or not any(k=="egg" or c in ((250,245,235),) for k,c in items): return items
        choc = any(c==(95,58,42) for _,c in items)
        return [("cream",(120,75,52) if choc else (248,224,160))]+[x for x in items if x[0] in ("pieces","leaf") and x[1]!=(95,58,42)]
    state = {"pan":[], "pot":[], "tray":[], "bowl":[]}; pending = []; prev_vessel = None; shaped = False
    for k,r in enumerate(rows, start=1):
        step_title, narr, caption, timer, step_ings = r[5], r[6], r[7], r[9], r[8]
        dur = max(4.0, 1.5 + words(narr)/2.3)
        pose = pose_for(step_title)
        ings = parse_ings(step_ings)
        def dedupe(lst):
            out = []
            for x in lst:
                if x not in out: out.append(x)
            return out
        if pose == "chop":
            ctx = dict(vessel=None, prev=[], new=ings); pending += ings
        else:
            vessel = {"oven":"tray","tray":"tray","pot":"pot","season":(prev_vessel if prev_vessel in ("tray","pot") else "pan"),"serve":"plate"}.get(pose,"pan")
            if "מערבבים" in step_title: vessel = "pan"
            heated = state["pan"]+state["pot"]+state["tray"]
            txt = step_title+" "+narr
            batter = dish_for(title) in ("cake","cookies","pancake","bread","bake")
            if vessel == "pan" and "תבנית" in txt and not any(k in txt for k in ("מטגנ","מחבת")): vessel = "tray"
            if batter and vessel == "pan" and any(k in txt for k in ("מערבב","בלילה","בצק","מקציפ","טורפ","לשים")) and not any(k in txt for k in ("מטגנ","מחבת","מבשל","מחממ")):
                vessel = "bowl"; pending = state["pan"]+pending; state["pan"] = []; heated = state["pot"]+state["tray"]
            if vessel == "tray" and not state["tray"] and not pending and not state["bowl"]: pending = state["pan"]+state["pot"]; state["pan"] = []; state["pot"] = []; heated = []
            if vessel != "plate" and (any(k in step_title for k in COLD) or (not heated and pose != "pot" and (state["bowl"] or any(k in step_title for k in ("מערבבים","מתבלים"))) and vessel == "pan" and not any(k in step_title+" "+narr for k in HEAT))): vessel = "bowl"
            if vessel == "plate": heated = heated+state["bowl"]
            elif vessel != "bowl": pending = [("powder",(250,215,120)) if x[0]=="egg" else x for x in blend(state["bowl"])]+pending; state["bowl"] = []      # the bowl is emptied into the next vessel
            if vessel in ("pan","pot","tray") and dish_for(title) in ("balls","burger") and not shaped and any(k in ("pieces","chicken") for k,_ in pending) and any(w in step_title+" "+narr for w in ("יוצרים","מעצבים","קציצ","כדור","קבב","מטגנ","צולים","אופים","מסדרים")):
                pending = [("ball",(168,120,58) if "פלאפל" in title else (138,80,55))]; shaped = True      # the mixture becomes balls
            allk = dedupe(heated)
            src = []
            if vessel == "plate":
                prev = allk; new = [x for x in dedupe(pending+ings) if x not in prev]
            elif "מערבבים" in step_title and vessel == "pan":      # things from other vessels are tipped in and merge
                prev = list(state["pan"]); src = [x for x in allk if x not in prev]
                new = dedupe(src + [x for x in dedupe(pending+ings) if x not in allk])
                state["pan"] = dedupe(prev+new)
            else:
                prev = list(state[vessel])
                new = [x for x in dedupe(pending+ings) if x not in prev]
                state[vessel] = dedupe(prev+new)
            pending = []
            ctx = dict(title=title, seen=list(seen), vessel=vessel, prev=prev, new=new, src=src, lid=("מכסים" in step_title))
            if vessel != "plate": prev_vessel = vessel
        seen = dedupe(seen+ings)
        nfr = max(2, int(round(dur*FPS_ANIM))+1)
        for i in range(nfr): f_step(title,k,caption,timer,pose,i/(nfr-1),(i%FPS_ANIM)/FPS_ANIM,ctx,f"{work}/s{k+2}_{i}.png")
        scenes.append((f"s{k+2}", dur, True))
    # fixed final scene: the finished dish on a serving plate
    final_items = seen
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
