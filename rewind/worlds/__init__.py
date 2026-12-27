from .base import World
from .desk import Desk
from .diary import Diary

WORLDS = {w.name: w for w in (Desk, Diary)}
__all__ = ["WORLDS", "World", "Desk", "Diary"]
