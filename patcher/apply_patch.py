"""Parche al español de NightCaster: Defeat the Darkness (Xbox, USA).

Uso:  python apply_patch.py "juego_original.iso" ["salida.iso"]

Necesita extract-xiso y xdelta3 en esta carpeta o en el PATH.
"""
import hashlib, json, os, shutil, subprocess, sys, tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))


def herramienta(nombre):
    for c in (os.path.join(AQUI, nombre + ".exe"), os.path.join(AQUI, nombre)):
        if os.path.isfile(c):
            return c
    c = shutil.which(nombre)
    if c:
        return c
    sys.exit(f"Falta {nombre}: copialo en {AQUI}")


def sha1(ruta):
    h = hashlib.sha1()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def raiz_juego(carpeta):
    for d, _, archivos in os.walk(carpeta):
        if any(a.upper() == "DATA.IDX" for a in archivos):
            return d
    sys.exit("El ISO no contiene DATA.IDX: no es NightCaster o no se pudo extraer.")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    iso = os.path.abspath(sys.argv[1])
    salida = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else
                             os.path.join(os.path.dirname(iso), "Nightcaster_ES.iso"))
    if not os.path.isfile(iso):
        sys.exit(f"No existe el archivo: {iso}")
    if os.path.exists(salida):
        sys.exit(f"Ya existe {salida}. Borralo o elegí otro nombre.")
    with open(os.path.join(AQUI, "manifest.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    xiso, xdelta = herramienta("extract-xiso"), herramienta("xdelta3")

    # la carpeta temporal va junto a la salida para usar el mismo disco
    with tempfile.TemporaryDirectory(dir=os.path.dirname(salida), prefix="nc_tmp_") as tmp:
        print("1/4 Extrayendo el ISO...")
        juego_dir = os.path.join(tmp, "game")
        subprocess.run([xiso, "-q", "-d", juego_dir, "-x", iso], check=True, cwd=tmp)
        juego = raiz_juego(juego_dir)

        print("2/4 Verificando los archivos originales...")
        errores = []
        for a in manifest["archivos"]:
            ruta = os.path.join(juego, *a["ruta"].split("/"))
            if not os.path.isfile(ruta):
                errores.append(f"falta {a['ruta']}")
                continue
            h = sha1(ruta)
            if h == a["sha1_nuevo"]:
                errores.append(f"{a['ruta']} ya está parcheado")
            elif h != a["sha1_original"]:
                errores.append(f"{a['ruta']} no coincide con la versión soportada")
        if errores:
            sys.exit("No se puede parchear este ISO:\n  " + "\n  ".join(errores))

        print("3/4 Aplicando el parche...")
        for a in manifest["archivos"]:
            ruta = os.path.join(juego, *a["ruta"].split("/"))
            nuevo = ruta + ".nuevo"
            subprocess.run([xdelta, "-d", "-f", "-B", "268435456", "-s", ruta,
                            os.path.join(AQUI, "patches", a["parche"]), nuevo], check=True)
            if sha1(nuevo) != a["sha1_nuevo"]:
                sys.exit(f"El resultado de {a['ruta']} no coincide. Se canceló.")
            os.replace(nuevo, ruta)

        print("4/4 Armando el ISO traducido...")
        # extract-xiso crea el ISO en la carpeta actual: se usa una ruta relativa
        subprocess.run([xiso, "-q", "-c", os.path.relpath(juego, tmp), "out.iso"], check=True, cwd=tmp)
        shutil.move(os.path.join(tmp, "out.iso"), salida)
    print(f"Listo: {salida}")


if __name__ == "__main__":
    main()
