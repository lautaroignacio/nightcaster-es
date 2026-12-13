# Extractor de DATA.PAK de Nightcaster.
# DATA.IDX: registros de 20 bytes = hash, offset, tamano, puntero izq., puntero der.
# Cada entrada del PAK: [u32 tamano descomprimido] + datos zlib.
#
# Uso:
#   python pak_tool.py "D:\Games\00 Roms\Xbox\Nightcaster" "D:\NC_pak"
#
# Genera en D:\NC_pak:
#   - un archivo descomprimido por entrada: NNNN_HASH[_AnchoxAlto_FORMATO].ext
#   - carpeta png\ con vista previa de cada textura DDS (requiere: pip install pillow)
#   - resumen_pak.txt
import sys, os, struct, zlib, io
from collections import Counter

try:
    from PIL import Image
except ImportError:
    Image = None
    print("Pillow no instalado: no se generan PNG. Instalar con: pip install pillow")

game, out = sys.argv[1], sys.argv[2]
idx = open(os.path.join(game, "DATA.IDX"), "rb").read()
pak = open(os.path.join(game, "DATA.PAK"), "rb")
pngdir = os.path.join(out, "png")
os.makedirs(pngdir, exist_ok=True)

def tipo(b):
    m = b[:4]
    if m == b"DDS ":
        h, w = struct.unpack_from("<II", b, 12)
        fmt = b[84:88].decode("latin-1").strip("\x00") or f"RGB{struct.unpack_from('<I', b, 88)[0]}"
        return "dds", f"DDS {fmt}", f"_{w}x{h}_{fmt}"
    if m in (b"XPR0", b"XPR1", b"XPR2"): return "xpr", m.decode(), ""
    if m == b"RIFF": return "wav", "RIFF", ""
    if m == b"LSBL": return "str", "LSBL", ""
    if b[:64] and all(c in (9, 10, 13) or 32 <= c < 127 for c in b[:64]):
        return "txt", "ASCII texto", ""
    return "bin", "desconocido " + m.hex(" "), ""

n = len(idx) // 20
tipos, filas, fallos_png = Counter(), [], 0
for i in range(n):
    h, off, size, _, _ = struct.unpack_from("<5I", idx, 20 * i)
    pak.seek(off)
    raw = pak.read(size)
    try:
        usize, = struct.unpack_from("<I", raw)
        data = zlib.decompress(raw[4:])
        nota = "" if len(data) == usize else f" (tamano {len(data)} != cabecera {usize})"
    except Exception as ex:
        data, nota = raw, f" (NO zlib: {ex})"
    ext, desc, extra = tipo(data)
    tipos[desc] += 1
    name = f"{i:04d}_{h:08X}{extra}.{ext}"
    open(os.path.join(out, name), "wb").write(data)
    if ext == "dds" and Image:
        try:
            Image.open(io.BytesIO(data)).save(os.path.join(pngdir, name[:-4] + ".png"))
        except Exception:
            fallos_png += 1
    filas.append(f"{name}\t{len(data)}\t{desc}{nota}")
    if i % 500 == 0:
        print(f"{i}/{n}...")

with open(os.path.join(out, "resumen_pak.txt"), "w", encoding="utf-8") as f:
    f.write(f"Entradas: {n}   PNG fallidos: {fallos_png}\n\n=== Cantidad por tipo ===\n")
    for t, c in tipos.most_common():
        f.write(f"{c:5d}  {t}\n")
    f.write("\n=== Lista (archivo, bytes descomprimidos, tipo) ===\n" + "\n".join(filas) + "\n")
print(f"Listo: {n} archivos en {out}. Ver resumen_pak.txt y la carpeta png")
