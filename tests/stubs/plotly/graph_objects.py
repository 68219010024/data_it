import math


class _T(dict):
    def __init__(self, *a, **k):
        super().__init__(**k)
        x, y = k.get("x"), k.get("y")
        if "z" not in k and x is not None and y is not None and not isinstance(x, (str, int, float)) and not isinstance(y, (str, int, float)):
            assert len(list(x)) == len(list(y)), f"ข้อมูลกราฟยาวไม่เท่ากัน x={len(list(x))} y={len(list(y))}"


class Figure:
    def __init__(self, data=None, **k):
        self.data = data if isinstance(data, list) else ([data] if data is not None else [])

    def __getattr__(self, name):
        def f(*a, **k):
            if name.startswith("add_") and name not in ("add_hline", "add_vline", "add_annotation", "add_shape", "add_hrect", "add_vrect"):
                _T(**k)
            return self
        return f


def __getattr__(name):
    return _T
