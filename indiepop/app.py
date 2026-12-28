"""Arranque: instancia única y opciones de línea de comandos."""
import argparse
import os
import sys

from .qt import QT6, QtCore, QtNetwork, QtWidgets

from . import APP_ID, APP_TITLE, APP_VERSION, SLUG, theme
from .window import Window, app_icon

Qt = QtCore.Qt
QLocalServer = QtNetwork.QLocalServer
QLocalSocket = QtNetwork.QLocalSocket
QApplication = QtWidgets.QApplication


def _socket_name():
    """En Flatpak, $XDG_RUNTIME_DIR/app/<id> es lo único que comparten dos instancias."""
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    if runtime and os.environ.get("FLATPAK_ID"):
        return os.path.join(runtime, "app", os.environ["FLATPAK_ID"], "instance")
    return f"{SLUG}-{os.getuid()}"


def main(argv=None):
    parser = argparse.ArgumentParser(prog=SLUG, description=APP_TITLE)
    parser.add_argument("--play", action="store_true", help="empezar a reproducir / start playing")
    parser.add_argument("--version", action="version", version=f"{APP_TITLE} {APP_VERSION}")
    args, qt_args = parser.parse_known_args(argv)

    if not QT6:
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    app = QApplication([SLUG, *qt_args])
    app.setApplicationName(SLUG)
    app.setApplicationDisplayName(APP_TITLE)
    app.setDesktopFileName(APP_ID)
    app.setQuitOnLastWindowClosed(False)

    socket_name = _socket_name()
    probe = QLocalSocket()
    probe.connectToServer(socket_name)
    if probe.waitForConnected(300):
        probe.write(b"play" if args.play else b"show")
        probe.waitForBytesWritten(300)
        probe.disconnectFromServer()
        return 0
    QLocalServer.removeServer(socket_name)
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.UserAccessOption)
    server.listen(socket_name)

    theme.load_fonts()
    app.setFont(theme.font(14))
    app.setWindowIcon(app_icon())
    window = Window()

    def second_instance():
        connection = server.nextPendingConnection()
        connection.waitForReadyRead(200)
        if bytes(connection.readAll()) == b"play":
            window.player.play()
        window.show_front()
        connection.deleteLater()

    server.newConnection.connect(second_instance)
    window.show()
    if args.play:
        window.player.play()
    return app.exec()
