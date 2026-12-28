# Indie Pop Radio — reproductor de escritorio 2.1

Licencia: GPL-3.0-or-later (ver `LICENSE` y `LICENSE-ASSETS.md`).
Qt 6 (PySide6) si está instalado; si no, Qt 5 (PyQt5).

    sudo apt install ./indiepop-radio_2.1.1-1_all.deb   # instalar
    DESTDIR=/tmp/raiz PREFIX=/usr ./install.sh          # instalar archivos
    ./build-deb.sh                                      # armar el paquete
    python3 -m unittest discover -s tests               # pruebas
    python3 tools/make_icons.py                         # regenerar íconos

`indiepop/`: api (datos y carátulas), player (stream y reconexión), window y
widgets (interfaz), theme, i18n, favorites, mpris.
`tools/demo.py` y `tools/shots.py` prueban la app contra una radio simulada
(necesitan `DEMO_DIR` con `tone.mp3` y `art0.png`…`art5.png`).
