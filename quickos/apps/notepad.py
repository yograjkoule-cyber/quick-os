"""Notepad: write notes and save them in QuickOS_Data/Documents."""

from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QKeySequence, QShortcut
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QMenu, QPlainTextEdit, QPushButton, QVBoxLayout

from .. import storage
from .common import TEXT_EXTENSIONS, AppBase, PromptBar, bus, check_name


class Notepad(AppBase):
    APP_ID = "notepad"
    TITLE = "Notepad"
    ICON = "notepad"
    SIZE = (760, 520)

    def __init__(self, shell, state=None):
        super().__init__(shell, state)
        self.path = None
        self.dirty = False
        self._loading = False

        col = QVBoxLayout(self)
        col.setContentsMargins(0, 4, 0, 0)
        col.setSpacing(6)

        bar = QHBoxLayout()
        bar.setSpacing(6)
        self.new_btn = QPushButton("New", self)
        self.open_btn = QPushButton("Open \u25BE", self)
        self.save_btn = QPushButton("Save", self)
        self.save_as_btn = QPushButton("Save As", self)
        for b in (self.new_btn, self.open_btn, self.save_btn, self.save_as_btn):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            bar.addWidget(b)
        bar.addStretch(1)
        self.status = QLabel("", self)
        self.status.setStyleSheet("color: #8A92AA;")
        bar.addWidget(self.status)
        col.addLayout(bar)

        self.prompt = PromptBar(self)
        col.addWidget(self.prompt)

        self.editor = QPlainTextEdit(self)
        f = QFont("Consolas")
        f.setPixelSize(15)
        self.editor.setFont(f)
        self.editor.setPlaceholderText("Start typing your note here...")
        self.editor.setTabStopDistance(4 * self.editor.fontMetrics().horizontalAdvance(" "))
        col.addWidget(self.editor, 1)

        self.info = QLabel("", self)
        self.info.setStyleSheet("color: #8A92AA; font-size: 12px; padding-left: 2px;")
        col.addWidget(self.info)

        self.setFocusProxy(self.editor)

        self.open_menu = QMenu(self)
        self.open_menu.aboutToShow.connect(self._fill_open_menu)
        self.open_btn.setMenu(self.open_menu)
        self.new_btn.clicked.connect(self.new_note)
        self.save_btn.clicked.connect(self.save)
        self.save_as_btn.clicked.connect(self.save_as)
        self.editor.textChanged.connect(self._on_text_changed)
        self.editor.cursorPositionChanged.connect(self._update_info)

        for keys, slot in (("Ctrl+S", self.save), ("Ctrl+N", self.new_note),
                           ("Ctrl+Shift+S", self.save_as)):
            sc = QShortcut(QKeySequence(keys), self)
            sc.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            sc.activated.connect(slot)

        # Auto-save a moment after you stop typing (only for notes that have a name).
        self._autosave = QTimer(self)
        self._autosave.setSingleShot(True)
        self._autosave.setInterval(1500)
        self._autosave.timeout.connect(self._auto_save)

        if state and state.get("path"):
            self.load(storage.from_rel(state["path"]))
        self._update_info()

    # ---- titles & info -----------------------------------------------------
    def window_title(self):
        name = self.path.name if self.path else "Untitled"
        mark = "\u2022 " if self.dirty else ""
        return f"{mark}{name} - Notepad"

    def _set_dirty(self, dirty):
        if dirty != self.dirty:
            self.dirty = dirty
            self.title_changed.emit(self.window_title())

    def _update_info(self):
        c = self.editor.textCursor()
        text = self.editor.toPlainText()
        self.info.setText(f"Line {c.blockNumber() + 1}, Column {c.positionInBlock() + 1}"
                          f"   \u00B7   {len(text.split())} words   \u00B7   {len(text)} characters")

    def _flash(self, message):
        self.status.setText(message)
        QTimer.singleShot(2500, lambda: self.status.text() == message and self.status.setText(""))

    def _on_text_changed(self):
        if self._loading:
            return
        self._set_dirty(True)
        self._update_info()
        if self.path is not None:
            self._autosave.start()

    # ---- files ---------------------------------------------------------------
    def load(self, path: Path):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            self._flash(f"Couldn't open {path.name}")
            return False
        self._loading = True
        self.editor.setPlainText(text)
        self._loading = False
        self.path = path
        self.dirty = True       # force a title refresh
        self._set_dirty(False)
        self._update_info()
        return True

    def _write(self, path: Path) -> bool:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(self.editor.toPlainText(), encoding="utf-8")
        except OSError:
            self._flash("Couldn't save! Is the drive read-only?")
            return False
        self.path = path
        self.dirty = True
        self._set_dirty(False)
        bus().files_changed.emit()
        return True

    def save(self):
        if self.path is None:
            self.save_as()
        elif self._write(self.path):
            self._flash("Saved \u2713")

    def save_as(self):
        default = self.path.name if self.path else "My Note.txt"

        def done(text):
            name, error = check_name(text)
            if error:
                return error
            if not Path(name).suffix:
                name += ".txt"
            folder = self.path.parent if self.path else storage.documents_dir()
            target = folder / name
            if target.exists() and target != self.path:
                return f"\"{name}\" already exists. Pick a different name."
            if self._write(target):
                self._flash("Saved \u2713")
            return None

        self.prompt.ask("Save as:", done, default_text=default, ok_text="Save")

    def _auto_save(self):
        if self.path is not None and self.dirty:
            if self._write(self.path):
                self._flash("Auto-saved \u2713")

    def flush(self):
        """Make sure nothing is lost: save named notes, and give unnamed notes a name."""
        self._autosave.stop()
        if not self.dirty:
            return
        if self.path is not None:
            self._write(self.path)
        elif self.editor.toPlainText().strip():
            stamp = datetime.now().strftime("%Y-%m-%d %H-%M-%S")
            self._write(storage.unique_path(storage.documents_dir() / f"Note {stamp}.txt"))

    def new_note(self):
        self.flush()
        self._loading = True
        self.editor.clear()
        self._loading = False
        self.path = None
        self.dirty = True
        self._set_dirty(False)
        self._update_info()
        self.editor.setFocus()

    def _fill_open_menu(self):
        self.open_menu.clear()
        docs = storage.documents_dir()
        files = [p for p in docs.rglob("*")
                 if p.is_file() and p.suffix.lower() in TEXT_EXTENSIONS]
        files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        if not files:
            act = self.open_menu.addAction("No saved notes yet")
            act.setEnabled(False)
        for p in files[:25]:
            label = p.relative_to(docs).as_posix()
            self.open_menu.addAction(label, lambda p=p: self._open_file(p))
        self.open_menu.addSeparator()
        self.open_menu.addAction("Browse in File Manager...",
                                 lambda: self.shell.open_app("files"))

    def _open_file(self, path):
        self.flush()
        self.load(path)

    # ---- window life-cycle ----------------------------------------------------
    def session_state(self):
        self.flush()
        return {"path": storage.to_rel(self.path) if self.path else None}

    def on_close(self):
        self.flush()
