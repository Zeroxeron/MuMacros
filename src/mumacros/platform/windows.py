"""Small, optional pywin32 helpers."""

from __future__ import annotations


def enumerate_windows() -> list[dict[str, object]]:
    try:
        import win32gui
    except ImportError:
        return []
    windows: list[dict[str, object]] = []

    def callback(hwnd, output):
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd).strip()
            if title:
                output.append({"title": title, "hwnd": int(hwnd)})

    win32gui.EnumWindows(callback, windows)
    return windows


def focus_window(hwnd: int) -> None:
    """Restore and foreground a target window before desktop-level input.

    Desktop input injection is substantially more compatible than posting
    ``WM_KEY*``/mouse messages to application windows. Attaching the current
    and target input queues briefly helps when the foreground window belongs
    to another GUI thread. Windows may still deny foreground changes under
    its focus-stealing policy; in that case we fail instead of silently typing
    into an unrelated window.
    """
    try:
        import win32api
        import win32con
        import win32gui
        import win32process
    except ImportError as exc:
        raise RuntimeError("Target-window focusing requires pywin32") from exc

    hwnd = int(hwnd)
    if hwnd <= 0 or not win32gui.IsWindow(hwnd):
        raise ValueError("The selected target window is no longer available")

    try:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        else:
            win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
    except Exception:
        # ShowWindow can fail for unusual window types; foregrounding is still
        # worth attempting.
        pass

    current_thread = win32api.GetCurrentThreadId()
    target_thread, _process_id = win32process.GetWindowThreadProcessId(hwnd)
    foreground = win32gui.GetForegroundWindow()
    foreground_thread = (
        win32process.GetWindowThreadProcessId(foreground)[0]
        if foreground and foreground != hwnd else 0
    )
    attached: list[tuple[int, int]] = []

    for other_thread in {target_thread, foreground_thread} - {0, current_thread}:
        try:
            win32process.AttachThreadInput(current_thread, other_thread, True)
            attached.append((current_thread, other_thread))
        except Exception:
            # SetForegroundWindow may still succeed without queue attachment.
            pass

    try:
        win32gui.BringWindowToTop(hwnd)
        win32gui.SetForegroundWindow(hwnd)
        try:
            win32gui.SetActiveWindow(hwnd)
        except Exception:
            pass
    finally:
        for first, second in reversed(attached):
            try:
                win32process.AttachThreadInput(first, second, False)
            except Exception:
                pass

    if win32gui.GetForegroundWindow() != hwnd:
        raise RuntimeError(
            "Windows did not allow MuMacros to focus the selected target. "
            "Click the target application or use its playback hotkey while "
            "that application is already active."
        )


def resolve_window(target: str | int) -> int:
    """Resolve a window handle from a numeric HWND or a visible window title.

    Title lookup prefers case-insensitive exact matches. A substring match is
    accepted only when it identifies exactly one visible window, avoiding an
    arbitrary choice when several application windows have similar titles.
    """
    text = str(target).strip()
    if not text:
        raise ValueError("A window HWND or title is required")
    if text.isdecimal():
        hwnd = int(text)
        try:
            import win32gui
        except ImportError as exc:
            raise RuntimeError("Window actions require pywin32") from exc
        if hwnd > 0 and win32gui.IsWindow(hwnd):
            return hwnd
        raise ValueError(f"Window handle {hwnd} is not valid")

    windows = enumerate_windows()
    normalized = text.casefold()
    exact = [window for window in windows if str(window["title"]).casefold() == normalized]
    if len(exact) == 1:
        return int(exact[0]["hwnd"])
    if len(exact) > 1:
        raise ValueError(f"Window title is ambiguous: {text}")

    partial = [window for window in windows if normalized in str(window["title"]).casefold()]
    if len(partial) == 1:
        return int(partial[0]["hwnd"])
    if len(partial) > 1:
        raise ValueError(f"Several windows match title: {text}")
    raise ValueError(f"No visible window matches: {text}")
