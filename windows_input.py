"""Foreground-window capture and normalized clicks for the Windows client."""

import ctypes
from ctypes import wintypes
import io
import sys


class Window:
    def __init__(self, title):
        if sys.platform != "win32":
            raise RuntimeError("Window capture requires Windows. Use --image or --replay on this OS.")
        from PIL import Image, ImageChops, ImageGrab, ImageStat

        self.image = Image
        self.difference = ImageChops.difference
        self.stats = ImageStat.Stat
        self.grab = ImageGrab.grab
        self.title = title
        self.user = ctypes.windll.user32
        self.user.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        self.user.GetForegroundWindow.restype = wintypes.HWND
        self.user.GetWindowTextLengthW.argtypes = [wintypes.HWND]
        self.user.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        self.user.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        self.user.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
        self.user.WindowFromPoint.argtypes = [wintypes.POINT]
        self.user.WindowFromPoint.restype = wintypes.HWND
        self.user.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
        self.user.GetAncestor.restype = wintypes.HWND
        self.reference = None

    def region(self):
        handle = self.user.GetForegroundWindow()
        if not handle:
            raise RuntimeError("No foreground window")
        title = ctypes.create_unicode_buffer(self.user.GetWindowTextLengthW(handle) + 1)
        self.user.GetWindowTextW(handle, title, len(title))
        if self.title.casefold() not in title.value.casefold():
            raise RuntimeError("Bring the configured game window to the foreground")
        area = wintypes.RECT()
        origin = wintypes.POINT()
        if not self.user.GetClientRect(handle, ctypes.byref(area)):
            raise RuntimeError("Could not read the game client area")
        if not self.user.ClientToScreen(handle, ctypes.byref(origin)):
            raise RuntimeError("Could not locate the game on screen")
        if area.right <= 0 or area.bottom <= 0:
            raise RuntimeError("The game has no visible client area")
        return handle, (origin.x, origin.y, origin.x + area.right, origin.y + area.bottom)

    def capture(self):
        region = self.region()
        frame = self.grab(bbox=region[1], all_screens=True)
        stream = io.BytesIO()
        frame.save(stream, format="PNG")
        self.reference = self.thumbnail(frame)
        return stream.getvalue(), region

    def thumbnail(self, frame):
        return frame.convert("L").resize((64, 36), self.image.Resampling.BILINEAR)

    def click(self, region, x, y):
        handle, (left, top, right, bottom) = region
        try:
            if self.region() != region:
                return False
            after = self.thumbnail(self.grab(bbox=region[1], all_screens=True))
        except RuntimeError:
            return False
        if self.stats(self.difference(self.reference, after)).mean[0] > 9:
            return False
        px = left + round((right - left - 1) * x / 999)
        py = top + round((bottom - top - 1) * y / 999)
        hit = self.user.WindowFromPoint(wintypes.POINT(px, py))
        if self.user.GetAncestor(hit, 2) != handle:
            return False
        try:
            if self.region() != region:
                return False
        except RuntimeError:
            return False
        if not self.user.SetCursorPos(px, py):
            raise RuntimeError("Could not move the mouse")
        self.user.mouse_event(0x0002, 0, 0, 0, 0)
        self.user.mouse_event(0x0004, 0, 0, 0, 0)
        return True
