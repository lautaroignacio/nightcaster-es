"""Genera el paquete del parche comparando el ISO original con los archivos traducidos.

Uso:
  python build/make_patch.py --iso "original.iso" --pak "D:\\NC_pak_nuevo" --str "D:\\NC_str_nuevos"

Crea dist/nightcaster-es-v0.1/ y dist/nightcaster-es-v0.1.zip.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATCHER = os.path.join(REPO, "patcher")
sys.path.insert(0, PATCHER)
from apply_patch import herramienta, sha1, raiz_juego  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iso", required=True, help="ISO original sin modificar")
    ap.add_argument("--pak", required=True, help="carpeta con DATA.PAK y DATA.IDX nuevos")
    ap.add_argument("--str", required=True, dest="strs", help="carpeta con los .str nuevos (y UI)")
    ap.add_argument("--version", default="v0.1")
    args = ap.parse_args()

    nuevos = {n: os.path.join(args.pak, n) for n in ("DATA.PAK", "DATA.IDX")}
    for d, _, archivos in os.walk(args.strs):
        for a in archivos:
            if a.lower().endswith(".str"):
                p = os.path.join(d, a)
                nuevos[os.path.relpath(p, args.strs).replace(os.sep, "/")] = p
    faltan = [p for p in nuevos.values() if not os.path.isfile(p)]
    if faltan:
        sys.exit("Faltan archivos: " + ", ".join(faltan))
    if len(nuevos) != 24:
        sys.exit(f"Se esperaban 22 .str + DATA.PAK + DATA.IDX; hay {len(nuevos)} archivos.")

    xiso, xdelta = herramienta("extract-xiso"), herramienta("xdelta3")
    nombre = f"nightcaster-es-{args.version}"
    dist = os.path.join(REPO, "dist", nombre)
    shutil.rmtree(dist, ignore_errors=True)
    os.makedirs(os.path.join(dist, "patches"))

    with tempfile.TemporaryDirectory(dir=os.path.join(REPO, "dist"), prefix="nc_tmp_") as tmp:
        juego_dir = os.path.join(tmp, "game")
        subprocess.run([xiso, "-q", "-d", juego_dir, "-x", os.path.abspath(args.iso)], check=True, cwd=tmp)
        juego = raiz_juego(juego_dir)
        archivos = []
        for rel, nuevo in sorted(nuevos.items()):
            viejo = os.path.join(juego, *rel.split("/"))
            if not os.path.isfile(viejo):
                sys.exit(f"{rel} no existe en el ISO original")
            h_viejo, h_nuevo = sha1(viejo), sha1(nuevo)
            if h_viejo == h_nuevo:
                print(f"sin cambios, se omite: {rel}")
                continue
            parche = rel.replace("/", "__") + ".xdelta"
            subprocess.run([xdelta, "-e", "-9", "-f", "-S", "none", "-B", "268435456",
                            "-s", viejo, nuevo, os.path.join(dist, "patches", parche)], check=True)
            archivos.append(dict(ruta=rel, parche=parche, sha1_original=h_viejo, sha1_nuevo=h_nuevo))
            print(f"OK {rel}")

    with open(os.path.join(dist, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(dict(version=args.version, sha1_iso_original=sha1(args.iso), archivos=archivos), f, indent=2)
    for a in ("apply_patch.py", "APLICAR.bat", "LEEME.txt"):
        shutil.copy(os.path.join(PATCHER, a), dist)
    shutil.make_archive(dist, "zip", dist)
    total = sum(os.path.getsize(os.path.join(dist, "patches", a["parche"])) for a in archivos)
    print(f"\n{len(archivos)} parches, {total / 1e6:.1f} MB -> {dist}.zip")


if __name__ == "__main__":
    main()
