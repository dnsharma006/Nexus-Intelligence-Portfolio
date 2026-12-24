from PySide6.QtCore import Qt
from PySide6.QtWidgets import QPushButton


class IconButton(QPushButton):
    def __init__(self, text: str, tooltip: str = "", parent=None):
        super().__init__(text, parent)
        self.setObjectName("iconButton")
        self.setFixedSize(34, 34)
        self.setCursor(Qt.PointingHandCursor)
        if tooltip:
            self.setToolTip(tooltip)
