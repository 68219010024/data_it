"""streamlit จำลอง (stub) สำหรับทดสอบโค้ดหน้าเว็บในเครื่องที่ไม่มี streamlit
ทุกคำสั่งรับอาร์กิวเมนต์อะไรก็ได้ วิดเจ็ตคืนค่าเริ่มต้น และบันทึกข้อผิดพลาดที่ safe_section จับไว้
ใช้โดย tests/smoke_pages.py เท่านั้น (เครื่องที่มี streamlit จริงให้ใช้ tests/test_app.py)"""
import sys
import types

ERRORS, CALLS = [], []


class _SS(dict):
    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError as e:
            raise AttributeError(k) from e

    def __setattr__(self, k, v):
        self[k] = v


session_state = _SS()


class StopException(Exception):
    pass


class _Ctx:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def __getattr__(self, name):
        return globals().get(name) or _any(name)

    def __call__(self, *a, **k):
        return self


def _any(name):
    def f(*a, **k):
        CALLS.append(name)
        return _Ctx()
    return f


def _keep(key, v):
    if key is not None:
        session_state[key] = v
    return v


def _cur(key, default):
    return session_state[key] if key is not None and key in session_state else default


def columns(spec, **k):
    n = spec if isinstance(spec, int) else len(spec)
    return [_Ctx() for _ in range(n)]


def tabs(labels, **k):
    assert all(isinstance(x, str) and x for x in labels), "ชื่อแท็บต้องเป็นข้อความ"
    return [_Ctx() for _ in labels]


def slider(label, min_value=None, max_value=None, value=None, step=None, key=None, **k):
    v = _cur(key, value if value is not None else min_value)
    if isinstance(v, (int, float)) and min_value is not None and max_value is not None:
        assert min_value <= v <= max_value, f"ค่าเริ่มต้นของ slider '{label}' อยู่นอกช่วง"
    return _keep(key, v)


select_slider = slider


def selectbox(label, options, index=0, key=None, format_func=str, **k):
    options = list(options)
    for o in options:
        format_func(o)
    v = _cur(key, options[index] if options and index is not None else None)
    return _keep(key, v)


radio = selectbox


def multiselect(label, options, default=None, key=None, format_func=str, **k):
    return _keep(key, _cur(key, list(default or [])))


def pills(label, options, default=None, key=None, selection_mode="single", **k):
    return _keep(key, _cur(key, default))


segmented_control = pills


def toggle(label, value=False, key=None, **k):
    return _keep(key, _cur(key, value))


checkbox = toggle


def number_input(label, min_value=None, max_value=None, value=None, step=None, key=None, **k):
    return _keep(key, _cur(key, value if value is not None else (min_value or 0)))


def text_input(label, value="", key=None, **k):
    return _keep(key, _cur(key, value))


SUBMIT = {"v": False}
secrets = {}


def form_submit_button(*a, **k):
    return SUBMIT["v"]


def checkbox(label, value=False, key=None, **k):
    return _keep(key, _cur(key, value))


def rerun():
    CALLS.append("rerun")


def button(*a, on_click=None, **k):
    return False


def download_button(label, data=None, file_name=None, mime=None, **k):
    assert data is not None and len(data) > 0, f"ไฟล์ดาวน์โหลด '{label}' ว่าง"
    CALLS.append(("download", file_name, len(data)))
    return False


def data_editor(data, **k):
    return data


def code(body, *a, **k):
    if "Traceback" in str(body):
        ERRORS.append(str(body))


def stop():
    raise StopException()


def error(msg, *a, **k):
    ERRORS.append("st.error: " + str(msg))


def cache_resource(func=None, **k):
    def deco(fn):
        memo = {}

        def w(*a, **kw):
            key = (a, tuple(sorted(kw.items())))
            if key not in memo:
                memo[key] = fn(*a, **kw)
            return memo[key]
        w.clear = memo.clear
        return w
    return deco if func is None else deco(func)


cache_data = cache_resource


def plotly_chart(fig, **k):
    CALLS.append("plotly_chart")


def __getattr__(name):
    return _any(name)


class _Page:
    def __init__(self, path, title="", default=False, **k):
        self.path, self.title = path, title


def Page(*a, **k):
    return _Page(*a, **k)


def navigation(*a, **k):
    return _Ctx()


sys.modules.setdefault("streamlit.runtime", types.ModuleType("streamlit.runtime"))
