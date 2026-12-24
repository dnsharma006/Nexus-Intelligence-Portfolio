from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)
from Card import Card
from IconButton import IconButton


class ReloOrb(QWidget):
    def __init__(self, show_page, parent=None):
        super().__init__(parent)
        self.show_page = show_page
        self.build_ui()

    def build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(10)
        hero = Card()
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(18, 18, 18, 18)
        hero_layout.setSpacing(10)
        orb_row = QHBoxLayout()
        orb = QLabel("R")
        orb.setObjectName("heroOrb")
        orb.setFixedSize(88, 88)
        orb.setAlignment(Qt.AlignCenter)
        orb_row.addWidget(orb)
        orb_row.addSpacing(12)
        context = QVBoxLayout()
        title = QLabel("Ready")
        title.setObjectName("heroTitle")
        subtitle = QLabel("Relo Orb is quiet and available.")
        subtitle.setObjectName("muted")
        subtitle.setWordWrap(True)
        context.addWidget(title)
        context.addWidget(subtitle)
        orb_row.addLayout(context, 1)
        hero_layout.addLayout(orb_row)
        action_row = QHBoxLayout()
        reader = QPushButton("Open Reader")
        reader.setObjectName("primaryButton")
        reader.clicked.connect(lambda: self.show_page("reader"))
        spec = QPushButton("Select text")
        spec.clicked.connect(lambda: self.show_page("spec"))
        action_row.addWidget(reader)
        action_row.addWidget(spec)
        hero_layout.addLayout(action_row)
        layout.addWidget(hero)

        section = QLabel("QUICK ACTIONS")
        section.setObjectName("sectionTitle")
        layout.addWidget(section)
        for title, detail, destination in (
            ("Transfer clipboard", "Send selected text to RELOCITY", "reader"),
            ("Create a note", "Capture a thought in Relo Archive", "archive"),
            ("Review settings", "Control appearance and observation", "settings"),
        ):
            card = Card()
            card_layout = QHBoxLayout(card)
            card_layout.setContentsMargins(14, 12, 12, 12)
            text = QVBoxLayout()
            name = QLabel(title)
            name.setObjectName("cardTitle")
            description = QLabel(detail)
            description.setObjectName("muted")
            text.addWidget(name)
            text.addWidget(description)
            card_layout.addLayout(text, 1)
            go = IconButton("›", title)
            go.clicked.connect(lambda checked=False, d=destination: self.show_page(d))
            card_layout.addWidget(go)
            layout.addWidget(card)
        layout.addStretch()
