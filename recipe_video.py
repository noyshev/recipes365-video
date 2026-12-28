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
def pose_for(title):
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
    ("ביצ","egg",(250,250,245)), ("חלב קוקוס","cream",(245,240,225)), ("עגבני","sauce",(205,60,40)), ("רוטב","sauce",(205,60,40)),
    ("שמן","oil",(240,200,70)), ("מלח","powder",(255,255,255)), ("פפריקה","powder",(205,90,40)), ("כמון","powder",(160,110,60)),
    ("תבלין","powder",(200,150,60)), ("קארי","powder",(230,170,40)), ("בזיליקום","leaf",(80,160,70)), ("פטרוזיליה","leaf",(80,160,70)),
    ("עירית","leaf",(80,160,70)), ("פסטה","pasta",(235,205,120)), ("ספגטי","pasta",(235,205,120)), ("פנה","pasta",(235,205,120)),
    ("אטריות","pasta",(235,205,120)), ("שוקי","chicken",(190,110,55)), ("חזה עוף","chicken",(190,110,55)), ("עוף","chicken",(190,110,55)),
    ("תפוחי אדמה","potato",(214,170,100)), ("בצל","pieces",(245,225,170)), ("שום","pieces",(255,245,210)), ("פלפל","pieces",(215,60,50)),
    ("גזר","pieces",(240,140,40)), ("קישוא","pieces",(150,190,90)), ("לימון","pieces",(250,225,80)), ("אורז","pieces",(250,250,240)),
    ("טופו","pieces",(245,235,200)),
    ("חמאה","oil",(250,215,100)), ("סוכר","powder",(255,255,255)), ("בננ","pieces",(250,230,130)), ("שוקולד","pieces",(95,58,42)),
    ("גלידה","scoop",(255,232,190)), ("תות","pieces",(215,50,60)),
]
LIQUID = ("sauce","cream","oil")
def parse_ings(text):
    out = []
    if not text or "אין" in str(text): return out
    for part in str(text).split(","):
        for key, kind, col in KINDS:
            if key in part:
                if (kind,col) not in out: out.append((kind,col))
                break
        else:
            if part.strip() and ("pieces",(225,205,170)) not in out: out.append(("pieces",(225,205,170)))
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
COUNT = dict(pieces=16, powder=18, leaf=7, pasta=9, egg=3, potato=5, chicken=4, scoop=1)
def draw_solid(d, kind, col, x, y):
    if kind=="pieces": rr(d,(x-8,y-6,x+8,y+6),3,col)
    elif kind=="powder": ell(d,(x-3,y-3,x+3,y+3),col)
    elif kind=="leaf": ell(d,(x-13,y-6,x+13,y+6),col)
    elif kind=="pasta": line(d,[(x-24,y),(x-11,y-7),(x+1,y+5),(x+13,y-5),(x+25,y)],col,7)
    elif kind=="egg": ell(d,(x-28,y-14,x+28,y+14),col); ell(d,(x-9,y-9,x+9,y+9),(250,190,40))
    elif kind=="potato": ell(d,(x-17,y-11,x+17,y+11),col)
    elif kind=="chicken": ell(d,(x-18,y-9,x+14,y+11),col); ell(d,(x+10,y-5,x+28,y+9),(250,245,235))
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
            ell(d,(x0+14,968,x0+406,992),lerp((160,170,180),col,0.35*fr)); continue
        n=COUNT.get(kind,10); pts=spots(zlib.crc32(f"{kind}{col}".encode()),n,(x0+14,946,x0+406,994))
        for (x,y) in pts[:int(round(n*fr))]: draw_solid(d,kind,col,x,y)

def windows(new, lo=0.08, hi=0.72):
    m=len(new); w=(hi-lo)/max(1,m)
    return [(lo+i*w, lo+(i+1)*w) for i in range(m)]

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
        ell(d,(360,930,720,1020),WHITE); ell(d,(400,935,680,1000),(238,238,238))
        draw_contents(d,(400,935,680,1000),items,(238,238,238),shallow=True,plate=True)
        E=(400,935,680,1000); ty=965; hx=560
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
    left_hand = (860,top+35) if vessel in("pan","pot") else (400,975)
    hs, as_ = ((640,770),(440,770)) if vessel in("pan","pot") else ((440,770),(640,770))   # holding arm / working arm: never crossed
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
    elif vessel in ("pan","pot") and prog>0.72 and not ctx.get("lid"):
        hxx,hyy=560+22*c,855+10*s
        arm(d,hs,left_hand); arm(d,as_,(hxx,hyy)); line(d,[(hxx,hyy),(hxx-40,hyy+70)],(180,130,80),12)
    elif pose=="serve":
        arm(d,(440,770),(400,960)); arm(d,(640,770),(680,960))
    else:
        arm(d,hs,left_hand if vessel!="tray" else (390,960)); arm(d,as_,(520,900) if vessel in("pan","pot") else (700,940))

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
        rtext(d,(285,1584),f"{timer:g} דקות",f(40),WHITE)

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
    y = 560
    for name,amt,unit in items[:9]:
        ell(d,(930,y+18,962,y+50),ORANGE)
        rtext(d,(900,y),(f"{name}  ·  {amt:g} {unit}" if isinstance(amt,(int,float)) else f"{name}  ·  {amt}"),f(52),TEAL,anchor="ra"); y += 100
    dots(d,0); done(img,path)

def f_step(title, n, caption, timer, pose, prog, cyc, ctx, path):
    img,d = new(); top_card(d,title); anim_scene2(d,pose,prog,cyc,ctx); bottom_card(d,n,caption,timer); dots(d,n); done(img,path)


def anim_final(d, items, prog, cyc):
    a=2*math.pi*cyc
    d.rectangle([0,420*S,1080*S,1000*S], fill=WALL)
    for x in range(0,1080,120): d.line([(x*S,420*S),(x*S,1000*S)], fill=(250,220,180), width=2*S)
    for y in range(420,1000,120): d.line([(0,y*S),(1080*S,y*S)], fill=(250,220,180), width=2*S)
    character(d,"x"); counter(d)
    P=Shift(d,0,165,1.7,540,975)                       # big serving plate on the counter in front of her
    ell(P,(350,925,730,1030),(214,190,150))                                            # shadow
    ell(P,(358,928,722,1022),(190,190,200)); ell(P,(362,931,718,1018),WHITE)           # plate with rim
    ell(P,(395,938,685,1004),(240,240,244))
    draw_contents(P,(400,940,680,1002),[(k,col,1.0) for k,col in items],(240,240,244),shallow=True,plate=True)
    arm(d,(440,770),(330,985)); arm(d,(640,770),(750,985))
    for i,(sx,sy) in enumerate([(300,720),(790,690),(230,860),(860,860)]):   # sparkles
        r = 16+10*math.sin(a+i*1.6)
        poly(d,[(sx,sy-r*1.6),(sx+r*0.45,sy-r*0.45),(sx+r*1.6,sy),(sx+r*0.45,sy+r*0.45),(sx,sy+r*1.6),(sx-r*0.45,sy+r*0.45),(sx-r*1.6,sy),(sx-r*0.45,sy-r*0.45)],(255,205,70))

def f_final(title, items, prog, cyc, path):
    img,d = new(); top_card(d,title); anim_final(d,items,prog,cyc)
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
    state = {"pan":[], "pot":[], "tray":[]}; pending = []; prev_vessel = None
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
            vessel = {"oven":"tray","tray":"tray","pot":"pot","season":(prev_vessel or "pan"),"serve":"plate"}.get(pose,"pan")
            if "מערבבים" in step_title: vessel = "pan"
            allk = dedupe(state["pan"]+state["pot"]+state["tray"])
            src = []
            if vessel == "plate":
                prev = allk; new = [x for x in dedupe(pending+ings) if x not in prev]
            elif "מערבבים" in step_title:      # things from other vessels are tipped in and merge
                prev = list(state["pan"]); src = [x for x in allk if x not in prev]
                new = dedupe(src + [x for x in dedupe(pending+ings) if x not in allk])
                state["pan"] = dedupe(prev+new)
            else:
                prev = list(state[vessel])
                new = [x for x in dedupe(pending+ings) if x not in prev]
                state[vessel] = dedupe(prev+new)
            pending = []
            ctx = dict(vessel=vessel, prev=prev, new=new, src=src, lid=("מכסים" in step_title))
            if vessel != "plate": prev_vessel = vessel
        nfr = max(2, int(round(dur*FPS_ANIM))+1)
        for i in range(nfr): f_step(title,k,caption,timer,pose,i/(nfr-1),(i%FPS_ANIM)/FPS_ANIM,ctx,f"{work}/s{k+2}_{i}.png")
        scenes.append((f"s{k+2}", dur, True))
    # fixed final scene: the finished dish on a serving plate
    final_items = dedupe(state["pan"]+state["pot"]+state["tray"]+pending)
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
