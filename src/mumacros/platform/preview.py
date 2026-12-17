"""Native window-thumbnail capture for the target selector."""

from __future__ import annotations

import ctypes
import os
from ctypes import wintypes

from PySide6.QtGui import QImage, QPixmap


def capture_window_pixmap(hwnd: int) -> QPixmap:
    """Capture a window even when another window obscures it, when supported.

    Windows ``PrintWindow`` is preferred because a target-selector dialog
    commonly overlaps the window being previewed. If the target application
    does not implement PrintWindow, the caller can fall back to QScreen's
    visible-window capture.
    """
    if os.name != "nt":
        return QPixmap()

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)

    class BITMAPINFOHEADER(ctypes.Structure):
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

    class RGBQUAD(ctypes.Structure):
        _fields_ = [
            ("rgbBlue", wintypes.BYTE),
            ("rgbGreen", wintypes.BYTE),
            ("rgbRed", wintypes.BYTE),
            ("rgbReserved", wintypes.BYTE),
        ]

    class BITMAPINFO(ctypes.Structure):
        _fields_ = [
            ("bmiHeader", BITMAPINFOHEADER),
            ("bmiColors", RGBQUAD * 1),
        ]

    hwnd_value = wintypes.HWND(int(hwnd))
    rect = wintypes.RECT()
    user32.GetWindowRect.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.RECT))
    user32.GetWindowRect.restype = wintypes.BOOL
    if not user32.GetWindowRect(hwnd_value, ctypes.byref(rect)):
        return QPixmap()

    width = int(rect.right - rect.left)
    height = int(rect.bottom - rect.top)
    if width <= 0 or height <= 0:
        return QPixmap()

    user32.GetWindowDC.argtypes = (wintypes.HWND,)
    user32.GetWindowDC.restype = wintypes.HDC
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
    gdi32.GetDIBits.argtypes = (
        wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
        ctypes.c_void_p, ctypes.POINTER(BITMAPINFO), wintypes.UINT,
    )
    gdi32.GetDIBits.restype = ctypes.c_int
    gdi32.DeleteObject.argtypes = (wintypes.HGDIOBJ,)
    gdi32.DeleteObject.restype = wintypes.BOOL
    gdi32.DeleteDC.argtypes = (wintypes.HDC,)
    gdi32.DeleteDC.restype = wintypes.BOOL

    window_dc = user32.GetWindowDC(hwnd_value)
    if not window_dc:
        return QPixmap()
    memory_dc = None
    bitmap = None
    previous_object = None
    try:
        memory_dc = gdi32.CreateCompatibleDC(window_dc)
        if not memory_dc:
            return QPixmap()
        bitmap = gdi32.CreateCompatibleBitmap(window_dc, width, height)
        if not bitmap:
            return QPixmap()
        previous_object = gdi32.SelectObject(memory_dc, bitmap)
        # PW_RENDERFULLCONTENT (2) is preferred for DWM-rendered windows.
        rendered = user32.PrintWindow(hwnd_value, memory_dc, 2)
        if not rendered:
            rendered = user32.PrintWindow(hwnd_value, memory_dc, 0)
        if not rendered:
            return QPixmap()

        info = BITMAPINFO()
        info.bmiHeader = BITMAPINFOHEADER(
            ctypes.sizeof(BITMAPINFOHEADER), width, -height, 1, 32, 0,
            width * height * 4, 0, 0, 0, 0,
        )
        buffer = ctypes.create_string_buffer(width * height * 4)
        # GetDIBits requires the bitmap to be deselected from the DC.
        # PrintWindow has finished rendering, so restore the stock object
        # before asking GDI to copy the bitmap into our top-down DIB buffer.
        gdi32.SelectObject(memory_dc, previous_object)
        previous_object = None
        copied = gdi32.GetDIBits(
            memory_dc, bitmap, 0, height, buffer, ctypes.byref(info), 0
        )
        if copied != height:
            return QPixmap()
        image = QImage(
            buffer.raw, width, height, width * 4,
            QImage.Format.Format_ARGB32,
        ).copy()
        return QPixmap.fromImage(image)
    finally:
        if memory_dc and previous_object:
            gdi32.SelectObject(memory_dc, previous_object)
        if bitmap:
            gdi32.DeleteObject(bitmap)
        if memory_dc:
            gdi32.DeleteDC(memory_dc)
        user32.ReleaseDC(hwnd_value, window_dc)
