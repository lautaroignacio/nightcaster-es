# Repinta el texto en español sobre los PNG extraidos de DATA.PAK (versiones de las texturas con texto en ingles).
# Requiere: edit_lib.py (misma carpeta), carpeta fonts\ con Almendra-Regular.ttf y Metamorphous-Regular.ttf,
#           pip install pillow numpy opencv-python-headless
#
# Uso:  python repintar.py "<carpeta con los PNG originales>" "<carpeta de salida>"
# Procesa solo los PNG cuyo numero (NNNN al principio del nombre) este en JOBS. Los demas se ignoran.
# Para agregar texturas nuevas: abrir el PNG, medir las cajas (ver traspaso, seccion 6) y sumar una entrada a JOBS.
import sys, os, glob
from edit_lib import *

# Paletas de las etiquetas grandes (arriba->abajo en la imagen almacenada; segunda = primera letra, mas oscura)
PAL = {"LUZ":      (((255,250,205),(222,205,135)), ((235,225,170),(190,170,105))),
       "AGUA":     (((75,155,225),(40,100,180)),   ((40,95,170),(25,65,130))),
       "FUEGO":    (((255,180,45),(240,125,15)),   ((245,130,20),(215,90,5))),
       "OSCURIDAD":(((75,18,100),(150,28,100)),  ((60,20,125),(100,20,135))),
       "OPCIONES": (((228,228,228),(140,140,140)), ((125,125,125),(70,70,70))),
       "INVENTARIO":(((75,215,35),(25,150,10)),   ((45,175,22),(15,115,5))),
       "INVENTARIO_OSC":(((52,112,38),(28,72,24)), ((34,86,28),(18,54,16))),     # 4627: el verde del original es oscuro
       "OPCIONES_OSC":  (((112,96,82),(80,66,55)), ((95,80,68),(60,50,42)))}     # 4628: gris pardo oscuro
OL_VERDE = (8,44,2)   # contorno del rotulo verde de INVENTARIO


# --- hojas de sprites de menu (4719/4634: escuelas y opciones; 4807/4310: Cargando / Pulsa START / Guardar / Cargar) ---
# item = (caja, texto, ancho_max, cap_grande_inicial, cap_chica). Los textos "START" se dibujan todo en grande.
MENU_OPC = [
  ((1,1,41,14),    "FUEGO",      38, 11, 8),
  ((42,1,125,16),  "OPCIONES",   82, 12, 9),
  ((0,16,70,31),   "AGUA",       66, 12, 9),
  ((71,16,121,32), "LUZ",        46, 12, 9),
  ((0,32,91,48),   "HECHICERÍA", 88, 12, 9),
  ((0,48,53,63),   "OSCURIDAD",  62, 11, 8),
  ((66,48,118,63), "RUNAS",      50, 12, 9),
]
MENU_CARGA = [
  ((3,0,66,19),    "Cargando",         60, 13, 9),
  ((3,20,99,36),   "Pulsa START",      92, 13, 10),
  ((2,40,96,53),   "Guardar partida", 90, 10, 7),
  ((2,54,97,69),   "Cargar partida",   90, 10, 7),
]

# kind="doble": pagina doble 512x512 con etiqueta a la izquierda y descripcion a la derecha (mismas coordenadas en todas)
# kind="caja":  una sola caja de texto (se da el rectangulo del hueco entre las esquinas del marco)
JOBS = {
  4590: dict(kind="doble", label="LUZ",      text="Descripción del hechizo"),
  4591: dict(kind="doble", label="AGUA",     cx=127, text="Descripción del hechizo"),   # cx fijo: el centro detectado salia en 118
  4585: dict(kind="doble", label="FUEGO",    text="Descripción del hechizo"),
  4589: dict(kind="doble", label="OPCIONES", text="Descripción del objeto"),   # la pagina derecha de 4589 dice "Item Description"
  4155: dict(kind="caja", box=(78,411,183,435), text="Descripción del hechizo"),
  1063: dict(kind="caja", box=(39,203,91,221),  text="Descripción"),           # hueco de solo 54 px
  4597: dict(kind="doble", label="OSCURIDAD", cx=127, max_w=106, big_cap=19, small_cap=13, text="Descripción del hechizo"),   # antes max_w=140 y centro 111: se pasaba del hueco
  4620: dict(kind="caja", box=(78,411,183,435), erase_box=(78,403,183,435), text="Descripción del hechizo"),
  4622: dict(kind="caja", box=(78,411,183,435), erase_box=(78,403,183,435), text="Descripción del hechizo"),
  4625: dict(kind="caja", box=(39,203,91,221),  text="Descripción"),
  4626: dict(kind="caja", box=(39,203,91,221),  text="Descripción"),
  4629: dict(kind="caja", box=(39,203,91,221),  text="Descripción"),
  # tanda 3: solo etiqueta (sin texto de descripcion)
  4158: dict(kind="etiq", label="FUEGO",    region=(86,405,162,440), max_w=76, big_cap=19, small_cap=13),
  4615: dict(kind="etiq", label="FUEGO",    region=(86,405,162,440), max_w=76, big_cap=19, small_cap=13),
  4621: dict(kind="etiq", label="FUEGO",    region=(86,405,162,440), max_w=76, big_cap=19, small_cap=13),
  4619: dict(kind="etiq", label="OSCURIDAD",region=(30,200,98,221), max_w=70, big_cap=11, small_cap=8, squeeze=True),
  1064: dict(kind="etiq", label="AGUA",     region=(30,200,100,225), max_w=50, big_cap=11, small_cap=8),
  # tanda 5: pantallas completas (512x512 y 256x256). Cajas en coordenadas de la imagen VOLTEADA (derecha); se voltea de vuelta al guardar
  4282: dict(kind="escena", box=(203,455,317,472), pad=8, style="naranja", font="ITA", parts=[("Pulsa cualquier botón para empezar",1.0)], max_w=165, max_h=22),
  4283: dict(kind="escena", box=(175,452,338,473), pad=8, style="azul",    font="META", parts=[("Pulsa ",1.0),("START",1.45),(" para empezar",1.0)], max_w=190, max_h=26),
  4285: dict(kind="escena", box=(210,446,306,477), pad=8, style="azul",    font="META", parts=[("Cargando",1.0)], max_w=100, max_h=34),
  4289: dict(kind="escena", box=(214,438,301,481), pad=8, style="naranja", font="ITA", parts=[("Cargando",1.0)], max_w=92, max_h=44),
  4779: dict(kind="escena", box=(106,222,153,237), pad=5, style="azul",    font="META", parts=[("Cargando",1.0)], max_w=50, max_h=17, sc=0.5),
  4782: dict(kind="escena", box=(88,227,170,237),  pad=5, style="azul",    font="META", parts=[("Pulsa ",1.0),("START",1.45),(" para empezar",1.0)], max_w=95, max_h=13, sc=0.5),
  # etiquetas de paginas de 128x256 (tanda 4)
  4623: dict(kind="etiq", label="AGUA",     region=(30,200,98,219),  max_w=50, big_cap=11, small_cap=8),
  4624: dict(kind="etiq", label="LUZ",      region=(36,201,92,217),  max_w=40, big_cap=10, small_cap=7),
  # hojas de sprites de menu: cajas (x0,y0,x1,y1) en la imagen DERECHA (sin voltear); flip/scale ajustan a cada textura
  4719: dict(kind="menu", flip=False, scale=1, items=MENU_OPC, clear=(0,0,128,64)),
  4634: dict(kind="menu", flip=True,  scale=1, items=MENU_OPC, clear=(0,0,128,64)),
  4807: dict(kind="menu", flip=False, scale=1, items=MENU_CARGA, clear=(0,0,128,72)),
  4310: dict(kind="menu", flip=True,  scale=2, items=MENU_CARGA, clear=(0,0,128,72)),
  # sprite de nombre de objeto: fondo transparente, texto blanco con contorno negro, comprimido en horizontal
  4593: dict(kind="sprite", text="Piedra de Llama Mayor", band=(43,88), xs=(18,109)),
  # tanda 2
  4630: dict(kind="caja", box=(39,203,91,221), text="Descripción"),           # Item Description (hueco angosto, ~54 px)
  4632: dict(kind="caja", box=(39,203,91,221), text="Descripción"),
  4627: dict(kind="etiq", label="INVENTARIO", pal="INVENTARIO_OSC", region=(22,199,98,221), max_w=72, big_cap=14, small_cap=10, squeeze=True, ol=(6,22,5), limpiar=[(97,200,108,218)]),
  4628: dict(kind="etiq", label="OPCIONES",   pal="OPCIONES_OSC",   region=(26,200,100,221), max_w=62, big_cap=11, small_cap=8,  squeeze=True, ol=(22,20,20)),
  4554: dict(kind="inventario"),
  4588: dict(kind="sprite", text="Piedra de Llama Mayor", band=(46,86), xs=(19,108), color=(0,0,0), outline=0),   # version oscura (texto negro)
}
LABEL_REGION = (56,403,191,437)   # zona de la etiqueta izquierda en las paginas dobles 512x512
RIGHT_BOX    = (330,407,441,434)  # zona del texto de la derecha en las paginas dobles
INK = (18,9,5)


def _sample_colors(arr, box):
    """colores del rotulo original: relleno arriba, relleno abajo y contorno (RGB), a partir de los pixeles opacos de la caja"""
    x0,y0,x1,y1 = box
    reg = arr[y0:y1, x0:x1]; op = reg[...,3] > 200
    rgb = reg[...,:3].astype(float); lum = rgb.mean(2)
    if op.sum() < 10: return (230,230,230),(170,170,170),(25,15,10)
    lo, hi = np.percentile(lum[op], 20), np.percentile(lum[op], 50)
    dark = op & (lum <= lo); fill = op & (lum >= hi)
    ys = np.where(fill.any(1))[0]; mid = (ys.min()+ys.max())//2 if len(ys) else (y1-y0)//2
    def med(m): return tuple(int(v) for v in np.median(rgb[m], axis=0)) if m.sum() > 3 else (200,200,200)
    top = fill.copy(); top[mid:,:] = False; bot = fill.copy(); bot[:mid,:] = False
    return med(top), med(bot), med(dark)

def _word(w, big, small, grad, ol, caps):
    return label_small_caps(w, big, big if caps else small, grad, ol, first_up=None)

def _linea_base(layer):
    m = (np.array(layer.getchannel("A")) > 128).astype(np.uint8)
    n, _, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    bajos = [st[i, cv2.CC_STAT_TOP] + st[i, cv2.CC_STAT_HEIGHT] for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 6]
    return int(round(float(np.median(bajos))))

def _line(text, big, small, grad, ol):
    parts = []
    for i, w in enumerate(text.split(" ")):
        caps = w.isupper() and len(w) > 1 and i > 0     # "START": todo en capitales grandes
        sm = small if (i == 0 or caps is False) else small
        parts.append(_word(w, big, small, grad, ol, caps))
    gap = max(3, int(big*0.35))
    bots = [_linea_base(p) for p in parts]   # mediana de las letras: la pata de la R cuelga y no cuenta
    base = max(bots)
    W = sum(p.width for p in parts) + gap*(len(parts)-1); H = max(base-b+p.height for p, b in zip(parts, bots))
    out = Image.new("RGBA", (W, H), (0,0,0,0)); x = 0
    for p, b in zip(parts, bots):
        out.alpha_composite(p, (x, base-b)); x += p.width + gap
    return out

def proceso_menu(im, job):
    sc = job["scale"]
    im = im.convert("RGBA")
    if job["flip"]: im = ImageOps.flip(im)
    arr = np.array(im)
    tr = arr[arr[...,3] == 0][:, :3]
    clear = tuple(int(v) for v in np.median(tr, axis=0)) if len(tr) else (255,255,255)
    out = im.copy()
    cz = job["clear"]; cz = tuple(v*sc for v in cz)       # franja completa de rotulos: borra tambien restos sueltos
    a2 = np.array(out); a2[cz[1]:cz[3], cz[0]:cz[2]] = clear + (0,); out = Image.fromarray(a2, "RGBA")
    for (box, text, mw, big, small) in job["items"]:
        b = tuple(v*sc for v in box)
        b = (max(0,b[0]), max(0,b[1]), min(im.width,b[2]), min(im.height,b[3]))
        top, bot, ol = _sample_colors(arr, b)
        bg, sm = big*sc, small*sc
        boxw = b[2]-b[0]
        maxw, maxh = min(mw*sc, boxw-1), (b[3]-b[1])      # nunca mas ancho que la caja original: el juego recorta lo que se pasa
        while True:
            L = _line(text, bg, sm, (top, bot), tuple(int(c*0.6) for c in ol) if sum(ol) > 300 else ol)
            if (L.width <= maxw*1.25 and L.height <= maxh) or bg <= 6*sc: break   # se permite apretar hasta 25% en horizontal antes de achicar la letra
            bg -= 1; sm = max(5*sc, int(sm*bg/(bg+1)))
        if L.width > maxw: L = L.resize((maxw, L.height), Image.LANCZOS)
        out.alpha_composite(L, (b[0]+(boxw-L.width)//2, b[1]+(maxh-L.height)//2))   # centrado en la caja (antes: pegado a la izquierda)
    if job["flip"]: out = ImageOps.flip(out)
    return out, 0

# --- tanda 5: texto con contorno y brillo sobre escenas completas ---
ITA = FD + "Almendra-Italic.ttf"
ESTILOS = {   # relleno arriba/abajo, contorno, brillo, alfa del brillo
  "azul":    dict(top=(255,255,255), bot=(170,212,245), ol=(28,92,168),  glow=(40,130,225), ga=0.75),
  "blanco":  dict(top=(255,253,248), bot=(222,222,232), ol=(28,28,44),   glow=(6,6,22),    ga=0.65),
  "naranja": dict(top=(255,252,244), bot=(255,214,184), ol=(190,62,16),  glow=(225,85,20),  ga=0.55),
}
CIN = FD + "Cinzel.ttf"
def _fnt(k): return {"META": META, "ITA": ITA, "ALM": ALM, "CIN": CIN}[k]

def render_glow_text(parts, font_key, st, max_w, max_h, sc=1.0, ss=4):
    from PIL import ImageFilter
    fp = _fnt(font_key); olw = max(1, round(1.5*sc*2)/2) if sc < 1 else 1.5
    for size in range(60, 5, -1):
        fs = [ImageFont.truetype(fp, int(size*m*ss)) for _, m in parts]
        w = sum(f.getlength(t) for (t, _), f in zip(parts, fs)) / ss
        asc = max(f.getmetrics()[0] for f in fs)/ss; dsc = max(f.getmetrics()[1] for f in fs)/ss
        if w <= max_w and asc+dsc <= max_h: break
    pad = int(6*ss + olw*ss*2)
    W, H = int(w*ss)+2*pad, int((asc+dsc)*ss)+2*pad
    mask = Image.new("L", (W, H), 0); d = ImageDraw.Draw(mask); x = pad; base = pad + int(asc*ss)
    for (t, _), f in zip(parts, fs):
        d.text((x, base), t, font=f, fill=255, anchor="ls", stroke_width=int(0.4*ss*sc+0.5), stroke_fill=255); x += f.getlength(t)
    k = int(olw*ss)*2+1
    olm = mask.filter(ImageFilter.MaxFilter(k))
    gl = olm.filter(ImageFilter.GaussianBlur(2.2*ss*sc)).point(lambda v: int(v*1.6) if v*1.6 < 255 else 255)
    # relleno degradado vertical
    grad = Image.new("RGBA", (W, H)); gp = grad.load(); y0, y1 = base - size*ss*0.75, base
    for yy in range(H):
        t = min(1, max(0, (yy-y0)/max(1, y1-y0)))
        c = tuple(int(st["top"][i]+(st["bot"][i]-st["top"][i])*t) for i in range(3)) + (255,)
        for xx in range(W): gp[xx, yy] = c
    out = Image.new("RGBA", (W, H), (0,0,0,0))
    out.paste(Image.new("RGBA", (W,H), st["glow"]+(255,)), (0,0), gl.point(lambda v: int(v*st["ga"])))
    out.paste(Image.new("RGBA", (W,H), st["ol"]+(255,)), (0,0), olm)
    out.paste(grad, (0,0), mask)
    return out.resize((W//ss, H//ss), Image.LANCZOS)

def borrar_cerca_del_relleno(im, reg, sc):
    """borra solo lo que rodea al relleno claro de las letras (contorno + brillo) y lo rellena por inpainting.
    Evita los parches cuadrados de erase() sobre fondos con mucha textura."""
    arr = np.array(im.convert("RGB")); x0,y0,x1,y1 = reg
    r = arr[y0:y1, x0:x1].copy(); lum = r.astype(int).sum(2)/3
    core = (lum > 185).astype(np.uint8)
    k = int(round(4*sc))*2+1 if sc >= 1 else 9
    mask = cv2.dilate(core, np.ones((k,k), np.uint8)) * 255
    # los pixeles de brillo/contorno (azulados o rojizos, mas claros que el fondo) tambien: se suman si estan pegados al relleno
    out = cv2.inpaint(r, mask, 5, cv2.INPAINT_TELEA)
    # grano del mismo nivel que el fondo vecino
    res = r.astype(float) - cv2.GaussianBlur(r, (0,0), 1.5).astype(float); keep = mask == 0
    sd = res[keep].std(axis=0) if keep.sum() > 20 else np.array([2.0,2.0,2.0])
    nz = np.random.default_rng(7).normal(0,1,out.shape[:2])[...,None]*sd[None,None,:]
    m3 = (cv2.dilate(mask, np.ones((3,3), np.uint8)) > 0)[...,None]
    out = np.clip(np.where(m3, out.astype(float)+nz, out.astype(float)), 0, 255).astype(np.uint8)
    arr[y0:y1, x0:x1] = out
    res_im = Image.fromarray(arr).convert("RGBA"); res_im.putalpha(im.convert("RGBA").getchannel("A"))
    return res_im

def proceso_escena(im, job):
    sc = job.get("sc", 1.0)
    im = ImageOps.flip(im.convert("RGBA"))                    # a orientacion derecha
    x0, y0, x1, y1 = job["box"]; p = job["pad"]
    reg = (max(0,x0-p), max(0,y0-p), min(im.width,x1+p), min(im.height,y1+p))
    out = borrar_cerca_del_relleno(im, reg, sc)
    L = render_glow_text(job["parts"], job["font"], ESTILOS[job["style"]], job["max_w"], job["max_h"], sc)
    cx, cy = (x0+x1)//2, (y0+y1)//2
    out = out.convert("RGBA"); out.alpha_composite(L, (cx-L.width//2, cy-L.height//2))
    return ImageOps.flip(out), 0

# --- titulo partido: "Defeat the Darkness" cruza la unión entre 4249 (izquierda, 512 px) y 4244 (derecha, 128 px) ---
TITULO = dict(box=(310,121,570,140), pad=8,
              parts=[("D",1.28),("ERROTA ",1.0),("A ",1.28),("L",1.28),("A ",1.0),("O",1.28),("SCURIDAD",1.0)],
              max_w=268, max_h=24, thr=38)
def borrar_titulo(full):
    """mascara del texto original: casi blanco, mas claro que su entorno, solo en las filas del subtitulo y sin el adorno dorado
    que queda entre DEFEAT y THE (es parte del logo). Se inpinta con Telea y se agrega grano."""
    arr = np.array(full.convert("RGB")); X0,Y0,X1,Y1 = 302,113,578,148
    r = arr[Y0:Y1, X0:X1].copy(); ri = r.astype(int); lum = ri.sum(2)/3; sat = ri.max(2)-ri.min(2)
    bl = cv2.GaussianBlur(lum.astype(np.float32), (0,0), 4)
    core = ((lum > 190) & (sat < 45) & (lum-bl > 18)).astype(np.uint8)
    core[:6,:] = 0; core[27:,:] = 0                    # solo las filas del subtitulo (y 119..139)
    core[:, 386-X0:405-X0] = 0                         # adorno dorado del logo
    mask = cv2.dilate(core, np.ones((9,7), np.uint8))*255
    out = cv2.inpaint(r, mask, 6, cv2.INPAINT_TELEA)
    res = r.astype(float)-cv2.GaussianBlur(r,(0,0),1.5).astype(float); keep = mask == 0
    sd = res[keep].std(axis=0)*0.35                    # el fondo es suave: grano leve para no dejar banda punteada
    nz = np.random.default_rng(7).normal(0,1,out.shape[:2])[...,None]*sd[None,None,:]
    m3 = (cv2.dilate(mask, np.ones((3,3),np.uint8)) > 0)[...,None]
    arr[Y0:Y1, X0:X1] = np.clip(np.where(m3, out.astype(float)+nz, out.astype(float)),0,255).astype(np.uint8)
    return Image.fromarray(arr).convert("RGBA")

def proceso_titulo(src, dst):
    pL = [p for p in glob.glob(os.path.join(src, "4249_*.png"))]; pR = [p for p in glob.glob(os.path.join(src, "4244_*.png"))]
    if not pL or not pR: return
    L = Image.open(pL[0]).convert("RGBA"); R = Image.open(pR[0]).convert("RGBA")
    full = Image.new("RGBA", (L.width+R.width, L.height)); full.paste(L, (0,0)); full.paste(R, (L.width,0))
    full = ImageOps.flip(full)
    x0,y0,x1,y1 = TITULO["box"]; p = TITULO["pad"]
    out = borrar_titulo(full)
    T = render_glow_text(TITULO["parts"], "CIN", ESTILOS["blanco"], TITULO["max_w"], TITULO["max_h"], 1.0)
    cx, cy = (x0+x1)//2, (y0+y1)//2
    out.alpha_composite(T, (cx-T.width//2, cy-T.height//2))
    out = ImageOps.flip(out)
    for path, box in ((pL[0], (0,0,L.width,L.height)), (pR[0], (L.width,0,L.width+R.width,L.height))):
        out.crop(box).save(os.path.join(dst, os.path.basename(path))); print("OK", os.path.basename(path), "(titulo partido)")

def proceso_sprite(im, job):
    import numpy as np
    a = np.array(im.convert("RGBA")); a[...,:]=(255,255,255,0)
    out = Image.fromarray(a, "RGBA")
    x0,x1 = job["xs"]; y0,y1 = job["band"]
    W,H = x1-x0+1, y1-y0+1
    L = render_text(job["text"], META, 40, job.get("color",(255,255,255)), outline=job.get("outline",1), outline_color=(0,0,0), stroke=0.5)
    L = L.resize((W,H), Image.LANCZOS)
    out.alpha_composite(ImageOps.flip(L), (x0,y0))
    return out, 0

def do_label_sq(im, job):
    """etiqueta en versalitas comprimida en horizontal hasta max_w (para huecos muy angostos, p. ej. OSCURIDAD en 128 px)"""
    pal, first = PAL[job.get("pal", job["label"])]
    region = job["region"]
    _, mask = erase(im, region, thr=70, dil=1, med=21)
    im2, _ = erase(im, region, thr=28, dil=2, med=21)
    n, lab, st, _ = cv2.connectedComponentsWithStats((mask>0).astype(np.uint8), connectivity=8)
    keep = [i for i in range(1,n) if st[i,cv2.CC_STAT_AREA] >= 12]
    ys, xs = np.where(np.isin(lab, keep))
    x0,x1 = xs.min()+region[0], xs.max()+region[0]; y0,y1 = ys.min()+region[1], ys.max()+region[1]
    top, bot = pal
    L = label_small_caps(job["label"], job["big_cap"], job["small_cap"], (bot,top), job.get("ol",(22,12,8)), first_up=(first[1],first[0]))
    L = L.resize((job["max_w"], L.height), Image.LANCZOS)
    cx, cy = (x0+x1)//2, (y0+y1)//2
    box = (cx-job["max_w"]//2, cy-L.height//2-1, cx+job["max_w"]//2, cy+L.height//2+2)
    return paste_flipped(im2, L, box, align="center")


# --- 4554: pagina doble de inventario (512x512). Varios rotulos chicos sobre pergamino + rotulo verde INVENTARIO ---
def _media_pergamino(arr, box, m=3):
    """color medio del pergamino en un anillo de m px alrededor de box (solo pixeles tipo pergamino: claros y rojizos)"""
    x0,y0,x1,y1 = box; H,W = arr.shape[:2]
    X0,Y0,X1,Y1 = max(0,x0-m),max(0,y0-m),min(W-1,x1+m),min(H-1,y1+m)
    reg = arr[Y0:Y1+1, X0:X1+1, :3].astype(float)
    ring = np.ones(reg.shape[:2], bool); ring[y0-Y0:y1-Y0+1, x0-X0:x1-X0+1] = False
    ok = ring & (reg[...,0] > 150) & (reg[...,0] > reg[...,1]+10) & (reg[...,1] > reg[...,2])
    return reg[ok].mean(0) if ok.sum() > 8 else reg[ring].mean(0)

def limpiar_parche(arr, box, src_xy, feather=2):
    """borra el rectangulo box (x0,y0,x1,y1 inclusive) pegando pergamino limpio tomado de src_xy (esquina sup. izq.), con el tono
    corregido para igualar el del entorno y los bordes difuminados. Saca tambien el recuadro mas claro que rodea al texto original."""
    x0,y0,x1,y1 = box; w,h = x1-x0+1, y1-y0+1; sx,sy = src_xy
    src = arr[sy:sy+h, sx:sx+w, :3].astype(float)
    adj = src + (_media_pergamino(arr, box) - _media_pergamino(arr, (sx,sy,sx+w-1,sy+h-1)))
    a = np.ones((h,w))
    for k in range(feather):
        v = (k+1)/(feather+1)
        a[k,:] = np.minimum(a[k,:], v); a[h-1-k,:] = np.minimum(a[h-1-k,:], v)
        a[:,k] = np.minimum(a[:,k], v); a[:,w-1-k] = np.minimum(a[:,w-1-k], v)
    dst = arr[y0:y1+1, x0:x1+1, :3].astype(float)
    arr[y0:y1+1, x0:x1+1, :3] = np.clip(dst*(1-a[...,None]) + adj*a[...,None], 0, 255).astype(np.uint8)
    return arr

def proceso_inventario(im, job):
    im = im.convert("RGBA"); arr = np.array(im)
    # rotulo verde INVENTARIO (la "Y" original termina en x=183: ahi empieza el adorno, no se toca)
    pal, first = PAL["INVENTARIO"]
    out, _bb, _ = do_label(im, "INVENTARIO", (40,416,184,447), thr=70, pal=pal, first_pal=first, max_w=136, big_cap=23, small_cap=16, outline_col=OL_VERDE)
    arr = np.array(out.convert("RGBA"))
    # (caja del parche, texto, ancho_max, alineacion, esquina del pergamino limpio a clonar)
    items = [
      ((34,209,108,239),  "Hechizos del Verde", 74, "center", (100,305)),
      ((113,209,148,239), "Sombreros",           40, "center", (100,305)),
      ((170,209,210,239), "Capas",               36, "center", (100,305)),
      ((106,270,200,303), "pociones de maná",    96, "left",   (100,305)),
      ((106,357,200,396), "pociones de salud",   96, "left",   (100,305)),
      ((333,404,440,431), "Descripción del objeto", 106, "center", (340,300)),
    ]
    arr = limpiar_parche(arr, (182,416,201,435), (182,392))      # resto de la "Y" original que quedaba pegado al adorno
    linea = arr[209, 69, :3].copy()                   # linea fina vertical que cruza el rotulo de "Hechizos del Verde"
    for box, text, mw, al, src in items:
        arr = limpiar_parche(arr, box, src)
    arr[210:240, 69, :3] = linea
    out = Image.fromarray(arr, "RGBA")
    comun = min(fit_size(t, ALM, mw, 14) for _b, t, mw, _a, _s in items[:3])   # las 3 etiquetas de las columnas llevan la misma letra
    for n, (box, text, mw, al, src) in enumerate(items):
        x0,y0,x1,y1 = box
        s = comun if n < 3 else fit_size(text, ALM, mw, 14)
        L = render_text(text, ALM, s, INK, stroke=0.45)
        out = paste_flipped(out, L, (x0+2,y0,x1-2,y1), align=al)
    return out, 0

def do_label_cx(im, word, region, cx, max_w, big_cap, small_cap, pal, first_pal, outline_col=(22,12,8), thr=70, fp=META):
    """Igual que do_label, pero centra la etiqueta en una x fija (cx) en lugar de la del bbox detectado.
    Hace falta cuando la deteccion del texto original se estira hasta el borde de la region y corre el centro."""
    _, mask = erase(im, region, thr=thr, dil=1, med=21)
    im2, _m2 = erase(im, region, thr=28, dil=2, med=21)
    n, lab, st, _ = cv2.connectedComponentsWithStats((mask>0).astype(np.uint8), connectivity=8)
    keep = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 12]
    ys, xs = np.where(np.isin(lab, keep))
    y0, y1 = ys.min()+region[1], ys.max()+region[1]
    top, bot = pal
    grad_up = (bot, top); first_up = (first_pal[1], first_pal[0])
    bc, sc = big_cap, small_cap
    L = label_small_caps(word, bc, sc, grad_up, outline_col, fp=fp, first_up=first_up)
    while L.width > max_w and bc > 8:
        bc -= 1; sc = max(7, int(sc*bc/(bc+1)))
        L = label_small_caps(word, bc, sc, grad_up, outline_col, fp=fp, first_up=first_up)
    cy = (y0+y1)//2
    box = (cx-max_w//2, cy-L.height//2-1, cx+max_w//2, cy+L.height//2+2)
    return paste_flipped(im2, L, box, align="center")

def proceso(im, job):
    if job["kind"] == "inventario":
        return proceso_inventario(im, job)
    if job["kind"] == "escena":
        return proceso_escena(im, job)
    if job["kind"] == "menu":
        return proceso_menu(im, job)
    if job["kind"] == "sprite":
        return proceso_sprite(im, job)
    if job["kind"] == "etiq" and job.get("squeeze"):
        out = do_label_sq(im, job)
        for b in job.get("limpiar", []):          # restos de letras originales que quedan fuera de la region principal
            out, _ = erase(out, b, thr=45, dil=1, med=21)
        return out, 0
    if job["kind"] == "etiq":
        pal, first = PAL[job.get("pal", job["label"])]
        out, _bb, _ = do_label(im, job["label"], job["region"], thr=70, pal=pal, first_pal=first, max_w=job["max_w"], big_cap=job["big_cap"], small_cap=job["small_cap"], outline_col=job.get("ol",(22,12,8)))
        return out, 0
    if job["kind"] == "doble" and "cx" in job:
        pal, first = PAL[job["label"]]
        out = do_label_cx(im, job["label"], LABEL_REGION, job["cx"], job.get("max_w",118), job.get("big_cap",21), job.get("small_cap",14), pal, first)
        box = RIGHT_BOX
    elif job["kind"] == "doble":
        pal, first = PAL[job["label"]]
        out, _bb, _ = do_label(im, job["label"], LABEL_REGION, thr=70, pal=pal, first_pal=first, max_w=job.get("max_w",118), big_cap=job.get("big_cap",21), small_cap=job.get("small_cap",14))
        box = RIGHT_BOX
    else:
        out, box = im, job["box"]
    out, _ = erase(out, job.get("erase_box", box), thr=45, dil=1, med=21)
    s = fit_size(job["text"], ALM, box[2]-box[0]-1 if job["kind"]=="caja" else 108, box[3]-box[1]-1 if job["kind"]=="caja" else 20)
    return paste_flipped(out, render_text(job["text"], ALM, s, INK, stroke=0.45), box), s

def main(src, dst):
    os.makedirs(dst, exist_ok=True)
    for p in sorted(glob.glob(os.path.join(src, "*.png"))):
        n = os.path.basename(p)
        try: num = int(n[:4])
        except ValueError: continue
        if num not in JOBS: continue
        im = Image.open(p).convert("RGBA")
        out, s = proceso(im, JOBS[num])
        out.save(os.path.join(dst, n))
        print(f"OK {n} (letra {s} px)")
    proceso_titulo(src, dst)      # 4244 + 4249 (opcional; solo si estan las dos en la carpeta)

if __name__ == "__main__":
    if len(sys.argv) < 3: print(open(__file__, encoding="utf-8").read().split("import sys")[0])
    else: main(sys.argv[1], sys.argv[2])
