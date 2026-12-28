"""Textos en español e inglés."""
from .qt import QtCore

QLocale = QtCore.QLocale

_ROWS = """
tagline|Indie pop en español · Uruguay|Spanish-language indie pop · Uruguay
live|EN VIVO|LIVE
on_air|Ahora suena|Now playing
off_air|En la radio|On the radio
connecting_radio|Conectando con la radio…|Connecting to the radio…
live_radio|Radio en vivo|Live radio
track|Tema|Track
listener_one|1 oyente|1 listener
listeners|{n} oyentes|{n} listeners
recent|Recientes|Recent
favorites|Favoritos|Favorites
no_recent|Los temas que sonaron aparecerán acá.|Recently played tracks will show up here.
no_favorites|Tocá el corazón de un tema para guardarlo acá.|Tap a track's heart to save it here.
export|Exportar lista…|Export list…
export_failed|No se pudo guardar el archivo.|The file could not be saved.
st_stopped|Listo para escuchar|Ready to play
st_connecting|Conectando…|Connecting…
st_playing|En el aire|On air
st_alternative|En el aire (modo alternativo)|On air (fallback mode)
st_reconnecting|Reconectando en {sec} s|Reconnecting in {sec} s
st_offline|Sin información de la radio|No information from the radio
st_copied|Copiado al portapapeles|Copied to clipboard
play|Escuchar en vivo (Espacio)|Listen live (Space)
stop|Detener (Espacio)|Stop (Space)
mute|Silenciar (M)|Mute (M)
volume|Volumen|Volume
sleep|Temporizador de apagado|Sleep timer
sleep_off|Desactivado|Off
sleep_min|{n} minutos|{n} minutes
sleep_left|Se apaga en {t}|Stops in {t}
mini|Mini reproductor (Ctrl+M)|Mini player (Ctrl+M)
expand|Volver a la ventana completa|Back to full window
fullscreen|Pantalla completa (F11)|Full screen (F11)
settings|Ajustes|Settings
like|Guardar en favoritos (F)|Save to favorites (F)
unlike|Quitar de favoritos (F)|Remove from favorites (F)
copy|Copiar nombre del tema|Copy track name
spotify|Buscar en Spotify|Search on Spotify
youtube|Buscar en YouTube|Search on YouTube
more|Más opciones|More options
theme|Tema de color|Color theme
theme_system|Seguir al sistema|Follow system
theme_light|Claro|Light
theme_dark|Oscuro|Dark
language|Idioma|Language
lang_system|Seguir al sistema|Follow system
lang_es|Español|Español
lang_en|English|English
on_top|Mini reproductor siempre visible|Keep mini player on top
autoplay|Reproducir al iniciar|Play on startup
notifications|Avisar cuando cambia el tema|Notify on track change
close_tray|Al cerrar, seguir sonando en la bandeja|Keep playing in tray when closed
website|Sitio web|Website
about|Acerca de|About
about_text|Radio online de Uruguay.|Online radio from Uruguay.
version|Versión|Version
tray_toggle|Reproducir / Detener|Play / Stop
tray_show|Mostrar ventana|Show window
quit|Salir|Quit
tray_hidden|Sigue sonando desde la bandeja del sistema.|Still playing from the system tray.
"""
STRINGS = {"es": {}, "en": {}}
for _line in _ROWS.strip().splitlines():
    _key, STRINGS["es"][_key], STRINGS["en"][_key] = _line.split("|")


def resolve(mode):
    if mode in STRINGS:
        return mode
    return "es" if QLocale.system().name().lower().startswith("es") else "en"
