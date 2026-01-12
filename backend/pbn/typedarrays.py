from __future__ import annotations

import numpy as np


class BooleanArray2D:
    """A minimal port of src/structs/typedarrays BooleanArray2D.
    Stores (width,height) but numpy stores (height,width).
    """
    def __init__(self, width: int, height: int):
        self.width = int(width)
        self.height = int(height)
        self._a = np.zeros((self.height, self.width), dtype=np.bool_)

    def get(self, x: int, y: int) -> bool:
        return bool(self._a[int(y), int(x)])

    def set(self, x: int, y: int, v: bool):
        self._a[int(y), int(x)] = bool(v)

    def array(self):
        return self._a
