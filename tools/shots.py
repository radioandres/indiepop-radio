import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import demo
from indiepop.qt import QtCore, QtWidgets
QEventLoop, QTimer = QtCore.QEventLoop, QtCore.QTimer
QApplication = QtWidgets.QApplication
from indiepop import theme
from indiepop.window import Window

app = QApplication(["x"])
app.setQuitOnLastWindowClosed(False)
theme.load_fonts()
win = Window()
win.show()


def wait(ms):
    loop = QEventLoop(); QTimer.singleShot(ms, loop.quit); loop.exec()


def shot(name, w=None, h=None):
    if w: win.resize(w, h)
    wait(600)
    win.grab().save(str(demo.W / f"{name}.png"))


win.set_language("es"); win.set_theme("dark")
win.player.play(); wait(5000)
print("state:", win.player.state, "alt:", win.player.alternative, "pos:", win.player.media.position())
win.like(win.now.history[1]); win.like_current()
shot("wide_dark", 1040, 700)
shot("narrow_dark", 420, 760)
shot("small", 380, 600)
win.set_theme("light"); shot("wide_light", 1040, 700)
win.tab_fav.setChecked(True); shot("fav_light", 1040, 700)
win.tab_recent.setChecked(True); win.set_theme("dark"); shot("big", 1920, 1040)
win.resize(1040, 700); wait(300); win.toggle_mini(); shot("mini")
win.toggle_mini(); wait(300); print("restored", win.width(), win.height(), win.mini)
demo.BLOCK.add("stream"); wait(22000); print("after outage:", win.player.state)
shot("reconnecting")
demo.BLOCK.clear(); wait(36000); print("recovered:", win.player.state)
win.set_sleep(15); wait(1500); print("sleep left", win.sleep_left)
win.player.stop(); print("stopped", win.player.state, win.sleep_left)
win.quit_app()
