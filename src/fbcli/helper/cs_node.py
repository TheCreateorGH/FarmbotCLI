"""
Helper for CeleryScript Nodes
"""


def coordinate(x: float, y: float, z: float) -> dict:
    """Build a CeleryScript coordinate node."""
    return {"kind": "coordinate", "args": {"x": x, "y": y, "z": z}}


def node(kind: str, **args) -> dict:
    """Build a generic CeleryScript node."""
    return {"kind": kind, "args": args}
