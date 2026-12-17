"""On-demand Windows screen/window capture for image-template actions.

No capture object is created at application startup. The caller invokes one of
these functions only while a ``find_template`` action is running.
"""

from __future__ import annotations

import ctypes
import os
from ctypes import wintypes
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CapturedFrame:
    image: Any  # NumPy BGR uint8 array; kept Any to avoid importing NumPy at startup.
    origin: tuple[int, int]


class CaptureError(RuntimeError):
    """The requested desktop/window frame could not be captured."""


class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class _RGBQUAD(ctypes.Structure):
    _fields_ = [
        ("rgbBlue", wintypes.BYTE),
        ("rgbGreen", wintypes.BYTE),
        ("rgbRed", wintypes.BYTE),
        ("rgbReserved", wintypes.BYTE),
    ]


class _BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", _BITMAPINFOHEADER), ("bmiColors", _RGBQUAD * 1)]


def capture_desktop_frame() -> CapturedFrame:
    """Capture the full virtual desktop, including monitors left/above origin."""
    if os.name != "nt":
        raise CaptureError("Template screen capture is currently supported on Windows only")

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.GetSystemMetrics.argtypes = (ctypes.c_int,)
    user32.GetSystemMetrics.restype = ctypes.c_int
    left = user32.GetSystemMetrics(76)   # SM_XVIRTUALSCREEN
    top = user32.GetSystemMetrics(77)    # SM_YVIRTUALSCREEN
    width = user32.GetSystemMetrics(78)  # SM_CXVIRTUALSCREEN
    height = user32.GetSystemMetrics(79) # SM_CYVIRTUALSCREEN
    if width <= 0 or height <= 0:
        left = top = 0
        width = user32.GetSystemMetrics(0)   # SM_CXSCREEN
        height = user32.GetSystemMetrics(1) # SM_CYSCREEN
    return _capture_gdi(None, left, top, width, height, print_window=False)


def capture_window_frame(hwnd: int) -> CapturedFrame:
    """Capture a selected window; PrintWindow is preferred, screen blit is fallback."""
    if os.name != "nt":
        raise CaptureError("Template window capture is currently supported on Windows only")
    if isinstance(hwnd, bool) or int(hwnd) <= 0:
        raise CaptureError("The selected target window handle is invalid")

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.IsWindow.argtypes = (wintypes.HWND,)
    user32.IsWindow.restype = wintypes.BOOL
    user32.GetWindowRect.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.RECT))
    user32.GetWindowRect.restype = wintypes.BOOL
    rect = wintypes.RECT()
    handle = wintypes.HWND(int(hwnd))
    if not user32.IsWindow(handle) or not user32.GetWindowRect(handle, ctypes.byref(rect)):
        raise CaptureError("The selected target window is no longer available")

    left, top = int(rect.left), int(rect.top)
    width, height = int(rect.right - rect.left), int(rect.bottom - rect.top)
    if width <= 0 or height <= 0:
        raise CaptureError("The selected target window has no capturable area")
    return _capture_gdi(handle, left, top, width, height, print_window=True)


def _capture_gdi(
    hwnd: wintypes.HWND | None,
    left: int,
    top: int,
    width: int,
    height: int,
    *,
    print_window: bool,
) -> CapturedFrame:
    if width <= 0 or height <= 0 or width > 32768 or height > 32768:
        raise CaptureError("Requested capture dimensions are invalid or too large")

    import numpy as np

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)

    user32.GetDC.argtypes = (wintypes.HWND,)
    user32.GetDC.restype = wintypes.HDC
    user32.ReleaseDC.argtypes = (wintypes.HWND, wintypes.HDC)
    user32.ReleaseDC.restype = ctypes.c_int
    user32.PrintWindow.argtypes = (wintypes.HWND, wintypes.HDC, wintypes.UINT)
    user32.PrintWindow.restype = wintypes.BOOL

    gdi32.CreateCompatibleDC.argtypes = (wintypes.HDC,)
    gdi32.CreateCompatibleDC.restype = wintypes.HDC
    gdi32.CreateCompatibleBitmap.argtypes = (wintypes.HDC, ctypes.c_int, ctypes.c_int)
    gdi32.CreateCompatibleBitmap.restype = wintypes.HBITMAP
    gdi32.SelectObject.argtypes = (wintypes.HDC, wintypes.HGDIOBJ)
    gdi32.SelectObject.restype = wintypes.HGDIOBJ
    gdi32.BitBlt.argtypes = (
        wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.DWORD,
    )
    gdi32.BitBlt.restype = wintypes.BOOL
    gdi32.GetDIBits.argtypes = (
        wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
        ctypes.c_void_p, ctypes.POINTER(_BITMAPINFO), wintypes.UINT,
    )
    gdi32.GetDIBits.restype = ctypes.c_int
    gdi32.DeleteObject.argtypes = (wintypes.HGDIOBJ,)
    gdi32.DeleteObject.restype = wintypes.BOOL
    gdi32.DeleteDC.argtypes = (wintypes.HDC,)
    gdi32.DeleteDC.restype = wintypes.BOOL

    screen_dc = user32.GetDC(None)
    if not screen_dc:
        raise CaptureError("Windows could not provide a desktop device context")

    memory_dc = None
    bitmap = None
    previous_object = None
    try:
        memory_dc = gdi32.CreateCompatibleDC(screen_dc)
        if not memory_dc:
            raise CaptureError("Windows could not create a compatible capture context")
        bitmap = gdi32.CreateCompatibleBitmap(screen_dc, width, height)
        if not bitmap:
            raise CaptureError("Windows could not allocate the capture bitmap")
        previous_object = gdi32.SelectObject(memory_dc, bitmap)
        if not previous_object:
            raise CaptureError("Windows could not select the capture bitmap")

        captured = False
        if print_window and hwnd:
            # PW_RENDERFULLCONTENT works for many DWM-rendered windows.
            captured = bool(user32.PrintWindow(hwnd, memory_dc, 2))
            if not captured:
                captured = bool(user32.PrintWindow(hwnd, memory_dc, 0))
        if not captured:
            # CAPTUREBLT includes layered windows on the desktop fallback.
            captured = bool(
                gdi32.BitBlt(
                    memory_dc, 0, 0, width, height,
                    screen_dc, left, top, 0x00CC0020 | 0x40000000,
                )
            )
        if not captured:
            raise CaptureError("Windows failed to capture the requested screen/window")

        info = _BITMAPINFO()
        info.bmiHeader = _BITMAPINFOHEADER(
            ctypes.sizeof(_BITMAPINFOHEADER),
            width,
            -height,  # top-down DIB
            1,
            32,
            0,
            width * height * 4,
            0, 0, 0, 0,
        )
        buffer = ctypes.create_string_buffer(width * height * 4)

        # GetDIBits requires the bitmap to be deselected from the memory DC.
        gdi32.SelectObject(memory_dc, previous_object)
        previous_object = None
        copied = gdi32.GetDIBits(
            screen_dc, bitmap, 0, height, buffer, ctypes.byref(info), 0
        )
        if copied != height:
            raise CaptureError("Windows returned an incomplete capture bitmap")

        bgra = np.frombuffer(buffer, dtype=np.uint8).reshape((height, width, 4))
        image_bgr = bgra[:, :, :3].copy()
        return CapturedFrame(image=image_bgr, origin=(int(left), int(top)))
    finally:
        if memory_dc and previous_object:
            gdi32.SelectObject(memory_dc, previous_object)
        if bitmap:
            gdi32.DeleteObject(bitmap)
        if memory_dc:
            gdi32.DeleteDC(memory_dc)
        user32.ReleaseDC(None, screen_dc)
