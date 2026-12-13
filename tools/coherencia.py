# Busca como se tradujo en los .str cada termino que aparece tambien en las texturas.
# Cruza el ingles (de los .str ORIGINALES) con el espanol (de los .txt traducidos) usando el ID de cada frase.
# Requiere nc_str.py en la misma carpeta.
#
# Uso:
#   python coherencia.py "D:\NC_str_originales" "D:\NC_textos"
#
# Imprime en pantalla y guarda el resultado en coherencia.txt (en la carpeta actual).
# Para terminos cortos y comunes (Fire, Water, Light, Dark, Options, ...) solo cuenta la frase
# que es exactamente ese termino; para los demas, cualquier frase que lo contenga.
import sys, os
from nc_str import parse, read_strings, unesc, str_files

EXACTOS = ["Fire", "Water", "Light", "Dark", "Runes", "Wizardry", "Options", "Inventory", "Loading",
           "Hats", "Capes", "Press START", "Press Start", "Save Game", "Load Game"]
CONTIENE = ["Spell Description", "Item Description", "Green spell", "mana potion", "health potion",
            "Flamestone", "Wizardry", "Defeat the Dark", "Press any button", "to begin", "Loading",
            "Save Game", "Load Game", "Inventory", "Hat ", "Cape "]

def leer_txt(path):
    m = {}
    if not os.path.exists(path):
        return m
    for line in open(path, encoding="utf-8-sig").read().split("\n"):
        line = line.rstrip("\r")
        if line.startswith("[") and line[5:7] == "] ":
            m[line[1:5]] = unesc(line[7:])
    return m

def main(orig, txts):
    filas = []
    for p in str_files(orig):
        rel = os.path.relpath(p, orig)
        try:
            _, _, secs = parse(open(p, "rb").read())
            _, strings, _ = read_strings(secs[0])
        except Exception as ex:
            print(f"SALTEADO {rel}: {ex}"); continue
        es = leer_txt(os.path.join(txts, rel + ".txt"))
        for sid, en in strings:
            if sid is None:
                continue
            tag = f"{sid:04X}"
            e = en.strip().lower()
            hits = [t for t in EXACTOS if e == t.lower()]
            hits += [t for t in CONTIENE if t.lower() in e and len(e) <= 80 and t not in hits]
            for t in hits:
                filas.append((t, rel, tag, en.replace("\n", "\\n"), es.get(tag, "(sin traduccion)").replace("\n", "\\n")))
    filas.sort(key=lambda f: (f[0].lower(), f[1], f[2]))
    out, last = [], None
    for t, rel, tag, en, es in filas:
        if t != last:
            out.append(f"\n=== {t} ===")
            last = t
        out.append(f"{rel} [{tag}]\n    EN: {en}\n    ES: {es}")
    texto = "\n".join(out).lstrip("\n") + "\n"
    print(texto)
    open("coherencia.txt", "w", encoding="utf-8").write(texto)
    print(f"Guardado en coherencia.txt ({len(filas)} coincidencias)")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(open(__file__, encoding="utf-8").read().split("import sys")[0])
    else:
        main(sys.argv[1], sys.argv[2])
