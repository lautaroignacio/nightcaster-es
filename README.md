# NightCaster: Defeat the Darkness — Parche al español (Xbox)

Traducción no oficial al español neutro de la versión USA. Estado: **v0.1 beta**.

## Instalar
Descargar el `.zip` de **Releases** y seguir `LEEME.txt`.
No se distribuye el juego: se necesita una copia propia.

## Qué traduce
- Textos (`.str`): menús, Libro de Hechizos, diálogos, niveles y créditos.
- 38 texturas con texto.

## Estado de pruebas
- Probado en xemu: arranque, menús y Libro de Hechizos.
- Falta revisar en pantalla el juego completo.
- No probado en consola real.

Reportar textos en inglés, cortados o desalineados en **Issues**, con captura y lugar.

## Para desarrolladores
- `tools/`: extracción y reinserción de textos (formato LSBL) y texturas (`DATA.PAK`/`DATA.IDX`).
- `translation/`: textos en español.
- `build/make_patch.py`: genera el paquete de Releases desde un ISO original propio.

## Créditos
Traducción: Lautaro.
Herramientas de terceros: extract-xiso, xdelta3, texconv (DirectXTex).
Fuentes (SIL Open Font License, no incluidas): Almendra, Metamorphous, Cinzel.

## Aviso
Proyecto sin fines de lucro, sin relación con los titulares del juego.
La licencia MIT cubre solo el código, no el juego ni su contenido.

---

## English
Unofficial Spanish translation patch for the USA release. Beta. Download the release `.zip`,
put `extract-xiso.exe` and `xdelta3.exe` next to it, and drag your own original ISO onto `APLICAR.bat`
(Python 3 required). The game is not included.
