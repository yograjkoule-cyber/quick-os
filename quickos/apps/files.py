"""File Manager: browse, create, rename and delete your Quick OS files."""

import shutil
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QIcon, QKeySequence, QShortcut
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QListView, QListWidget, QListWidgetItem,
                             QMenu, QPushButton, QVBoxLayout)

from .. import storage
from ..icons import icon_pixmap
from .common import TEXT_EXTENSIONS, AppBase, PromptBar, bus, check_name


def _nice_size(n: int) -> str:
    for unit in ("bytes", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "bytes" else f"{n:.1f} {unit}"
        n /= 1024


class FileManager(AppBase):
    APP_ID = "files"
    TITLE = "File Manager"
    ICON = "files"
    SIZE = (820, 540)

    def __init__(self, shell, state=None):
        super().__init__(shell, state)
        self.root = storage.documents_dir().resolve()
        self.cwd = self.root
        self.history = []
        if state and state.get("folder"):
            folder = storage.from_rel(state["folder"]).resolve()
            if folder.is_dir() and self._inside_root(folder):
                self.cwd = folder

        col = QVBoxLayout(self)
        col.setContentsMargins(0, 4, 0, 0)
        col.setSpacing(6)

        bar = QHBoxLayout()
        bar.setSpacing(6)
        self.back_btn = QPushButton("\u2190", self)
        self.back_btn.setToolTip("Back")
        self.up_btn = QPushButton("\u2191", self)
        self.up_btn.setToolTip("Up one folder")
        self.path_label = QLabel(self)
        self.path_label.setStyleSheet("font-size: 14px; font-weight: 600; padding: 0 6px;")
        self.new_folder_btn = QPushButton("New Folder", self)
        self.new_note_btn = QPushButton("New Note", self)
        self.rename_btn = QPushButton("Rename", self)
        self.delete_btn = QPushButton("Delete", self)
        for b in (self.back_btn, self.up_btn):
            b.setFixedWidth(40)
        bar.addWidget(self.back_btn)
        bar.addWidget(self.up_btn)
        bar.addWidget(self.path_label, 1)
        for b in (self.new_folder_btn, self.new_note_btn, self.rename_btn, self.delete_btn):
            bar.addWidget(b)
        for b in (self.back_btn, self.up_btn, self.new_folder_btn, self.new_note_btn,
                  self.rename_btn, self.delete_btn):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        col.addLayout(bar)

        self.prompt = PromptBar(self)
        col.addWidget(self.prompt)

        self.list = QListWidget(self)
        self.list.setViewMode(QListView.ViewMode.IconMode)
        self.list.setIconSize(QSize(52, 52))
        self.list.setGridSize(QSize(116, 104))
        self.list.setMovement(QListView.Movement.Static)
        self.list.setResizeMode(QListView.ResizeMode.Adjust)
        self.list.setWordWrap(True)
        self.list.setUniformItemSizes(True)
        self.list.setSpacing(4)
        self.list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        col.addWidget(self.list, 1)

        self.status = QLabel(self)
        self.status.setStyleSheet("color: #8A92AA; font-size: 12px; padding-left: 2px;")
        col.addWidget(self.status)
        self.setFocusProxy(self.list)

        self.back_btn.clicked.connect(self.go_back)
        self.up_btn.clicked.connect(self.go_up)
        self.new_folder_btn.clicked.connect(self.new_folder)
        self.new_note_btn.clicked.connect(self.new_note)
        self.rename_btn.clicked.connect(self.rename_selected)
        self.delete_btn.clicked.connect(self.delete_selected)
        self.list.itemActivated.connect(self.open_item)
        self.list.itemSelectionChanged.connect(self._update_buttons)
        self.list.customContextMenuRequested.connect(self._context_menu)
        for keys, slot in (("Delete", self.delete_selected), ("F2", self.rename_selected),
                           ("Backspace", self.go_back), ("F5", self.refresh)):
            sc = QShortcut(QKeySequence(keys), self.list)
            sc.setContext(Qt.ShortcutContext.WidgetShortcut)
            sc.activated.connect(slot)
        bus().files_changed.connect(self.refresh)

        self.refresh()

    # ---- helpers -------------------------------------------------------------
    def _inside_root(self, path: Path) -> bool:
        try:
            path.resolve().relative_to(self.root)
            return True
        except ValueError:
            return False

    def _selected_path(self):
        item = self.list.currentItem()
        if item is None or not item.isSelected():
            return None
        return Path(item.data(Qt.ItemDataRole.UserRole))

    def _update_buttons(self):
        has = self._selected_path() is not None
        self.rename_btn.setEnabled(has)
        self.delete_btn.setEnabled(has)
        self.back_btn.setEnabled(bool(self.history))
        self.up_btn.setEnabled(self.cwd != self.root)

    def refresh(self):
        if not self.cwd.is_dir():
            self.cwd = self.root
        previous = self._selected_path()
        self.list.clear()
        try:
            entries = sorted(self.cwd.iterdir(),
                             key=lambda p: (not p.is_dir(), p.name.lower()))
        except OSError:
            entries = []
        folder_icon = QIcon(icon_pixmap("folder", 52))
        file_icon = QIcon(icon_pixmap("file", 52))
        for p in entries:
            if p.name.startswith("."):
                continue
            item = QListWidgetItem(folder_icon if p.is_dir() else file_icon, p.name)
            item.setData(Qt.ItemDataRole.UserRole, str(p))
            try:
                st = p.stat()
                when = datetime.fromtimestamp(st.st_mtime).strftime("%d %b %Y, %I:%M %p")
                item.setToolTip(f"{p.name}\nModified: {when}" +
                                ("" if p.is_dir() else f"\nSize: {_nice_size(st.st_size)}"))
            except OSError:
                pass
            self.list.addItem(item)
            if previous is not None and p == previous:
                self.list.setCurrentItem(item)
        rel = self.cwd.relative_to(self.root)
        parts = ["Documents", *rel.parts]
        self.path_label.setText("  \u203A  ".join(parts))
        count = self.list.count()
        self.status.setText("This folder is empty. Use \"New Note\" or \"New Folder\" to add"
                            " something." if count == 0 else
                            f"{count} item{'s' if count != 1 else ''}   \u00B7   "
                            "Double-click to open, right-click for more")
        self._update_buttons()

    def _go(self, folder: Path, remember=True):
        if remember:
            self.history.append(self.cwd)
        self.cwd = folder
        self.refresh()

    # ---- actions -------------------------------------------------------------
    def open_item(self, item):
        path = Path(item.data(Qt.ItemDataRole.UserRole))
        if path.is_dir():
            self._go(path)
        elif path.suffix.lower() in TEXT_EXTENSIONS or path.suffix == "":
            self.shell.open_file(path)
        else:
            self.status.setText(f"Quick OS can't open \"{path.suffix}\" files yet.")

    def go_back(self):
        if self.history:
            self._go(self.history.pop(), remember=False)

    def go_up(self):
        if self.cwd != self.root:
            self._go(self.cwd.parent)

    def new_folder(self):
        def done(text):
            name, error = check_name(text)
            if error:
                return error
            target = self.cwd / name
            if target.exists():
                return f"\"{name}\" already exists."
            try:
                target.mkdir()
            except OSError:
                return "Couldn't create that folder."
            bus().files_changed.emit()
            return None
        self.prompt.ask("Folder name:", done, default_text="New Folder", ok_text="Create")

    def new_note(self):
        def done(text):
            name, error = check_name(text)
            if error:
                return error
            if not Path(name).suffix:
                name += ".txt"
            target = self.cwd / name
            if target.exists():
                return f"\"{name}\" already exists."
            try:
                target.write_text("", encoding="utf-8")
            except OSError:
                return "Couldn't create that note."
            bus().files_changed.emit()
            self.shell.open_file(target)
            return None
        self.prompt.ask("Note name:", done,
                        default_text=storage.unique_path(self.cwd / "New Note.txt").name,
                        ok_text="Create")

    def rename_selected(self):
        path = self._selected_path()
        if path is None:
            return

        def done(text):
            name, error = check_name(text)
            if error:
                return error
            target = path.with_name(name)
            if target == path:
                return None
            if target.exists() and target.name.lower() != path.name.lower():
                return f"\"{name}\" already exists."
            try:
                path.rename(target)
            except OSError:
                return "Couldn't rename. Is the file open somewhere else?"
            self.shell.file_renamed(path, target)
            bus().files_changed.emit()
            return None
        self.prompt.ask("Rename to:", done, default_text=path.name, ok_text="Rename")

    def delete_selected(self):
        path = self._selected_path()
        if path is None:
            return

        def done(_text):
            try:
                if path.is_dir():
                    shutil.rmtree(path)
                else:
                    path.unlink()
            except OSError:
                return "Couldn't delete it. Is it open somewhere else?"
            bus().files_changed.emit()
            return None
        kind = "folder and everything in it" if path.is_dir() else "file"
        self.prompt.ask(f"Delete the {kind} \"{path.name}\"? This can't be undone.", done,
                        ok_text="Delete", danger=True)

    def _context_menu(self, pos):
        item = self.list.itemAt(pos)
        menu = QMenu(self)
        if item is not None:
            self.list.setCurrentItem(item)
            menu.addAction("Open", lambda: self.open_item(item))
            menu.addAction("Rename", self.rename_selected)
            menu.addAction("Delete", self.delete_selected)
        else:
            menu.addAction("New Folder", self.new_folder)
            menu.addAction("New Note", self.new_note)
            menu.addSeparator()
            menu.addAction("Refresh", self.refresh)
        menu.exec(self.list.viewport().mapToGlobal(pos))

    def session_state(self):
        return {"folder": storage.to_rel(self.cwd)}
