# Arma hojas de contacto (48 miniaturas por imagen) con las texturas extraidas por pak_tool.py,
# tal como estan guardadas (algunas aparecen al reves), con el nombre de cada archivo debajo.
#
# Uso:
#   python hojas_texturas.py "D:\NC_pak\png" "D:\NC_hojas"              -> todas las texturas
#   python hojas_texturas.py "D:\NC_pak\png" "D:\NC_hojas" 68C0 58C0    -> solo hashes que empiezan asi
import sys, os
from PIL import Image, ImageDraw

src, dst = sys.argv[1], sys.argv[2]
prefijos = tuple(p.upper() for p in sys.argv[3:])
os.makedirs(dst, exist_ok=True)

files = sorted(f for f in os.listdir(src) if f.lower().endswith(".png"))
if prefijos:
    files = [f for f in files if f.split("_")[1].upper().startswith(prefijos)]

COLS, ROWS, CELDA, ALTO_TXT = 8, 6, 200, 14
POR_HOJA = COLS * ROWS
for h in range(0, len(files), POR_HOJA):
    lote = files[h:h + POR_HOJA]
    hoja = Image.new("RGB", (COLS * CELDA, ROWS * (CELDA + ALTO_TXT)), (60, 60, 60))
    d = ImageDraw.Draw(hoja)
    for i, f in enumerate(lote):
        im = Image.open(os.path.join(src, f)).convert("RGBA")
        im.thumbnail((CELDA - 4, CELDA - 4))
        fondo = Image.new("RGBA", im.size, (60, 60, 60, 255))
        fondo.alpha_composite(im)
        x, y = (i % COLS) * CELDA, (i // COLS) * (CELDA + ALTO_TXT)
        hoja.paste(fondo.convert("RGB"), (x + 2, y + 2))
        d.text((x + 2, y + CELDA), f[:4] + "_" + f.split("_")[1], fill=(255, 255, 0))
    nombre = os.path.join(dst, f"hoja_{h // POR_HOJA + 1:03d}.jpg")
    hoja.save(nombre, quality=85)
    print(nombre, f"({len(lote)} texturas)")
print(f"Total: {len(files)} texturas en {(len(files) + POR_HOJA - 1) // POR_HOJA} hojas")
