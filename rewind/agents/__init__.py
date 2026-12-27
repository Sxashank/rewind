from .clerk import Clerk
from .model import Model

STAND_IN = Clerk.name


def by_name(name):
    return Clerk() if name == STAND_IN else Model(name or "llama3:latest")


__all__ = ["Clerk", "Model", "STAND_IN", "by_name"]
