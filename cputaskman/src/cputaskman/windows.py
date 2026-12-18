"""Read Windows process metadata on demand using documented Win32 APIs."""

import ctypes
import ntpath
import os
from ctypes import wintypes

import psutil

from .models import Handle, Inspection, OpenFile, Window

DWORD = wintypes.DWORD
HANDLE = wintypes.HANDLE
BOOL = wintypes.BOOL
WORD = wintypes.WORD

PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PROCESS_DUP_HANDLE = 0x0040
PROCESS_MACHINE_TYPE_INFO = 9
PSS_CAPTURE_HANDLES = 0x00000004
PSS_CAPTURE_HANDLE_NAME_INFORMATION = 0x00000008
PSS_HANDLE_HAVE_NAME = 0x02
PSS_WALK_HANDLES = 2
ERROR_NO_MORE_ITEMS = 259
DWMWA_CLOAKED = 14
MAX_ROWS = 512

MACHINE_ARM64 = 0xAA64
MACHINE_X64 = 0x8664
MACHINES = {
    0x014C: "x86",
    0x01C4: "ARM32",
    0xA641: "ARM64EC",
    0xA64E: "ARM64X",
    MACHINE_ARM64: "ARM64",
    MACHINE_X64: "x64",
}


class ProcessMachineInformation(ctypes.Structure):
    _fields_ = [("machine", WORD), ("reserved", WORD), ("attributes", DWORD)]


class ProcessObjectInformation(ctypes.Structure):
    _fields_ = [
        ("exit_status", DWORD),
        ("peb", ctypes.c_void_p),
        ("affinity", ctypes.c_size_t),
        ("base_priority", wintypes.LONG),
        ("pid", DWORD),
        ("parent_pid", DWORD),
        ("flags", DWORD),
    ]


class ThreadObjectInformation(ctypes.Structure):
    _fields_ = [
        ("exit_status", DWORD),
        ("teb", ctypes.c_void_p),
        ("pid", DWORD),
        ("thread_id", DWORD),
        ("affinity", ctypes.c_size_t),
        ("priority", wintypes.INT),
        ("base_priority", wintypes.INT),
        ("start_address", ctypes.c_void_p),
    ]


class SectionObjectInformation(ctypes.Structure):
    _fields_ = [
        ("base_address", ctypes.c_void_p),
        ("allocation_attributes", DWORD),
        ("maximum_size", ctypes.c_int64),
    ]


class TypeSpecificInformation(ctypes.Union):
    # The other variants contain only DWORD-sized fields and fit in this union.
    _fields_ = [
        ("process", ProcessObjectInformation),
        ("thread", ThreadObjectInformation),
        ("section", SectionObjectInformation),
    ]


class HandleEntry(ctypes.Structure):
    _fields_ = [
        ("handle", HANDLE),
        ("flags", DWORD),
        ("object_type", DWORD),
        ("capture_time", wintypes.FILETIME),
        ("attributes", DWORD),
        ("granted_access", DWORD),
        ("handle_count", DWORD),
        ("pointer_count", DWORD),
        ("paged_pool_charge", DWORD),
        ("non_paged_pool_charge", DWORD),
        ("creation_time", wintypes.FILETIME),
        ("type_name_length", WORD),
        ("type_name", ctypes.c_void_p),
        ("object_name_length", WORD),
        ("object_name", ctypes.c_void_p),
        ("type_specific", TypeSpecificInformation),
    ]


def _signature(library, name, result, *arguments):
    function = getattr(library, name)
    function.argtypes = arguments
    function.restype = result
    return function


def _metadata(kernel, pid: int) -> tuple[int | None, str | None]:
    process = kernel.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not process:
        return None, None
    try:
        count = DWORD()
        get_count = _signature(kernel, "GetProcessHandleCount", BOOL, HANDLE, ctypes.POINTER(DWORD))
        handle_count = count.value if get_count(process, ctypes.byref(count)) else None
        return handle_count, _architecture(kernel, process)
    finally:
        kernel.CloseHandle(process)


def _architecture(kernel, process) -> str | None:
    guest = WORD()
    host = WORD()
    is_wow = getattr(kernel, "IsWow64Process2", None)
    if is_wow is not None:
        is_wow.argtypes = (HANDLE, ctypes.POINTER(WORD), ctypes.POINTER(WORD))
        is_wow.restype = BOOL
        is_wow(process, ctypes.byref(guest), ctypes.byref(host))

    info = ProcessMachineInformation()
    get_info = _signature(kernel, "GetProcessInformation", BOOL, HANDLE, DWORD, ctypes.c_void_p, DWORD)
    if not get_info(process, PROCESS_MACHINE_TYPE_INFO, ctypes.byref(info), ctypes.sizeof(info)):
        # On ARM64 a zero guest value alone can also occur for x64 processes.
        info.machine = guest.value or (host.value if host.value != MACHINE_ARM64 else 0)

    machine = MACHINES.get(info.machine)
    if info.machine == MACHINE_X64 and host.value == MACHINE_ARM64:
        return "x64 emulato su ARM64" if guest.value == MACHINE_X64 else "x64 su ARM64"
    if machine and guest.value == info.machine and host.value in MACHINES:
        return f"{machine} su {MACHINES[host.value]} (WOW64)"
    return machine


def _string(address, byte_count: int) -> str | None:
    if not address or not byte_count:
        return None
    return ctypes.string_at(address, byte_count).decode("utf-16-le", errors="replace").rstrip("\x00")


def _handle_table(kernel, pid: int) -> tuple[tuple[Handle, ...] | None, str | None]:
    capture = _signature(kernel, "PssCaptureSnapshot", DWORD, HANDLE, DWORD, DWORD, ctypes.POINTER(HANDLE))
    free = _signature(kernel, "PssFreeSnapshot", DWORD, HANDLE, HANDLE)
    current = _signature(kernel, "GetCurrentProcess", HANDLE)
    process = kernel.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_DUP_HANDLE, False, pid)
    if not process:
        return None, f"Elenco handle indisponibile (Win32 {ctypes.get_last_error()})."

    snapshot = HANDLE()
    try:
        result = capture(process, PSS_CAPTURE_HANDLES | PSS_CAPTURE_HANDLE_NAME_INFORMATION, 0, ctypes.byref(snapshot))
        if result != 0:
            result = capture(process, PSS_CAPTURE_HANDLES, 0, ctypes.byref(snapshot))
        if result != 0:
            return None, f"Elenco handle indisponibile (Win32 {result})."
        try:
            return _walk_handles(kernel, snapshot)
        finally:
            free(current(), snapshot)
    finally:
        kernel.CloseHandle(process)


def _walk_handles(kernel, snapshot) -> tuple[tuple[Handle, ...] | None, str | None]:
    create = _signature(kernel, "PssWalkMarkerCreate", DWORD, ctypes.c_void_p, ctypes.POINTER(HANDLE))
    free = _signature(kernel, "PssWalkMarkerFree", DWORD, HANDLE)
    walk = _signature(kernel, "PssWalkSnapshot", DWORD, HANDLE, DWORD, HANDLE, ctypes.c_void_p, DWORD)
    marker = HANDLE()
    result = create(None, ctypes.byref(marker))
    if result != 0:
        return None, f"Elenco handle indisponibile (Win32 {result})."

    rows = []
    try:
        for _ in range(MAX_ROWS + 1):
            entry = HandleEntry()
            result = walk(snapshot, PSS_WALK_HANDLES, marker, ctypes.byref(entry), ctypes.sizeof(entry))
            if result == ERROR_NO_MORE_ITEMS:
                return tuple(rows), None
            if result != 0:
                notice = f"Elenco handle interrotto (Win32 {result})."
                return (tuple(rows) if rows else None), notice
            if len(rows) == MAX_ROWS:
                return tuple(rows), f"Mostrati i primi {MAX_ROWS} handle."
            kind = _string(entry.type_name, entry.type_name_length) or "n/a"
            name = None
            if entry.flags & PSS_HANDLE_HAVE_NAME:
                name = _string(entry.object_name, entry.object_name_length)
            rows.append(Handle(f"0x{entry.handle or 0:X}", kind, name))
    finally:
        free(marker)
    return tuple(rows), None


def _visible_windows(pid: int) -> tuple[Window, ...] | None:
    user = ctypes.WinDLL("user32", use_last_error=True)
    dwm = ctypes.WinDLL("dwmapi", use_last_error=True)
    callback = ctypes.WINFUNCTYPE(BOOL, wintypes.HWND, wintypes.LPARAM)
    enum = _signature(user, "EnumWindows", BOOL, callback, wintypes.LPARAM)
    get_pid = _signature(user, "GetWindowThreadProcessId", DWORD, wintypes.HWND, ctypes.POINTER(DWORD))
    visible = _signature(user, "IsWindowVisible", BOOL, wintypes.HWND)
    get_title = _signature(user, "GetWindowTextW", wintypes.INT, wintypes.HWND, wintypes.LPWSTR, wintypes.INT)
    get_attribute = _signature(dwm, "DwmGetWindowAttribute", wintypes.LONG, wintypes.HWND, DWORD, ctypes.c_void_p, DWORD)
    rows = []

    @callback
    def on_window(hwnd, _):
        owner = DWORD()
        if get_pid(hwnd, ctypes.byref(owner)) and owner.value == pid and visible(hwnd):
            cloaked = DWORD()
            get_attribute(hwnd, DWMWA_CLOAKED, ctypes.byref(cloaked), ctypes.sizeof(cloaked))
            if not cloaked.value:
                title = ctypes.create_unicode_buffer(512)
                # For external windows this retrieves the caption without sending WM_GETTEXT.
                if pid != os.getpid():
                    get_title(hwnd, title, len(title))
                rows.append(Window(title.value))
        return True

    return tuple(rows) if enum(on_window, 0) else None


def _local_drive_names(kernel) -> dict[str, str]:
    query_dos_device = _signature(kernel, "QueryDosDeviceW", DWORD, wintypes.LPCWSTR, wintypes.LPWSTR, DWORD)
    get_logical_drives = _signature(kernel, "GetLogicalDrives", DWORD)
    drives = get_logical_drives()
    names = {}
    buffer = ctypes.create_unicode_buffer(4096)
    for index, letter in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
        if not drives & (1 << index):
            continue
        drive = f"{letter}:"
        if query_dos_device(drive, buffer, len(buffer)):
            device = buffer.value.casefold()
            if device.startswith(r"\device\harddiskvolume"):
                names[device] = drive
    return names


def _files_from_handles(kernel, handles: tuple[Handle, ...] | None) -> dict[str, OpenFile]:
    file_handles = [handle for handle in handles or () if handle.kind == "File" and handle.name]
    if not file_handles:
        return {}
    drive_names = _local_drive_names(kernel)
    files = {}
    for handle in file_handles:
        name = handle.name
        device, separator, rest = name[1:].partition("\\")
        if device.casefold() != "device" or not separator:
            continue
        volume, separator, path = rest.partition("\\")
        if not separator or not path or not volume.casefold().startswith("harddiskvolume"):
            continue
        drive = drive_names.get(f"\\device\\{volume.casefold()}")
        file_path = f"{drive}\\{path}" if drive else name
        files.setdefault(ntpath.normcase(file_path), OpenFile(file_path, handle.identifier))
    return files


def _runtime(pid: int, handles: tuple[Handle, ...] | None) -> str | None:
    # .NET uses this endpoint by default. We only inspect its handle name.
    pipe_name = rf"\device\namedpipe\dotnet-diagnostic-{pid}"
    if any(handle.name and handle.name.casefold() == pipe_name for handle in handles or ()):
        return ".NET (pipe diagnostica)"
    return None


def inspect(process: psutil.Process) -> Inspection:
    """Inspect one process without changing its state."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    _signature(kernel, "OpenProcess", HANDLE, DWORD, BOOL, DWORD)
    _signature(kernel, "CloseHandle", BOOL, HANDLE)

    handle_count, architecture = _metadata(kernel, process.pid)
    handles, handle_notice = _handle_table(kernel, process.pid)
    notices = [handle_notice] if handle_notice else []
    observed_files = _files_from_handles(kernel, handles)
    try:
        for file in process.open_files()[:MAX_ROWS]:
            observed_files.setdefault(ntpath.normcase(file.path), OpenFile(file.path))
        files = tuple(observed_files.values())
    except psutil.AccessDenied:
        files = tuple(observed_files.values()) or None
        notices.append("Accesso negato all’elenco aggiuntivo dei file aperti.")
    notices.append("File aperti rilevati. Su Windows la copertura può essere parziale.")
    windows = _visible_windows(process.pid)
    if windows is None:
        notices.append("Elenco finestre del desktop corrente indisponibile.")
    return Inspection(
        files=files,
        handles=handles,
        handle_count=handle_count,
        windows=windows,
        architecture=architecture,
        runtime=_runtime(process.pid, handles),
        notices=tuple(notices),
    )
