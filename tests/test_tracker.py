"""Boşta kalma süresinin son uygulamaya yazılmaması."""
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Windows'a özgü modüller ve pynput olmadan da içe aktarılabilsin
for name in ("win32process", "win32gui", "psutil"):
    if name not in sys.modules:
        try:
            __import__(name)
        except ImportError:
            sys.modules[name] = types.ModuleType(name)
if "pynput" not in sys.modules:
    try:
        import pynput  # noqa: F401
    except Exception:
        pynput = types.ModuleType("pynput")
        pynput.mouse = types.ModuleType("pynput.mouse")
        pynput.keyboard = types.ModuleType("pynput.keyboard")
        sys.modules.update({"pynput": pynput, "pynput.mouse": pynput.mouse, "pynput.keyboard": pynput.keyboard})

from kognita import tracker  # noqa: E402


class FakeClock:
    def __init__(self, t):
        self.t = t

    def time(self):
        return self.t


def make(monkeypatch, now):
    clock = FakeClock(now)
    monkeypatch.setattr(tracker.time, "time", clock.time)
    t = tracker.ActivityTracker({"idle_threshold_seconds": 180}, stop_event=None)
    return t, clock


def test_going_idle_ends_the_app_session_at_the_last_input(monkeypatch):
    t, clock = make(monkeypatch, 1000.0)
    t.last_activity_time = 1060.0      # son tuş/fare 1060'ta
    clock.t = 1243.0                   # eşik dolup boşta anlaşıldığında
    end = t._session_end("idle", "code.exe", session_start_time=1000.0)
    assert end == 1060.0               # 60 sn kullanım, 183 sn değil


def test_other_switches_end_now(monkeypatch):
    t, clock = make(monkeypatch, 500.0)
    t.last_activity_time = 490.0
    assert t._session_end("chrome.exe", "code.exe", 400.0) == 500.0
    assert t._session_end("code.exe", "idle", 400.0) == 500.0


def test_end_never_goes_before_the_session_start(monkeypatch):
    t, clock = make(monkeypatch, 2000.0)
    t.last_activity_time = 100.0       # oturum başladıktan sonra hiç hareket yok
    assert t._session_end("idle", "code.exe", 1900.0) == 1900.0


def test_loop_logs_active_time_without_the_idle_wait(monkeypatch):
    """Tam döngü: 60 sn kullanım, sonra hareketsizlik; kayıtlar doğru bölünür."""
    clock = FakeClock(0.0)
    monkeypatch.setattr(tracker.time, "time", clock.time)
    logs = []
    monkeypatch.setattr(tracker.database, "add_usage_log", lambda *a: logs.append(a))

    class Stop:
        def __init__(self):
            self.ticks = 0

        def is_set(self):
            return self.ticks >= 100

        def wait(self, seconds):
            self.ticks += 1
            clock.t += seconds

    t = tracker.ActivityTracker({"idle_threshold_seconds": 180}, Stop())
    monkeypatch.setattr(t, "_start_listeners", lambda: None)

    def active_window():
        if clock.t - t.last_activity_time > t.idle_threshold_seconds:
            return "idle", "Kullanıcı Boşta"
        return "code.exe", "main.py"

    monkeypatch.setattr(t, "_get_active_process_info", active_window)
    t.last_activity_time = 0.0
    # kullanıcı ilk 60 saniye boyunca aktif
    orig_wait = t.stop_event.wait

    def wait(seconds):
        orig_wait(seconds)
        if clock.t <= 60:
            t.last_activity_time = clock.t

    t.stop_event.wait = wait
    t.start_tracking()

    code = [row for row in logs if row[0] == "code.exe"]
    idle = [row for row in logs if row[0] == "idle"]
    assert code and code[0][4] == 60
    assert idle and idle[0][2] == 60.0          # boşta kaydı son hareketten başlar
