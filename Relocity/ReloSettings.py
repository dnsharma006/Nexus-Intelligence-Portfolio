from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QSlider, QSpinBox, QVBoxLayout, QWidget,
)
from Card import Card


class ReloSettings(QWidget):
    def __init__(self, settings, events, hud, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.events = events
        self.hud = hud
        self.build_ui()

    def build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(10)
        layout.addWidget(QLabel("Preferences"))

        profile_card = Card()
        profile_layout = QVBoxLayout(profile_card)
        profile_layout.setContentsMargins(14, 14, 14, 14)
        profile_layout.addWidget(QLabel("HUD PROFILE"))
        configuration = QComboBox()
        configuration.addItems(("Relo Orb", "Relo Edge", "Relo Rail", "Relo Capsule"))
        configuration.setCurrentText(str(self.settings.value("hud/configuration", "Relo Orb")))
        configuration.currentTextChanged.connect(self.hud.change_configuration)
        row = QHBoxLayout()
        row.addWidget(QLabel("Configuration"))
        row.addStretch()
        row.addWidget(configuration)
        profile_layout.addLayout(row)

        profile = QComboBox()
        profile.addItems(("Reading", "Writing", "Research"))
        profile.setCurrentText(str(self.settings.value("hud/profile", "Reading")))
        profile.currentTextChanged.connect(lambda value: self.settings.setValue("hud/profile", value))
        row = QHBoxLayout()
        row.addWidget(QLabel("Profile"))
        row.addStretch()
        row.addWidget(profile)
        profile_layout.addLayout(row)
        layout.addWidget(profile_card)

        appearance = Card()
        appearance_layout = QVBoxLayout(appearance)
        appearance_layout.setContentsMargins(14, 14, 14, 14)
        appearance_layout.addWidget(QLabel("APPEARANCE"))
        radius_row = QHBoxLayout()
        radius_row.addWidget(QLabel("Corner radius"))
        radius_row.addStretch()
        radius = QSpinBox()
        radius.setRange(8, 40)
        radius.setValue(int(self.settings.value("hud/radius", 24)))
        radius.setSuffix(" px")
        radius.valueChanged.connect(self.hud.change_radius)
        radius_row.addWidget(radius)
        appearance_layout.addLayout(radius_row)

        opacity_row = QHBoxLayout()
        opacity_row.addWidget(QLabel("Opacity"))
        opacity = QSlider(Qt.Horizontal)
        opacity.setRange(50, 100)
        opacity.setValue(int(self.settings.value("hud/opacity", 96)))
        opacity.valueChanged.connect(self.hud.change_opacity)
        opacity_row.addWidget(opacity)
        appearance_layout.addLayout(opacity_row)
        layout.addWidget(appearance)

        privacy = Card()
        privacy_layout = QVBoxLayout(privacy)
        privacy_layout.setContentsMargins(14, 14, 14, 14)
        privacy_layout.addWidget(QLabel("OBSERVATION"))
        mode = QComboBox()
        mode.addItems(("Off", "Manual", "Selective", "Ambient"))
        mode.setCurrentText(str(self.settings.value("privacy/observation", "Off")))
        mode.currentTextChanged.connect(self.change_observation)
        privacy_layout.addWidget(mode)
        privacy_layout.addWidget(QLabel("Captured content is not retained unless you save it."))
        layout.addWidget(privacy)
        layout.addStretch()

    def change_observation(self, mode):
        self.settings.setValue("privacy/observation", mode)
        if mode == "Off":
            self.events.publish("observation.disabled", None)
        else:
            self.events.publish("observation.mode_changed", mode)
