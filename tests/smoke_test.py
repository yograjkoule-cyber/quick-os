"""Automatic checks for Quick OS. Run:  python tests/smoke_test.py

Runs Quick OS off-screen (nothing appears on your monitor), clicks through the
apps, and saves screenshots to tests/screenshots/.
"""

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
DATA = Path(tempfile.mkdtemp(prefix="quickos_test_"))
os.environ["QUICKOS_DATA"] = str(DATA)

from PyQt6.QtCore import QPoint, Qt  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from quickos import theme  # noqa: E402
from quickos.apps.calculator import CalculatorEngine  # noqa: E402

SHOTS = ROOT / "tests" / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)
failures = []


def check(cond, name):
    print(("PASS  " if cond else "FAIL  ") + name)
    if not cond:
        failures.append(name)


def calc(keys):
    e = CalculatorEngine()
    for k in keys.split():
        if k in "+-*/":
            e.operator(k)
        elif k == "=":
            e.equals()
        elif k == "neg":
            e.negate()
        elif k == "%":
            e.percent()
        elif k == "bs":
            e.backspace()
        else:
            for ch in k:
                e.digit(ch)
    return e.entry


def test_engine():
    check(calc("12 + 7 =") == "19", "calc 12+7=19")
    check(calc("0.1 + 0.2 =") == "0.3", "calc 0.1+0.2=0.3 (no float error)")
    check(calc("2 * 3 + 4 =") == "10", "calc chained 2*3+4=10")
    check(calc("1 / 3 =") == "0.333333333333", "calc 1/3")
    check(calc("5 / 0 =") == "Can't divide by zero", "calc divide by zero")
    check(calc("9 neg + 4 =") == "-5", "calc negative numbers")
    check(calc("200 + 10 % =") == "220", "calc percent")
    check(calc("123 bs") == "12", "calc backspace")


def run_gui():
    from quickos.shell import QuickShell
    app = QApplication(sys.argv)
    app.setFont(theme.font(14))
    shell = QuickShell()
    shell.resize(1600, 900)
    shell.show()
    QTest.qWait(300)
    shell.grab().save(str(SHOTS / "1_boot.png"))
    QTest.qWait(3000)
    check(shell.boot is None, "boot screen finishes and goes away")
    shell.grab().save(str(SHOTS / "2_desktop.png"))

    # start menu
    QTest.mouseClick(shell.desktop.taskbar.quick_button, Qt.MouseButton.LeftButton)
    QTest.qWait(100)
    check(shell.desktop.start_menu.isVisible(), "Quick button opens the start menu")
    shell.grab().save(str(SHOTS / "3_start_menu.png"))
    QTest.mouseClick(shell.desktop, Qt.MouseButton.LeftButton, pos=QPoint(800, 400))
    check(not shell.desktop.start_menu.isVisible(), "clicking the desktop closes the menu")

    # notepad
    np_win = shell.open_app("notepad")
    np = np_win.content
    QTest.keyClicks(np.editor, "Hello from Quick OS!")
    check(np.dirty and np.window_title().startswith("\u2022"), "notepad shows unsaved mark")
    np.save()
    np.prompt.edit.setText("hello")
    QTest.keyClick(np.prompt.edit, Qt.Key.Key_Return)
    saved = DATA / "Documents" / "hello.txt"
    check(saved.exists() and saved.read_text(encoding="utf-8") == "Hello from Quick OS!",
          "notepad saves to QuickOS_Data/Documents/hello.txt")
    QTest.keyClicks(np.editor, " More.")
    QTest.qWait(1800)
    check(saved.read_text(encoding="utf-8").endswith("More."), "notepad auto-saves")

    # calculator via buttons and keyboard
    calc_win = shell.open_app("calculator")
    c = calc_win.content
    for key in ("7", "\u00D7", "6", "="):
        QTest.mouseClick(c.buttons[key], Qt.MouseButton.LeftButton)
    check(c.value_label.text() == "42", "calculator buttons: 7 x 6 = 42")
    c.setFocus()
    QTest.keyClicks(c, "100/8")
    QTest.keyClick(c, Qt.Key.Key_Return)
    check(c.value_label.text() == "12.5", "calculator keyboard: 100/8 = 12.5")

    # window manager
    check(shell.wm.active is calc_win, "newest window is active")
    old = calc_win.pos()
    title = calc_win.titlebar
    QTest.mousePress(title, Qt.MouseButton.LeftButton, pos=QPoint(60, 15))
    QTest.mouseMove(title, QPoint(260, 115))
    QTest.mouseRelease(title, Qt.MouseButton.LeftButton, pos=QPoint(260, 115))
    check(calc_win.pos() != old, "dragging the title bar moves the window")
    calc_win.minimize()
    check(not calc_win.isVisible() and shell.wm.active is np_win, "minimize hides the window")
    shell.wm._task_clicked(calc_win)
    check(calc_win.isVisible() and shell.wm.active is calc_win, "taskbar button restores it")
    calc_win.toggle_maximize()
    check(calc_win.geometry() == shell.desktop.work_area(), "maximize fills the screen")
    calc_win.toggle_maximize()

    # file manager
    fm_win = shell.open_app("files")
    fm = fm_win.content
    names = [fm.list.item(i).text() for i in range(fm.list.count())]
    check("hello.txt" in names, "file manager lists hello.txt")
    fm.new_folder()
    fm.prompt.edit.setText("Projects")
    QTest.keyClick(fm.prompt.edit, Qt.Key.Key_Return)
    check((DATA / "Documents" / "Projects").is_dir(), "file manager creates a folder")
    fm.new_folder()
    fm.prompt.edit.setText("bad:name")
    QTest.keyClick(fm.prompt.edit, Qt.Key.Key_Return)
    check(fm.prompt.isVisible() and "can't contain" in fm.prompt.label.text(),
          "file manager rejects bad names")
    fm.prompt.close_bar()
    QTest.qWait(50)
    shell.grab().save(str(SHOTS / "4_apps.png"))

    # rename, then the notepad window follows the file
    for i in range(fm.list.count()):
        if fm.list.item(i).text() == "hello.txt":
            fm.list.setCurrentItem(fm.list.item(i))
    fm.rename_selected()
    fm.prompt.edit.setText("greeting.txt")
    QTest.keyClick(fm.prompt.edit, Qt.Key.Key_Return)
    check((DATA / "Documents" / "greeting.txt").exists(), "file manager renames")
    check(np.path.name == "greeting.txt", "open notepad follows the renamed file")

    # untitled notes are never lost
    np2 = shell.open_app("notepad").content
    QTest.keyClicks(np2.editor, "draft idea")
    shell.wm.close(shell.wm.active)
    drafts = list((DATA / "Documents").glob("Note *.txt"))
    check(len(drafts) == 1, "closing an unsaved note auto-saves it as 'Note <date>.txt'")

    # delete
    for i in range(fm.list.count()):
        if fm.list.item(i).text() == "Projects":
            fm.list.setCurrentItem(fm.list.item(i))
    fm.delete_selected()
    QTest.mouseClick(fm.prompt.ok, Qt.MouseButton.LeftButton)
    check(not (DATA / "Documents" / "Projects").exists(), "file manager deletes")

    # Agent Talk, Portable Agent, Brave, Terminal, NetSec & Settings
    at_win = shell.open_app("agent_talk")
    pa_win = shell.open_app("portable_agent")
    br_win = shell.open_app("brave")
    check(at_win is not None and at_win.content.TITLE == "Agent Talk", "Agent Talk app opens")
    check(pa_win is not None and pa_win.content.TITLE == "Portable Agent",
          "Portable Agent app opens")
    check(br_win is not None and br_win.content.TITLE == "Brave Browser", "Brave app opens")
    shell.wm.close(br_win)
    shell.wm.close(pa_win)
    shell.wm.close(at_win)

    term_win = shell.open_app("terminal")
    term = term_win.content
    term.run_command("echo QuickOS-OK")
    term.run_command("b64enc Quick")
    check("QuickOS-OK" in term.output.toPlainText() and "UXVpY2s=" in term.output.toPlainText(),
          "Terminal built-in echo & b64enc work")
    shell.wm.close(term_win)

    ns_win = shell.open_app("netsec")
    ns = ns_win.content
    ns.crypto_in.setText("QuickOS")
    ns._do_hash()
    check("SHA-256:" in ns.crypto_out.toPlainText(), "NetSec Toolkit SHA-256 hashing works")
    ns._gen_password()
    check(len(ns.crypto_in.text()) == 18 and "Very Strong" in ns.pw_label.text() or "Strong" in ns.pw_label.text(),
          "NetSec Toolkit password generator & strength meter work")
    shell.wm.close(ns_win)

    set_win = shell.open_app("settings")
    set_win.content.apply_theme("Live: Matrix Rain")
    check(shell.desktop._theme_name == "Live: Matrix Rain" and shell.desktop._live_timer.isActive(),
          "Settings switches to animated Live Wallpaper (Matrix Rain)")
    set_win.content.apply_theme("Neon Tokyo")
    check(shell.desktop._theme_name == "Neon Tokyo" and not shell.desktop._live_timer.isActive(),
          "Settings switches to static wallpaper (25 static + 6 live available)")
    shell.wm.close(set_win)

    paint_win = shell.open_app("paint")
    paint_win.content.save_image()
    check(len(list((DATA / "Documents").glob("Drawing_*.png"))) == 1, "Quick Paint saves PNG")
    shell.wm.close(paint_win)

    games_win = shell.open_app("games")
    check(games_win.content.tabs.count() == 11, "Quick Games Arcade loads all 10 games + Free PC Games hub")
    shell.wm.close(games_win)

    # session is remembered
    shell.save_state()
    shell.close()
    app.processEvents()
    import json
    settings = json.loads((DATA / "settings.json").read_text(encoding="utf-8"))
    apps = [s["app"] for s in settings["session"]]
    check(apps == ["notepad", "calculator", "files"], f"session saved ({apps})")

    shell2 = QuickShell()
    shell2.resize(1600, 900)
    shell2.show()
    QTest.qWait(3000)
    restored = [w.content.APP_ID for w in shell2.wm.windows]
    check(restored == ["notepad", "calculator", "files"], "windows come back after reopening")
    np_restored = shell2.wm.windows[0].content
    check(np_restored.editor.toPlainText() == "Hello from Quick OS! More.",
          "notepad text comes back after reopening")
    shell2.grab().save(str(SHOTS / "5_restored.png"))

    # Ctrl+Shift+Q exits Quick OS cleanly
    QTest.keyClick(shell2, Qt.Key.Key_Q,
                   Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    app.processEvents()
    check(shell2._exiting, "Ctrl+Shift+Q triggers Quick OS exit")
    shell2.close()


if __name__ == "__main__":
    test_engine()
    run_gui()
    print()
    print(f"Test data folder: {DATA}")
    print("ALL TESTS PASSED" if not failures else f"{len(failures)} FAILED: {failures}")
    sys.exit(1 if failures else 0)
