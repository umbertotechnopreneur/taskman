"""Send only allowlisted widget failure metadata to a configured Sentry project."""
import datetime
import http.client
import json
import os
import re
import sys
import threading
import uuid

try:
    from _taskman_sentry_config import DEFAULT_DSN
except ModuleNotFoundError as error:
    if error.name != "_taskman_sentry_config":
        raise
    DEFAULT_DSN = None
DSN = re.compile(r"https://([a-f0-9]{32})@(o[0-9]+\.ingest(?:\.[a-z]+)?\.sentry\.io)/([0-9]+)", re.IGNORECASE)


def _windows_credential():
    if os.name != "nt":
        return ""
    import ctypes
    from ctypes import wintypes

    class Credential(ctypes.Structure):
        _fields_ = [
            ("flags", wintypes.DWORD), ("type", wintypes.DWORD),
            ("target", wintypes.LPWSTR), ("comment", wintypes.LPWSTR),
            ("written", wintypes.FILETIME), ("size", wintypes.DWORD),
            ("blob", ctypes.c_void_p),
        ]

    api = ctypes.WinDLL("advapi32")
    read = api.CredReadW
    read.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p)]
    read.restype = wintypes.BOOL
    free = api.CredFree
    free.argtypes = [ctypes.c_void_p]
    free.restype = None
    pointer = ctypes.c_void_p()
    if not read("VibeWare/Production/Sentry/taskman", 1, 0, ctypes.byref(pointer)):
        return ""
    try:
        credential = ctypes.cast(pointer, ctypes.POINTER(Credential)).contents
        if not 0 < credential.size <= 512 or credential.size % 2:
            return ""
        return ctypes.string_at(credential.blob, credential.size).decode("utf-16-le", errors="replace").rstrip("\0").strip()
    finally:
        free(pointer)


def install_crash_handlers(version):
    """Report unhandled main and worker exceptions before the original handlers."""
    main_handler = sys.excepthook
    thread_handler = threading.excepthook

    def on_main(kind, error, traceback):
        try:
            if not issubclass(kind, KeyboardInterrupt):
                report(version, "process.unhandled", error, fatal=True)
        except Exception:
            pass
        finally:
            main_handler(kind, error, traceback)

    def on_thread(args):
        try:
            if not issubclass(args.exc_type, (SystemExit, KeyboardInterrupt)):
                report(version, "thread.unhandled", args.exc_value, fatal=True)
        except Exception:
            pass
        finally:
            thread_handler(args)

    sys.excepthook = on_main
    threading.excepthook = on_thread


def report(version, operation, error, *, fatal=False):
    """Send exception metadata without the message, source paths or process data."""
    if os.environ.get("VIBEWARE_ERROR_REPORTING", "").lower() == "off":
        return
    dsn = DEFAULT_DSN
    if dsn is None:
        # Source runs and Python distributions have no generated build constant.
        dsn = os.environ.get("TASKMAN_SENTRY_DSN")
        if not dsn or not dsn.strip():
            try:
                dsn = _windows_credential()
            except (OSError, ValueError):
                dsn = ""
    config = DSN.fullmatch(dsn or "")
    error_type = type(error).__name__
    traceback = error.__traceback__
    if not config:
        return
    key, host, project = config.groups()
    frames = []
    while traceback is not None:
        frames.append({"function": traceback.tb_frame.f_code.co_name})
        traceback = traceback.tb_next
    event_id = uuid.uuid4().hex
    event = {
        "event_id": event_id,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "level": "fatal" if fatal else "error",
        "platform": "python",
        "environment": "windows" if os.name == "nt" else "linux",
        "release": f"taskman@{version}",
        "fingerprint": ["taskman", operation, error_type],
        "tags": {"operation": operation},
        "exception": {"values": [{
            "type": error_type, "value": operation, "stacktrace": {"frames": frames[-40:]},
            "mechanism": {"type": "taskman", "handled": not fatal},
        }]},
    }
    envelope = "\n".join(json.dumps(part) for part in (
        {"event_id": event_id}, {"type": "event"}, event,
    )).encode("utf-8")
    connection = http.client.HTTPSConnection(host, timeout=3)
    try:
        connection.request("POST", f"/api/{project}/envelope/", envelope, {
            "Content-Type": "application/x-sentry-envelope",
            "X-Sentry-Auth": f"Sentry sentry_version=7, sentry_key={key}",
        })
        connection.getresponse().close()
    except (OSError, http.client.HTTPException):
        pass
    finally:
        connection.close()


_pending_reports: set[tuple[str, str]] = set()
_pending_reports_lock = threading.Lock()


def report_async(version, operation, error):
    """Report a bounded number of distinct handled errors without blocking sampling."""
    key = (operation, type(error).__name__)
    with _pending_reports_lock:
        if key in _pending_reports or len(_pending_reports) >= 4:
            return
        _pending_reports.add(key)

    def send():
        try:
            report(version, operation, error)
        except Exception:
            pass
        finally:
            with _pending_reports_lock:
                _pending_reports.discard(key)

    try:
        threading.Thread(target=send, daemon=True, name="taskman-error-report").start()
    except RuntimeError:
        with _pending_reports_lock:
            _pending_reports.discard(key)
