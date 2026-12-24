import re
from pathlib import Path

from PySide6.QtCore import Qt, QSettings, QTimer
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QHBoxLayout, QLabel, QMessageBox,
    QPlainTextEdit, QPushButton, QSlider, QSpinBox, QVBoxLayout, QWidget,
)

from Card import Card


class ReloReader(QWidget):
    def __init__(self, settings: QSettings, events, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.events = events
        self.reader_words = []
        self.reader_index = 0
        self.reader_playing = False
        self.reader_timer = QTimer(self)
        self.reader_timer.timeout.connect(self.advance)
        self.build_ui()
        self.load_text()

    def build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(10)
        layout.addWidget(QLabel("Reading engine"))
        subtitle = QLabel("One word at a time. Pause anywhere.")
        subtitle.setObjectName("muted")
        layout.addWidget(subtitle)

        display = Card()
        display_layout = QVBoxLayout(display)
        display_layout.setContentsMargins(18, 20, 18, 20)
        self.reader_word = QLabel("welcome")
        self.reader_word.setObjectName("readerWord")
        self.reader_word.setAlignment(Qt.AlignCenter)
        self.reader_word.setMinimumHeight(150)
        display_layout.addWidget(self.reader_word)
        layout.addWidget(display)

        controls = Card()
        controls_layout = QVBoxLayout(controls)
        controls_layout.setContentsMargins(14, 12, 14, 14)
        wpm_row = QHBoxLayout()
        wpm_row.addWidget(QLabel("Pace"))
        self.reader_wpm = QSpinBox()
        self.reader_wpm.setRange(100, 1000)
        self.reader_wpm.setValue(int(self.settings.value("reader/wpm", 300)))
        self.reader_wpm.setSuffix(" WPM")
        self.reader_wpm.setFixedWidth(110)
        wpm_row.addStretch()
        wpm_row.addWidget(self.reader_wpm)
        controls_layout.addLayout(wpm_row)

        self.reader_speed = QSlider(Qt.Horizontal)
        self.reader_speed.setRange(100, 1000)
        self.reader_speed.setValue(self.reader_wpm.value())
        self.reader_speed.valueChanged.connect(self.reader_wpm.setValue)
        self.reader_wpm.valueChanged.connect(self.reader_speed.setValue)
        self.reader_wpm.valueChanged.connect(self.update_wpm)
        controls_layout.addWidget(self.reader_speed)

        buttons = QHBoxLayout()
        back = QPushButton("◀")
        back.setObjectName("roundButton")
        back.clicked.connect(lambda: self.move(-1))
        self.reader_play_button = QPushButton("Play")
        self.reader_play_button.setObjectName("primaryButton")
        self.reader_play_button.clicked.connect(self.toggle)
        forward = QPushButton("▶")
        forward.setObjectName("roundButton")
        forward.clicked.connect(lambda: self.move(1))
        buttons.addWidget(back)
        buttons.addWidget(self.reader_play_button, 1)
        buttons.addWidget(forward)
        controls_layout.addLayout(buttons)
        layout.addWidget(controls)

        text_card = Card()
        text_layout = QVBoxLayout(text_card)
        text_layout.setContentsMargins(14, 12, 14, 12)
        text_layout.addWidget(QLabel("Reading text"))
        self.reader_text = QPlainTextEdit()
        self.reader_text.setPlaceholderText("Paste or import text...")
        self.reader_text.setMaximumHeight(90)
        self.reader_text.setPlainText(str(self.settings.value("reader/text", "")))
        text_layout.addWidget(self.reader_text)
        actions = QHBoxLayout()
        clipboard = QPushButton("Clipboard")
        clipboard.clicked.connect(self.load_clipboard)
        import_file = QPushButton("Import")
        import_file.clicked.connect(self.import_file)
        save = QPushButton("Save position")
        save.clicked.connect(self.save_position)
        actions.addWidget(clipboard)
        actions.addWidget(import_file)
        actions.addStretch()
        actions.addWidget(save)
        text_layout.addLayout(actions)
        layout.addWidget(text_card)
        layout.addStretch()

    def load_text(self, text=None):
        if text is None:
            text = self.reader_text.toPlainText()
        self.reader_words = re.findall(r"\S+", text)
        if not self.reader_words:
            self.reader_word.setText("ready")
            self.reader_index = 0
            return
        self.reader_index = min(int(self.settings.value("reader/index", 0)), len(self.reader_words) - 1)
        self.reader_word.setText(self.reader_words[self.reader_index])
        self.settings.setValue("reader/text", text)

    def toggle(self):
        if self.reader_playing:
            self.reader_timer.stop()
            self.reader_playing = False
            self.reader_play_button.setText("Play")
            self.save_position()
            return
        if not self.reader_words:
            self.load_text()
        if not self.reader_words:
            QMessageBox.information(self, "Reading engine", "Add text or import a document first.")
            return
        self.reader_playing = True
        self.reader_play_button.setText("Pause")
        self.update_wpm(self.reader_wpm.value())

    def advance(self):
        if self.reader_index >= len(self.reader_words):
            self.reader_timer.stop()
            self.reader_playing = False
            self.reader_play_button.setText("Play")
            self.save_position()
            return
        self.reader_word.setText(self.reader_words[self.reader_index])
        self.reader_index += 1
        self.settings.setValue("reader/index", min(self.reader_index, len(self.reader_words) - 1))

    def move(self, delta):
        if not self.reader_words:
            self.load_text()
        if not self.reader_words:
            return
        self.reader_index = max(0, min(len(self.reader_words) - 1, self.reader_index + delta))
        self.reader_word.setText(self.reader_words[self.reader_index])
        self.settings.setValue("reader/index", self.reader_index)

    def update_wpm(self, wpm):
        wpm = max(100, int(wpm))
        self.settings.setValue("reader/wpm", wpm)
        if self.reader_playing:
            self.reader_timer.start(int(60000 / wpm))

    def save_position(self):
        self.settings.setValue("reader/text", self.reader_text.toPlainText())
        self.settings.setValue("reader/index", self.reader_index)
        self.events.publish("reader.position_saved", self.reader_index)

    def load_clipboard(self):
        text = QApplication.clipboard().text().strip()
        if not text:
            QMessageBox.information(self, "Reading engine", "The clipboard is empty.")
            return
        self.reader_text.setPlainText(text)
        self.reader_index = 0
        self.load_text(text)

    def import_file(self):
        file_name, _ = QFileDialog.getOpenFileName(
            self, "Import text", "",
            "Text documents (*.txt *.md *.csv *.log);;All files (*.*)",
        )
        if not file_name:
            return
        try:
            text = Path(file_name).read_text(encoding="utf-8", errors="replace")
        except OSError as error:
            QMessageBox.warning(self, "Import failed", str(error))
            return
        self.reader_text.setPlainText(text)
        self.reader_index = 0
        self.load_text(text)
