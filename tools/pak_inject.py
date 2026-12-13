# Reinsertor de texturas para DATA.PAK / DATA.IDX de Nightcaster.
# Requiere haber corrido antes pak_tool.py (carpeta D:\NC_pak con los .dds originales numerados).
#
# Paso A: PNG editados -> DDS (usa texconv.exe de Microsoft DirectXTex)
#   python pak_inject.py convertir "D:\NC_png_editados" "D:\NC_pak" "D:\NC_dds_nuevos" "D:\Games\00 Roms\Xbox\texconv.exe"
#
# Paso B: DDS -> nuevos DATA.PAK y DATA.IDX (los originales NO se tocan)
#   python pak_inject.py inyectar "D:\Games\00 Roms\Xbox\Nightcaster" "D:\NC_dds_nuevos" "D:\NC_pak_nuevo"
#
# Convencion de nombres: los PNG/DDS de entrada empiezan con el numero de registro de 4 digitos
# que usa pak_tool.py (ejemplo: 4807_68C00148.png, 4807_68C00148_128x128_DXT5.png o 4807.dds).
# Si el nombre trae el hash, se verifica contra DATA.IDX.
#
# Reglas del reinsertor:
#   - El DDS nuevo debe tener el mismo largo, alto, ancho, FourCC, cantidad de mipmaps y tamano total
#     que el original (el paso A lo garantiza reutilizando la cabecera original).
#   - Si la entrada comprimida entra en el espacio original: se escribe en el mismo offset.
#   - Si no entra: se agrega al final de DATA.PAK alineada a 512 bytes y se actualiza el offset.
#   - Nunca se tocan el hash ni los punteros izquierdo/derecho del registro.
import sys, os, re, struct, zlib, shutil, subprocess, tempfile

ALINEACION = 512
FORMATOS_TEXCONV = {b"DXT1": "BC1_UNORM", b"DXT5": "BC3_UNORM"}


def numero_y_hash(nombre):
    m = re.match(r"^(\d{4})(?:_([0-9A-Fa-f]{8}))?", nombre)
    if not m:
        raise SystemExit(f"Nombre invalido (debe empezar con NNNN): {nombre}")
    return int(m.group(1)), (int(m.group(2), 16) if m.group(2) else None)


def inicio_pixeles(dds):
    return 148 if dds[84:88] == b"DX10" else 128


def buscar_original(carpeta_pak, num):
    pref = f"{num:04d}_"
    for f in sorted(os.listdir(carpeta_pak)):
        if f.startswith(pref) and f.lower().endswith(".dds"):
            return os.path.join(carpeta_pak, f)
    raise SystemExit(f"No hay .dds original para el registro {num:04d} en {carpeta_pak}")


def pixeles_sin_comprimir(png_path, orig, nombre):
    """Texturas RGB32/ARGB32 sin comprimir: empaqueta los pixeles del PNG con las mascaras de la cabecera DDS original
    y genera la cadena de mipmaps (filtro de caja) con la misma cantidad que el original."""
    import numpy as np
    from PIL import Image
    pf_flags, bits = struct.unpack_from("<II", orig, 80)[0], struct.unpack_from("<I", orig, 88)[0]
    if not (pf_flags & 0x40) or bits != 32:
        raise SystemExit(f"{nombre}: formato sin comprimir no soportado (flags {pf_flags:#x}, {bits} bits); solo 32 bits")
    masks = struct.unpack_from("<4I", orig, 92)          # R, G, B, A
    alto, ancho = struct.unpack_from("<II", orig, 12)
    mips = max(1, struct.unpack_from("<I", orig, 28)[0])
    im = Image.open(png_path).convert("RGBA")
    if im.size != (ancho, alto):
        raise SystemExit(f"{nombre}: el PNG mide {im.size} y el DDS original {(ancho, alto)}")
    out = bytearray()
    nivel = im
    for i in range(mips):
        w, h = max(1, ancho >> i), max(1, alto >> i)
        if i > 0:
            nivel = nivel.resize((w, h), Image.BOX)
        a = np.array(nivel).astype(np.uint32)
        v = np.zeros((h, w), np.uint32)
        for canal, m in enumerate(masks):
            if m == 0:
                continue
            shift = (m & -m).bit_length() - 1
            nbits = bin(m).count("1")
            v |= ((a[..., canal] >> (8 - nbits)) << shift) & m
        out += v.astype("<u4").tobytes()
    return bytes(out)


def convertir(png_dir, pak_dir, out_dir, texconv):
    os.makedirs(out_dir, exist_ok=True)
    pngs = sorted(f for f in os.listdir(png_dir) if f.lower().endswith(".png"))
    if not pngs:
        raise SystemExit("No hay .png en la carpeta de editados.")
    for f in pngs:
        num, _ = numero_y_hash(f)
        orig = open(buscar_original(pak_dir, num), "rb").read()
        fourcc = orig[84:88]
        if fourcc in FORMATOS_TEXCONV:
            mips = max(1, struct.unpack_from("<I", orig, 28)[0])
            with tempfile.TemporaryDirectory() as tmp:
                cmd = [texconv, "-nologo", "-y", "-f", FORMATOS_TEXCONV[fourcc],
                       "-m", str(mips), "-o", tmp, os.path.join(png_dir, f)]
                r = subprocess.run(cmd, capture_output=True, text=True)
                salida = os.path.join(tmp, os.path.splitext(f)[0] + ".dds")
                if r.returncode != 0 or not os.path.exists(salida):
                    raise SystemExit(f"{f}: texconv fallo\n{r.stdout}\n{r.stderr}")
                nuevo = open(salida, "rb").read()
            pix = nuevo[inicio_pixeles(nuevo):]
        else:
            pix = pixeles_sin_comprimir(os.path.join(png_dir, f), orig, f)
        pix_orig = orig[inicio_pixeles(orig):]
        if len(pix) != len(pix_orig):
            raise SystemExit(f"{f}: datos de pixeles de {len(pix)} bytes, el original tiene {len(pix_orig)}. "
                             "Revisar que el PNG tenga las mismas dimensiones que el original.")
        dst = os.path.join(out_dir, f"{num:04d}.dds")
        open(dst, "wb").write(orig[:inicio_pixeles(orig)] + pix)
        print(f"OK {f} -> {dst}")


def validar(nuevo, orig, nombre):
    if nuevo[:4] != b"DDS ":
        raise SystemExit(f"{nombre}: no es DDS")
    for off, tam, que in ((12, 4, "alto"), (16, 4, "ancho"), (28, 4, "mipmaps"), (84, 4, "FourCC")):
        if nuevo[off:off + tam] != orig[off:off + tam]:
            raise SystemExit(f"{nombre}: {que} distinto del original")
    if len(nuevo) != len(orig):
        raise SystemExit(f"{nombre}: tamano {len(nuevo)} distinto del original {len(orig)}")


def inyectar(game, dds_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    idx_path, pak_path = (os.path.join(game, n) for n in ("DATA.IDX", "DATA.PAK"))
    idx = bytearray(open(idx_path, "rb").read())
    n = len(idx) // 20
    recs = [list(struct.unpack_from("<5I", idx, 20 * i)) for i in range(n)]
    pak_size = os.path.getsize(pak_path)
    orden = sorted(range(n), key=lambda i: recs[i][1])
    limite = {i: (recs[orden[k + 1]][1] if k + 1 < n else pak_size) for k, i in enumerate(orden)}

    nuevo_pak = os.path.join(out_dir, "DATA.PAK")
    shutil.copyfile(pak_path, nuevo_pak)
    origen = open(pak_path, "rb")
    destino = open(nuevo_pak, "r+b")

    archivos = sorted(f for f in os.listdir(dds_dir) if f.lower().endswith(".dds"))
    if not archivos:
        raise SystemExit("No hay .dds en la carpeta indicada.")
    for f in archivos:
        num, h = numero_y_hash(f)
        if num >= n:
            raise SystemExit(f"{f}: registro {num} fuera de rango (hay {n})")
        hash_, off, size, izq, der = recs[num]
        if h is not None and h != hash_:
            raise SystemExit(f"{f}: hash {h:08X} no coincide con DATA.IDX ({hash_:08X})")
        origen.seek(off)
        raw = origen.read(size)
        orig_dds = zlib.decompress(raw[4:])
        dds = open(os.path.join(dds_dir, f), "rb").read()
        validar(dds, orig_dds, f)

        entrada = struct.pack("<I", len(dds)) + zlib.compress(dds, 9)
        if off + len(entrada) <= limite[num]:
            destino.seek(off)
            destino.write(entrada + b"\x00" * max(0, size - len(entrada)))
            donde = f"en su lugar (offset 0x{off:X})"
        else:
            destino.seek(0, os.SEEK_END)
            fin = destino.tell()
            off = (fin + ALINEACION - 1) // ALINEACION * ALINEACION
            destino.write(b"\x00" * (off - fin) + entrada)
            donde = f"al final del PAK (offset 0x{off:X})"
        recs[num][1], recs[num][2] = off, len(entrada)
        struct.pack_into("<5I", idx, 20 * num, hash_, off, len(entrada), izq, der)
        print(f"OK {f}: registro {num:04d}, {len(entrada)} bytes (antes {size}), {donde}")

    destino.close(); origen.close()
    open(os.path.join(out_dir, "DATA.IDX"), "wb").write(idx)
    print(f"Listo. Copiar DATA.PAK y DATA.IDX de {out_dir} a la carpeta del juego.")


if __name__ == "__main__":
    a = sys.argv
    if len(a) >= 6 and a[1] == "convertir":
        convertir(a[2], a[3], a[4], a[5])
    elif len(a) >= 5 and a[1] == "inyectar":
        inyectar(a[2], a[3], a[4])
    else:
        print(__doc__ or open(__file__, encoding="utf-8").read().split("import sys")[0])
