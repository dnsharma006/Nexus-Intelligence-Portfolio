from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMessageBox, QPushButton,
    QSplitter, QVBoxLayout, QWidget,
)
from Card import Card


class ReloArchivePage(QWidget):
    def __init__(self, archive, spec_lite, show_page, parent=None):
        super().__init__(parent)
        self.archive = archive
        self.spec_lite = spec_lite
        self.show_page = show_page
        self.build_ui()
        self.refresh()

    def build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(10)

        title_row = QHBoxLayout()
        title = QLabel("Relo Archive")
        title.setObjectName("pageTitle")
        title_row.addWidget(title)
        title_row.addStretch()
        add = QPushButton("+")
        add.setObjectName("roundButton")
        add.setFixedSize(38, 38)
        add.clicked.connect(self.add_note)
        title_row.addWidget(add)
        import_item = QPushButton("Import")
        import_item.clicked.connect(self.import_file)
        title_row.addWidget(import_item)
        layout.addLayout(title_row)

        self.search_field = QLineEdit()
        self.search_field.setPlaceholderText("Search passages, notes, and files")
        self.search_field.setObjectName("searchField")
        self.search_field.textChanged.connect(self.search)
        layout.addWidget(self.search_field)

        content = QSplitter(Qt.Vertical)
        content.setChildrenCollapsible(False)
        collections = Card()
        collections_layout = QVBoxLayout(collections)
        collections_layout.setContentsMargins(12, 12, 12, 12)
        collections_layout.addWidget(QLabel("COLLECTIONS"))
        self.collections_list = QListWidget()
        self.collections_list.itemClicked.connect(self.filter_collection)
        collections_layout.addWidget(self.collections_list)
        content.addWidget(collections)

        recent = Card()
        recent_layout = QVBoxLayout(recent)
        recent_layout.setContentsMargins(12, 12, 12, 12)
        recent_layout.addWidget(QLabel("RECENT"))
        self.recent_list = QListWidget()
        self.recent_list.itemDoubleClicked.connect(self.open_item)
        self.recent_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.recent_list.customContextMenuRequested.connect(self.delete_item_at)
        recent_layout.addWidget(self.recent_list)
        content.addWidget(recent)
        layout.addWidget(content)

    def refresh(self, items=None):
        if items is None:
            items = self.archive.list_items(limit=100)
        self.recent_list.clear()
        for item in items:
            row = QListWidgetItem(f"{item.title}  ·  {item.item_type}")
            row.setData(Qt.UserRole, item.id)
            row.setToolTip(item.content[:500])
            self.recent_list.addItem(row)
        self.collections_list.clear()
        for collection in self.archive.list_collections():
            count = len(self.archive.list_items(collection=collection, limit=1000))
            row = QListWidgetItem(f"{collection}  ·  {count}")
            row.setData(Qt.UserRole, collection)
            self.collections_list.addItem(row)

    def search(self, text):
        self.refresh(self.archive.search(text) if text.strip() else None)

    def filter_collection(self, item):
        collection = item.data(Qt.UserRole)
        self.refresh(self.archive.list_items(collection=collection, limit=100))

    def add_note(self):
        title, title_ok = QInputDialog.getText(self, "New archive note", "Title:")
        if not title_ok:
            return
        content, content_ok = QInputDialog.getMultiLineText(self, "New archive note", "Note:")
        if not content_ok:
            return
        try:
            self.archive.add_item(title, content)
            self.refresh()
        except ValueError as error:
            QMessageBox.warning(self, "Archive", str(error))

    def import_file(self):
        file_name, _ = QFileDialog.getOpenFileName(
            self, "Add file to Relo Archive", "",
            "Text documents (*.txt *.md *.csv *.json *.log);;All files (*.*)",
        )
        if not file_name:
            return
        try:
            self.archive.add_file(file_name)
            self.refresh()
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Archive import failed", str(error))

    def open_item(self, row):
        item_id = row.data(Qt.UserRole)
        item = next((entry for entry in self.archive.list_items(limit=1000) if entry.id == item_id), None)
        if item is None:
            return
        self.spec_lite.selection.setPlainText(item.content)
        self.spec_lite.result.setText(f"{item.title}\n\n{item.content[:500]}")
        self.show_page("spec")

    def delete_item_at(self, position):
        row = self.recent_list.itemAt(position)
        if row is None:
            return
        answer = QMessageBox.question(
            self, "Delete archive item", "Delete this saved item?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            self.archive.delete_item(row.data(Qt.UserRole))
            self.refresh()
