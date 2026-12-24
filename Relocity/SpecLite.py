import re
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QInputDialog, QMessageBox,
    QPlainTextEdit, QPushButton, QVBoxLayout, QWidget,
)
from Card import Card


class SpecLite(QWidget):
    def __init__(self, archive, reader, show_page, refresh_archive, parent=None):
        super().__init__(parent)
        self.archive = archive
        self.reader = reader
        self.show_page = show_page
        self.refresh_archive = refresh_archive
        self.build_ui()

    def build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(10)
        layout.addWidget(QLabel("Spec-Lite"))
        subtitle = QLabel("Deliberate assistance for selected text.")
        subtitle.setObjectName("muted")
        layout.addWidget(subtitle)

        card = Card()
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 14, 14, 14)
        self.selection = QPlainTextEdit()
        self.selection.setObjectName("selectionBox")
        self.selection.setPlaceholderText("Select or paste text to examine...")
        self.selection.setMinimumHeight(150)
        card_layout.addWidget(self.selection)
        card_layout.addWidget(QLabel("ACTIONS"))

        grid = QHBoxLayout()
        for label in ("Explain", "Summarize", "Define", "Save"):
            button = QPushButton(label)
            button.clicked.connect(lambda checked=False, l=label: self.run_action(l))
            grid.addWidget(button)
        card_layout.addLayout(grid)

        transfer = QHBoxLayout()
        clipboard = QPushButton("Use clipboard")
        clipboard.clicked.connect(self.load_clipboard)
        reader = QPushButton("Send to Reader")
        reader.clicked.connect(self.send_to_reader)
        transfer.addWidget(clipboard)
        transfer.addWidget(reader)
        card_layout.addLayout(transfer)
        layout.addWidget(card)

        insight = Card()
        insight_layout = QVBoxLayout(insight)
        insight_layout.setContentsMargins(14, 14, 14, 14)
        insight_layout.addWidget(QLabel("CONTEXTUAL ACTIONS"))
        self.result = QLabel("Results will appear here without interrupting your work.")
        self.result.setObjectName("muted")
        self.result.setWordWrap(True)
        insight_layout.addWidget(self.result)
        layout.addWidget(insight)
        layout.addStretch()

    def load_clipboard(self):
        text = QApplication.clipboard().text().strip()
        if not text:
            QMessageBox.information(self, "Spec-Lite", "The clipboard is empty.")
            return
        self.selection.setPlainText(text)

    def send_to_reader(self):
        text = self.selection.toPlainText().strip()
        if not text:
            QMessageBox.information(self, "Spec-Lite", "Select or paste text first.")
            return
        self.reader.reader_text.setPlainText(text)
        self.reader.reader_index = 0
        self.reader.load_text(text)
        self.show_page("reader")

    def run_action(self, action):
        text = self.selection.toPlainText().strip()
        if not text:
            QMessageBox.information(self, "Spec-Lite", "Select or paste text first.")
            return
        if action == "Save":
            title, ok = QInputDialog.getText(self, "Save to Relo Archive", "Title:")
            if not ok:
                return
            try:
                self.archive.add_item(title, text, "passage", "Saved passages", "spec-lite")
                self.refresh_archive()
                self.result.setText("Saved to Relo Archive.")
            except ValueError as error:
                QMessageBox.warning(self, "Archive", str(error))
            return
        if action == "Summarize":
            sentences = re.split(r"(?<=[.!?])\s+", text)
            count = max(1, min(3, len(sentences)))
            result = " ".join(sentences[:count])
            if len(sentences) > count:
                result += " ..."
        elif action == "Define":
            words = re.findall(r"[A-Za-z][A-Za-z'-]*", text)
            unique = list(dict.fromkeys(word.lower() for word in words))
            sample = ", ".join(unique[:8])
            result = f"Local definition lookup is not connected yet. Key terms: {sample or 'none'}."
        else:
            sentences = re.split(r"(?<=[.!?])\s+", text)
            subject = sentences[0][:180] if sentences else text[:180]
            result = (
                f"This passage is primarily communicating: {subject} "
                "Read it in context, identify the main claim, and verify unfamiliar terms."
            )
        self.result.setText(result)
