"""MPRIS: teclas multimedia, panel de sonido y pantalla de bloqueo. Opcional (python3-dbus)."""
from .qt import QT6

try:
    import dbus
    import dbus.service
    if QT6:  # Qt usa el bucle de GLib en Linux
        from dbus.mainloop.glib import DBusGMainLoop as MainLoop
    else:
        from dbus.mainloop.pyqt5 import DBusQtMainLoop as MainLoop
except Exception:
    dbus = None

from . import APP_ID, APP_TITLE

ROOT = "org.mpris.MediaPlayer2"
PLAYER = "org.mpris.MediaPlayer2.Player"


def create(window):
    if dbus is None:
        return None
    try:
        MainLoop(set_as_default=True)
        return _Service(window, dbus.SessionBus())
    except Exception:
        return None


if dbus is not None:

    class _Service(dbus.service.Object):
        def __init__(self, win, bus):
            self.win = win
            self._status, self._track = "Stopped", ("", "", "")
            super().__init__(bus, "/org/mpris/MediaPlayer2")
            self.bus_name_ref = dbus.service.BusName("org.mpris.MediaPlayer2." + APP_ID, bus, do_not_queue=True)

        def _metadata(self):
            title, artist, art_url = self._track
            meta = {"mpris:trackid": dbus.ObjectPath("/org/indiepop_radio/live")}
            if title:
                meta["xesam:title"] = dbus.String(title)
                meta["xesam:artist"] = dbus.Array([dbus.String(artist or APP_TITLE)], signature="s")
                meta["xesam:album"] = dbus.String(APP_TITLE)
            if art_url:
                meta["mpris:artUrl"] = dbus.String(art_url)
            return dbus.Dictionary(meta, signature="sv")

        def _props(self, iface):
            if iface == ROOT:
                empty = dbus.Array([], signature="s")
                return {"CanQuit": True, "CanRaise": True, "HasTrackList": False, "Identity": APP_TITLE,
                        "DesktopEntry": APP_ID, "SupportedUriSchemes": empty, "SupportedMimeTypes": empty}
            if iface == PLAYER:
                return {"PlaybackStatus": self._status, "LoopStatus": "None", "Rate": 1.0, "Shuffle": False,
                        "Metadata": self._metadata(), "Volume": self.win.current_volume() / 100.0,
                        "Position": dbus.Int64(0), "MinimumRate": 1.0, "MaximumRate": 1.0,
                        "CanGoNext": False, "CanGoPrevious": False, "CanPlay": True, "CanPause": True,
                        "CanSeek": False, "CanControl": True}
            raise dbus.exceptions.DBusException("Unknown interface " + iface)

        @dbus.service.method(dbus.PROPERTIES_IFACE, in_signature="ss", out_signature="v")
        def Get(self, iface, prop):
            return self._props(iface)[prop]

        @dbus.service.method(dbus.PROPERTIES_IFACE, in_signature="s", out_signature="a{sv}")
        def GetAll(self, iface):
            return dbus.Dictionary(self._props(iface), signature="sv")

        @dbus.service.method(dbus.PROPERTIES_IFACE, in_signature="ssv")
        def Set(self, iface, prop, value):
            if iface == PLAYER and prop == "Volume":
                self.win.volume.setValue(int(max(0.0, min(1.0, float(value))) * 100))

        @dbus.service.signal(dbus.PROPERTIES_IFACE, signature="sa{sv}as")
        def PropertiesChanged(self, iface, changed, invalidated):
            pass

        def _changed(self, **props):
            self.PropertiesChanged(PLAYER, dbus.Dictionary(props, signature="sv"), dbus.Array([], signature="s"))

        def set_playing(self, playing):
            status = "Playing" if playing else "Stopped"
            if status != self._status:
                self._status = status
                self._changed(PlaybackStatus=status)

        def set_track(self, title, artist, art_url):
            if (title, artist, art_url) != self._track:
                self._track = (title, artist, art_url)
                self._changed(Metadata=self._metadata())

        def set_volume(self):
            self._changed(Volume=self.win.current_volume() / 100.0)

        @dbus.service.method(ROOT)
        def Raise(self):
            self.win.show_front()

        @dbus.service.method(ROOT)
        def Quit(self):
            self.win.quit_app()

        @dbus.service.method(PLAYER)
        def Play(self):
            self.win.player.play()

        @dbus.service.method(PLAYER)
        def Pause(self):
            self.win.player.stop()

        @dbus.service.method(PLAYER)
        def Stop(self):
            self.win.player.stop()

        @dbus.service.method(PLAYER)
        def PlayPause(self):
            self.win.player.toggle()
