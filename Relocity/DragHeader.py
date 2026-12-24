from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame


class DragHeader(QFrame):
    def __init__(self, window, parent=None):
        super().__init__(parent)
        self.window = window
        self.drag_position = None
        self.setFixedHeight(54)
        self.setObjectName("dragHeader")

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag_position = event.globalPosition().toPoint() - self.window.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.drag_position is not None and event.buttons() == Qt.LeftButton:
            self.window.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.drag_position = None
