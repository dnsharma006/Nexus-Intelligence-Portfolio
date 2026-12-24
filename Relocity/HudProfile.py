from dataclasses import dataclass


@dataclass
class HudProfile:
    name: str
    mode: str
    opacity: float = 0.96
    corner_radius: int = 24
