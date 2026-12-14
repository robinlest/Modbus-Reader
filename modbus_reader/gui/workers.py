"""Hintergrund-Aufgaben, damit die Oberfläche beim Lesen nicht einfriert."""
from __future__ import annotations

import threading
import traceback

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal


class _Signals(QObject):
    done = Signal(object)
    error = Signal(str)
    progress = Signal(int, int, str)


class _Task(QRunnable):
    def __init__(self, fn, args, kwargs, with_progress: bool):
        super().__init__()
        self.fn, self.args, self.kwargs = fn, args, kwargs
        self.signals = _Signals()
        if with_progress:
            self.kwargs["progress"] = self.signals.progress.emit

    def run(self):
        try:
            result = self.fn(*self.args, **self.kwargs)
        except Exception as e:  # noqa: BLE001
            msg = str(e) or e.__class__.__name__
            if not getattr(e, "__module__", "").startswith("modbus_reader"):
                traceback.print_exc()
            self.signals.error.emit(msg)
        else:
            self.signals.done.emit(result)
        finally:
            _active.discard(self)


_active: set[_Task] = set()


def run_task(fn, *args, on_done=None, on_error=None, on_progress=None, **kwargs) -> _Task:
    """Führt ``fn`` im Hintergrund aus. Die Rückmeldungen kommen im GUI-Thread an,
    weil das Signal-Objekt im GUI-Thread erzeugt wird."""
    task = _Task(fn, args, kwargs, with_progress=on_progress is not None)
    task.setAutoDelete(False)
    sig = task.signals
    if on_done:
        sig.done.connect(on_done)
    if on_error:
        sig.error.connect(on_error)
    if on_progress:
        sig.progress.connect(on_progress)
    _active.add(task)
    QThreadPool.globalInstance().start(task)
    return task


def new_cancel() -> threading.Event:
    return threading.Event()
