import sys
from pathlib import Path

from PySide6.QtCore import Qt, QSettings, QSize, QPoint
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QMainWindow, QMenu,
    QPushButton, QSizeGrip, QStackedWidget, QSystemTrayIcon,
    QStyle, QVBoxLayout, QWidget,
)

from EventBus import EventBus
from ReloArchive import ReloArchive
from ReloReader import ReloReader
from SpecLite import SpecLite
from ReloArchivePage import ReloArchivePage
from ReloSettings import ReloSettings
from ReloOrb import ReloOrb
from DragHeader import DragHeader
from IconButton import IconButton


class ReloHUD(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings("RELOCITY", "RELO")
        self.events = EventBus()
        self.archive = ReloArchive(Path(__file__).resolve().parent)
        self.is_compact = False
        self.normal_size = QSize(460, 720)

        self.setWindowTitle("RELOCITY")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMinimumSize(390, 620)

        root = QWidget()
        root.setObjectName("appRoot")
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(8, 8, 8, 8)
        root_layout.setSpacing(0)

        header = DragHeader(self)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 8, 10, 8)
        mark = QLabel("R")
        mark.setObjectName("brandMark")
        mark.setFixedSize(36, 36)
        mark.setAlignment(Qt.AlignCenter)
        title_block = QVBoxLayout()
        brand = QLabel("RELOCITY")
        brand.setObjectName("brand")
        state = QLabel("Relo Orb  /  Quiet")
        state.setObjectName("statusText")
        title_block.addWidget(brand)
        title_block.addWidget(state)
        header_layout.addWidget(mark)
        header_layout.addSpacing(6)
        header_layout.addLayout(title_block)
        header_layout.addStretch()
        self.compact_button = IconButton("−", "Collapse HUD")
        self.compact_button.clicked.connect(self.toggle_compact)
        close_button = IconButton("×", "Close")
        close_button.clicked.connect(self.hide)
        header_layout.addWidget(self.compact_button)
        header_layout.addWidget(close_button)
        root_layout.addWidget(header)

        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(10, 8, 10, 10)
        body_layout.setSpacing(8)

        nav = QFrame()
        nav.setObjectName("navRail")
        nav_layout = QVBoxLayout(nav)
        nav_layout.setContentsMargins(6, 8, 6, 8)
        nav_layout.setSpacing(5)
        self.nav_buttons = {}
        for key, glyph, tooltip in (
            ("orb", "●", "Relo Orb"),
            ("reader", "R", "Reading engine"),
            ("spec", "S", "Spec-Lite"),
            ("archive", "A", "Relo Archive"),
            ("settings", "⚙", "Settings"),
        ):
            button = QPushButton(glyph)
            button.setObjectName("navButton")
            button.setFixedSize(42, 42)
            button.setToolTip(tooltip)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(lambda checked=False, k=key: self.show_page(k))
            nav_layout.addWidget(button)
            self.nav_buttons[key] = button
        nav_layout.addStretch()
        body_layout.addWidget(nav)

        self.pages = QStackedWidget()
        self.reader = ReloReader(self.settings, self.events)
        self.spec_lite = SpecLite(
            self.archive,
            self.reader,
            self.show_page,
            lambda: self.archive_page.refresh(),
        )
        self.archive_page = ReloArchivePage(
            self.archive,
            self.spec_lite,
            self.show_page,
        )
        self.settings_page = ReloSettings(self.settings, self.events, self)
        self.orb = ReloOrb(self.show_page)

        self.pages.addWidget(self.orb)
        self.pages.addWidget(self.reader)
        self.pages.addWidget(self.spec_lite)
        self.pages.addWidget(self.archive_page)
        self.pages.addWidget(self.settings_page)
        body_layout.addWidget(self.pages, 1)
        root_layout.addWidget(body, 1)

        grip_row = QHBoxLayout()
        grip_row.setContentsMargins(0, 0, 2, 2)
        grip_row.addStretch()
        grip_row.addWidget(QSizeGrip(self))
        root_layout.addLayout(grip_row)
        self.setCentralWidget(root)

        self.show_page("orb")
        self.restore_geometry()
        self.setup_tray()
        self.apply_styles()

    def show_page(self, key):
        page_map = {"orb": 0, "reader": 1, "spec": 2, "archive": 3, "settings": 4}
        self.pages.setCurrentIndex(page_map[key])
        for name, button in self.nav_buttons.items():
            button.setProperty("active", name == key)
            button.style().unpolish(button)
            button.style().polish(button)

    def setup_tray(self):
        self.tray = QSystemTrayIcon(self)
        self.tray.setIcon(QApplication.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon))
        menu = QMenu(self)
        show_action = QAction("Show RELOCITY", self)
        show_action.triggered.connect(self.showNormal)
        hide_action = QAction("Hide", self)
        hide_action.triggered.connect(self.hide)
        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(QApplication.instance().quit)
        menu.addAction(show_action)
        menu.addAction(hide_action)
        menu.addSeparator()
        menu.addAction(quit_action)
        self.tray.setContextMenu(menu)
        self.tray.setToolTip("RELOCITY")
        self.tray.show()

    def toggle_compact(self):
        if self.is_compact:
            self.resize(self.normal_size)
            self.compact_button.setText("−")
            self.compact_button.setToolTip("Collapse HUD")
            self.is_compact = False
        else:
            self.normal_size = self.size()
            self.resize(220, 54)
            self.compact_button.setText("+")
            self.compact_button.setToolTip("Expand HUD")
            self.is_compact = True

    def change_configuration(self, configuration):
        self.settings.setValue("hud/configuration", configuration)
        screen = QApplication.primaryScreen().availableGeometry()
        if configuration == "Relo Edge":
            self.resize(280, min(screen.height() - 32, 720))
            self.move(screen.right() - self.width() - 16, screen.top() + 16)
        elif configuration == "Relo Rail":
            self.resize(min(screen.width() - 32, 720), 170)
            self.move(screen.center().x() - self.width() // 2, screen.top() + 16)
        elif configuration == "Relo Capsule":
            self.resize(300, 180)
            self.move(screen.right() - self.width() - 16, screen.bottom() - self.height() - 16)
        else:
            self.resize(460, 720)
            self.move(screen.right() - self.width() - 32, screen.center().y() - self.height() // 2)

    def change_radius(self, radius):
        self.settings.setValue("hud/radius", radius)
        self.apply_styles()

    def change_opacity(self, opacity):
        self.settings.setValue("hud/opacity", opacity)
        self.setWindowOpacity(max(0.50, min(1.0, opacity / 100)))

    def restore_geometry(self):
        geometry = self.settings.value("geometry")
        if geometry:
            self.restoreGeometry(geometry)
        else:
            screen = QApplication.primaryScreen().availableGeometry()
            self.resize(460, 720)
            self.move(screen.right() - self.width() - 32,
                      screen.center().y() - self.height() // 2)
        opacity = int(self.settings.value("hud/opacity", 96))
        self.setWindowOpacity(max(0.50, min(1.0, opacity / 100)))

    def closeEvent(self, event):
        self.settings.setValue("geometry", self.saveGeometry())
        event.accept()

    def hideEvent(self, event):
        self.settings.setValue("geometry", self.saveGeometry())
        super().hideEvent(event)

    def apply_styles(self):
        radius = int(self.settings.value("hud/radius", 24))
        self.setStyleSheet(f"""
            * {{ font-family: "Segoe UI"; color: #EAF0F2; }}
            QWidget {{ background: transparent; }}
            #appRoot {{
                background: rgba(22,28,31,238);
                border: 1px solid rgba(255,255,255,20);
                border-radius: {radius}px;
            }}
            #dragHeader {{
                background: rgba(255,255,255,8);
                border-bottom: 1px solid rgba(255,255,255,10);
                border-top-left-radius: {radius}px;
                border-top-right-radius: {radius}px;
            }}
            #brandMark {{
                background: qradialgradient(cx:0.5,cy:0.35,radius:0.75,
                    stop:0 #EAFBFF,stop:0.28 #A9CFCB,stop:1 #5D7775);
                color: #173436; font-weight:700; font-size:17px; border-radius:18px;
            }}
            #brand {{ font-weight:700; font-size:13px; letter-spacing:2px; }}
            #statusText, #muted {{ color:#9DAAA9; font-size:11px; }}
            #navRail {{ background:rgba(255,255,255,7); border-radius:18px; }}
            QPushButton {{
                background:rgba(255,255,255,8);
                border:1px solid rgba(255,255,255,10);
                border-radius:12px; padding:9px 12px;
            }}
            QPushButton:hover {{ background:rgba(180,220,216,16); }}
            #iconButton {{ border-radius:17px; padding:0; font-size:18px; }}
            #navButton {{ border-radius:14px; padding:0; font-size:14px; font-weight:700; }}
            #navButton[active="true"] {{
                background:rgba(184,220,215,42); border-color:rgba(210,245,239,55);
            }}
            #primaryButton {{ background:#B8DCD7; color:#183133; border:none; font-weight:700; }}
            #card {{
                background:rgba(255,255,255,7);
                border:1px solid rgba(255,255,255,9); border-radius:18px;
            }}
            #heroOrb {{
                background:qradialgradient(cx:0.42,cy:0.32,radius:0.75,
                    stop:0 #F4FFFF,stop:0.32 #9CC2BE,stop:1 #384D4C);
                color:#213938; font-size:30px; font-weight:700;
                border:1px solid rgba(255,255,255,55); border-radius:44px;
            }}
            #heroTitle, #pageTitle {{ font-size:21px; font-weight:650; }}
            #pageTitle {{ font-size:19px; }}
            #cardTitle {{ font-size:12px; font-weight:650; }}
            #sectionTitle {{ color:#91A39F; font-size:10px; font-weight:700; letter-spacing:1.2px; }}
            #readerWord {{ color:#F5FFFF; font-size:44px; font-weight:550; letter-spacing:1px; }}
            QPlainTextEdit, QLineEdit, QSpinBox, QComboBox {{
                background:rgba(10,14,15,100);
                border:1px solid rgba(255,255,255,10);
                border-radius:10px; padding:8px;
            }}
            QListWidget {{ border:none; background:transparent; outline:none; }}
            QListWidget::item {{ padding:10px 6px; border-bottom:1px solid rgba(255,255,255,7); }}
            QListWidget::item:selected {{ background:rgba(184,220,215,20); border-radius:8px; }}
            QSlider::groove:horizontal {{
                height:4px; background:rgba(255,255,255,18); border-radius:2px;
            }}
            QSlider::handle:horizontal {{
                width:14px; height:14px; margin:-5px 0;
                background:#B8DCD7; border-radius:7px;
            }}
        """)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("RELOCITY")
    app.setOrganizationName("RELOCITY")
    window = ReloHUD()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
