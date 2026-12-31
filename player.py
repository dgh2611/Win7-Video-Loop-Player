# -*- coding: utf-8 -*-
"""
Win7 多功能视频循环 / 定时播放器
=================================
运行环境：Windows 7 64 位（兼容 Win10 / Win11），Python 3.8+，VLC 3.0.x
零第三方 Python 依赖：仅使用标准库 ctypes + Win32 API + libvlc.dll
"""

import ctypes
from ctypes import wintypes as wt
import datetime
import json
import os
import random
import sys

# ---------------------------------------------------------------------------
# Win32 常量
# ---------------------------------------------------------------------------
WM_CREATE, WM_DESTROY, WM_SIZE, WM_CLOSE = 0x0001, 0x0002, 0x0005, 0x0010
WM_COMMAND, WM_TIMER, WM_HSCROLL = 0x0111, 0x0113, 0x0114
WM_SETTEXT, WM_GETTEXT, WM_GETTEXTLENGTH = 0x000C, 0x000D, 0x000E
WM_SETFONT, WM_KEYDOWN = 0x0030, 0x0100
WM_APP = 0x8000
WM_TRAY = WM_APP + 1

WS_CHILD, WS_VISIBLE, WS_TABSTOP, WS_BORDER, WS_VSCROLL = 0x40000000, 0x10000000, 0x00010000, 0x00800000, 0x00200000
WS_OVERLAPPEDWINDOW, WS_POPUP, WS_CLIPCHILDREN = 0x00CF0000, 0x80000000, 0x00800000
WS_EX_CLIENTEDGE, WS_EX_TOPMOST = 0x00000200, 0x00000008
BS_AUTOCHECKBOX, BS_GROUPBOX = 0x00000003, 0x00000007
ES_AUTOHSCROLL = 0x00000080
LBS_NOTIFY = 0x00000001
CBS_DROPDOWNLIST, CBS_HASSTRINGS = 0x00000003, 0x00000200
TBS_HORZ = 0x0000

LB_ADDSTRING, LB_DELETESTRING = 0x0180, 0x0182
LB_GETCOUNT, LB_GETCURSEL, LB_SETCURSEL, LB_GETTEXT = 0x018B, 0x0188, 0x0186, 0x0189
LB_GETTEXTLEN, LB_RESETCONTENT = 0x018A, 0x0184
CB_ADDSTRING, CB_GETCURSEL, CB_SETCURSEL, CB_GETLBTEXT, CB_GETLBTEXTLEN = 0x0143, 0x0147, 0x014E, 0x0148, 0x0149
BM_GETCHECK, BM_SETCHECK, BST_CHECKED, BST_UNCHECKED = 0x00F0, 0x00F1, 1, 0
TBM_GETPOS, TBM_SETPOS, TBM_SETRANGE = 0x0400, 0x0405, 0x0406
SB_THUMBTRACK, SB_THUMBPOSITION = 5, 4
SW_SHOW, SW_HIDE, SW_RESTORE, SW_MINIMIZE = 5, 0, 9, 6
HWND_TOPMOST, HWND_NOTOPMOST = wt.HWND(-1), wt.HWND(-2)
SWP_NOMOVE, SWP_NOSIZE, SWP_SHOWWINDOW, SWP_FRAMECHANGED = 0x0002, 0x0001, 0x0040, 0x0020
GWL_STYLE, GWL_ID = -16, -12
IDI_APPLICATION, IDC_ARROW = 32512, 32512
MB_OK, MB_ICONERROR, MB_ICONWARNING = 0x0000, 0x0010, 0x0030
VK_SPACE, VK_ESCAPE, VK_F11, VK_LEFT, VK_RIGHT = 0x20, 0x1B, 0x7A, 0x25, 0x27
OFN_FILEMUSTEXIST, OFN_HIDEREADONLY, OFN_ALLOWMULTISELECT, OFN_EXPLORER = 0x1000, 0x0004, 0x0200, 0x0800
NIM_ADD, NIM_DELETE, NIF_ICON, NIF_MESSAGE, NIF_TIP = 0x0000, 0x0002, 0x0002, 0x0001, 0x0004
TPM_LEFTALIGN, TPM_RETURNCMD = 0x0000, 0x0100
MF_STRING, MF_SEPARATOR = 0x0000, 0x0800
REG_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
REG_RUN_NAME = "Win7VideoLoopPlayer"

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)
comdlg32 = ctypes.WinDLL("comdlg32", use_last_error=True)
advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
ole32 = ctypes.WinDLL("ole32", use_last_error=True)

WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
HCURSOR = ctypes.c_void_p


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", wt.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON),
        ("hCursor", HCURSOR), ("hbrBackground", wt.HBRUSH), ("lpszMenuName", wt.LPCWSTR),
        ("lpszClassName", wt.LPCWSTR),
    ]


class RECT(ctypes.Structure):
    _fields_ = [("left", wt.LONG), ("top", wt.LONG), ("right", wt.LONG), ("bottom", wt.LONG)]


class MSG(ctypes.Structure):
    _fields_ = [("hwnd", wt.HWND), ("message", wt.UINT), ("wParam", wt.WPARAM),
                ("lParam", wt.LPARAM), ("time", wt.DWORD), ("pt", wt.POINT)]


class OPENFILENAMEW(ctypes.Structure):
    _fields_ = [
        ("lStructSize", wt.DWORD), ("hwndOwner", wt.HWND), ("hInstance", wt.HINSTANCE),
        ("lpstrFilter", wt.LPCWSTR), ("lpstrCustomFilter", wt.LPWSTR), ("nMaxCustFilter", wt.DWORD),
        ("nFilterIndex", wt.DWORD), ("lpstrFile", wt.LPWSTR), ("nMaxFile", wt.DWORD),
        ("lpstrFileTitle", wt.LPWSTR), ("nMaxFileTitle", wt.DWORD), ("lpstrInitialDir", wt.LPCWSTR),
        ("lpstrTitle", wt.LPCWSTR), ("Flags", wt.DWORD), ("nFileOffset", wt.WORD),
        ("nFileExtension", wt.WORD), ("lpstrDefExt", wt.LPCWSTR), ("lCustData", wt.LPARAM),
        ("lpfnHook", wt.LPARAM), ("lpTemplateName", wt.LPCWSTR), ("pvReserved", ctypes.c_void_p),
        ("dwReserved", wt.DWORD), ("FlagsEx", wt.DWORD),
    ]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wt.DWORD), ("hWnd", wt.HWND), ("uID", wt.UINT), ("uFlags", wt.UINT),
        ("uCallbackMessage", wt.UINT), ("hIcon", wt.HICON), ("szTip", wt.WCHAR * 128),
        ("dwState", wt.DWORD), ("dwStateMask", wt.DWORD), ("szInfo", wt.WCHAR * 256),
        ("uTimeout", wt.UINT), ("szInfoTitle", wt.WCHAR * 64), ("dwInfoFlags", wt.DWORD),
        ("guidItem", ctypes.c_byte * 16), ("hBalloonIcon", wt.HICON),
    ]


class BROWSEINFOW(ctypes.Structure):
    _fields_ = [
        ("hwndOwner", wt.HWND), ("pidlRoot", ctypes.c_void_p), ("pszDisplayName", wt.LPWSTR),
        ("lpszTitle", wt.LPCWSTR), ("ulFlags", wt.UINT), ("lpfn", ctypes.c_void_p),
        ("lParam", wt.LPARAM), ("iImage", ctypes.c_int),
    ]


def _bind(fn, argtypes, restype):
    fn.argtypes = argtypes
    fn.restype = restype
    return fn


RegisterClassW = _bind(user32.RegisterClassW, [ctypes.POINTER(WNDCLASSW)], wt.ATOM)
CreateWindowExW = _bind(user32.CreateWindowExW,
                        [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int,
                         ctypes.c_int, ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, ctypes.c_void_p],
                        wt.HWND)
DefWindowProcW = _bind(user32.DefWindowProcW, [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM], ctypes.c_ssize_t)
SendMessageW = _bind(user32.SendMessageW, [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM], ctypes.c_ssize_t)
MoveWindow = _bind(user32.MoveWindow, [wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.BOOL], wt.BOOL)
ShowWindow = _bind(user32.ShowWindow, [wt.HWND, ctypes.c_int], wt.BOOL)
SetFocus = _bind(user32.SetFocus, [wt.HWND], wt.HWND)
GetFocus = _bind(user32.GetFocus, [], wt.HWND)
SetWindowPos = _bind(user32.SetWindowPos, [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.UINT], wt.BOOL)
SetWindowLongW = _bind(user32.SetWindowLongW, [wt.HWND, ctypes.c_int, wt.LONG], wt.LONG)
GetWindowLongW = _bind(user32.GetWindowLongW, [wt.HWND, ctypes.c_int], wt.LONG)
GetWindowRect = _bind(user32.GetWindowRect, [wt.HWND, ctypes.POINTER(RECT)], wt.BOOL)
GetClientRect = _bind(user32.GetClientRect, [wt.HWND, ctypes.POINTER(RECT)], wt.BOOL)
GetCursorPos = _bind(user32.GetCursorPos, [ctypes.POINTER(wt.POINT)], wt.BOOL)
GetSystemMetrics = _bind(user32.GetSystemMetrics, [ctypes.c_int], ctypes.c_int)
GetMessageW = _bind(user32.GetMessageW, [ctypes.POINTER(MSG), wt.HWND, wt.UINT, wt.UINT], wt.BOOL)
TranslateMessage = _bind(user32.TranslateMessage, [ctypes.POINTER(MSG)], wt.BOOL)
DispatchMessageW = _bind(user32.DispatchMessageW, [ctypes.POINTER(MSG)], ctypes.c_ssize_t)
SetTimer = _bind(user32.SetTimer, [wt.HWND, ctypes.c_size_t, wt.UINT, ctypes.c_void_p], ctypes.c_size_t)
KillTimer = _bind(user32.KillTimer, [wt.HWND, ctypes.c_size_t], wt.BOOL)
MessageBoxW = _bind(user32.MessageBoxW, [wt.HWND, wt.LPCWSTR, wt.LPCWSTR, wt.UINT], ctypes.c_int)
LoadIconW = _bind(user32.LoadIconW, [wt.HINSTANCE, wt.LPCWSTR], wt.HICON)
LoadCursorW = _bind(user32.LoadCursorW, [wt.HINSTANCE, wt.LPCWSTR], HCURSOR)
CreateSolidBrush = _bind(gdi32.CreateSolidBrush, [wt.COLORREF], wt.HBRUSH)
CreateFontW = _bind(gdi32.CreateFontW,
                    [ctypes.c_int] * 5 + [wt.DWORD] * 8 + [wt.LPCWSTR],
                    wt.HFONT)
GetOpenFileNameW = _bind(comdlg32.GetOpenFileNameW, [ctypes.POINTER(OPENFILENAMEW)], wt.BOOL)
SHBrowseForFolderW = _bind(shell32.SHBrowseForFolderW, [ctypes.POINTER(BROWSEINFOW)], ctypes.c_void_p)
SHGetPathFromIDListW = _bind(shell32.SHGetPathFromIDListW, [ctypes.c_void_p, wt.LPWSTR], wt.BOOL)
Shell_NotifyIconW = _bind(shell32.Shell_NotifyIconW, [wt.DWORD, ctypes.POINTER(NOTIFYICONDATAW)], wt.BOOL)
CreatePopupMenu = _bind(user32.CreatePopupMenu, [], wt.HMENU)
AppendMenuW = _bind(user32.AppendMenuW, [wt.HMENU, wt.UINT, ctypes.c_size_t, wt.LPCWSTR], wt.BOOL)
TrackPopupMenu = _bind(user32.TrackPopupMenu, [wt.HMENU, wt.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.HWND, ctypes.c_void_p], wt.BOOL)
DestroyMenu = _bind(user32.DestroyMenu, [wt.HMENU], wt.BOOL)
GetModuleHandleW = _bind(kernel32.GetModuleHandleW, [wt.LPCWSTR], wt.HINSTANCE)
GetCurrentProcessId = _bind(kernel32.GetCurrentProcessId, [], wt.DWORD)
RegOpenKeyExW = _bind(advapi32.RegOpenKeyExW, [wt.HKEY, wt.LPCWSTR, wt.DWORD, wt.DWORD, ctypes.POINTER(wt.HKEY)], ctypes.c_long)
RegSetValueExW = _bind(advapi32.RegSetValueExW, [wt.HKEY, wt.LPCWSTR, wt.DWORD, wt.DWORD, ctypes.c_void_p, wt.DWORD], ctypes.c_long)
RegDeleteValueW = _bind(advapi32.RegDeleteValueW, [wt.HKEY, wt.LPCWSTR], ctypes.c_long)
RegCloseKey = _bind(advapi32.RegCloseKey, [wt.HKEY], ctypes.c_long)
CoTaskMemFree = _bind(ole32.CoTaskMemFree, [ctypes.c_void_p], None)


# ---------------------------------------------------------------------------
# libvlc 封装
# ---------------------------------------------------------------------------
VLC_STATE = {0: "就绪", 1: "打开中", 2: "缓冲中", 3: "播放中", 4: "已暂停", 5: "已停止", 6: "已结束", 7: "错误"}
VLC_ENDED, VLC_PLAYING, VLC_PAUSED, VLC_ERROR = 6, 3, 4, 7


def find_vlc_dir():
    candidates = []
    if os.environ.get("VLC_DIR"):
        candidates.append(os.environ["VLC_DIR"])
    base = os.path.dirname(os.path.abspath(sys.argv[0]))
    candidates += [os.path.join(base, "vlc"), os.path.join(base, "VLC"),
                   r"C:\Program Files\VideoLAN\VLC", r"C:\Program Files (x86)\VideoLAN\VLC"]
    for c in candidates:
        if c and os.path.isfile(os.path.join(c, "libvlc.dll")):
            return c
    return None


class VlcPlayer:
    def __init__(self, vlc_dir):
        self.dir = vlc_dir
        if hasattr(os, "add_dll_directory"):
            self._dll_ctx = os.add_dll_directory(vlc_dir)
        else:
            self._dll_ctx = None
        ctypes.CDLL(os.path.join(vlc_dir, "libvlccore.dll"))
        L = ctypes.CDLL(os.path.join(vlc_dir, "libvlc.dll"))
        self.lib = L

        L.libvlc_get_version.restype = ctypes.c_char_p
        L.libvlc_new.argtypes = [ctypes.c_int, ctypes.POINTER(ctypes.c_char_p)]
        L.libvlc_new.restype = ctypes.c_void_p
        L.libvlc_release.argtypes = [ctypes.c_void_p]
        L.libvlc_media_new_path.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        L.libvlc_media_new_path.restype = ctypes.c_void_p
        L.libvlc_media_add_option.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        L.libvlc_media_release.argtypes = [ctypes.c_void_p]
        L.libvlc_media_player_new_from_media.argtypes = [ctypes.c_void_p]
        L.libvlc_media_player_new_from_media.restype = ctypes.c_void_p
        L.libvlc_media_player_release.argtypes = [ctypes.c_void_p]
        L.libvlc_media_player_set_hwnd.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        L.libvlc_media_player_play.argtypes = [ctypes.c_void_p]
        L.libvlc_media_player_play.restype = ctypes.c_int
        L.libvlc_media_player_pause.argtypes = [ctypes.c_void_p]
        L.libvlc_media_player_stop.argtypes = [ctypes.c_void_p]
        L.libvlc_media_player_get_state.argtypes = [ctypes.c_void_p]
        L.libvlc_media_player_get_state.restype = ctypes.c_int
        L.libvlc_media_player_get_length.argtypes = [ctypes.c_void_p]
        L.libvlc_media_player_get_length.restype = ctypes.c_int64
        L.libvlc_media_player_get_time.argtypes = [ctypes.c_void_p]
        L.libvlc_media_player_get_time.restype = ctypes.c_int64
        L.libvlc_media_player_set_position.argtypes = [ctypes.c_void_p, ctypes.c_float]
        L.libvlc_audio_set_volume.argtypes = [ctypes.c_void_p, ctypes.c_int]

        opts = [b"--no-video-title-show", b"--no-qt-privacy-ask", b"--no-one-instance",
                b"--no-osd", b"--no-metadata-network-access"]
        arr = (ctypes.c_char_p * len(opts))(*opts)
        self.inst = L.libvlc_new(len(opts), arr)
        if not self.inst:
            raise RuntimeError("libvlc 初始化失败")
        self.version = L.libvlc_get_version().decode("utf-8", "replace")
        self.mp = None
        self.media = None

    def stop(self):
        if self.mp:
            self.lib.libvlc_media_player_stop(self.mp)
            self.lib.libvlc_media_player_release(self.mp)
            self.mp = None
        if self.media:
            self.lib.libvlc_media_release(self.media)
            self.media = None

    def play(self, path, hwnd, volume=1.0):
        self.stop()
        media = self.lib.libvlc_media_new_path(self.inst, path.encode("utf-8"))
        if not media:
            raise RuntimeError("无法打开媒体文件: " + path)
        self.media = media
        self.lib.libvlc_media_add_option(media, b":no-video-title-show")
        mp = self.lib.libvlc_media_player_new_from_media(media)
        if not mp:
            raise RuntimeError("无法创建播放器实例")
        self.mp = mp
        if hwnd:
            self.lib.libvlc_media_player_set_hwnd(mp, ctypes.c_void_p(hwnd))
        self.set_volume(volume)
        self.lib.libvlc_media_player_play(mp)

    def toggle_pause(self):
        if not self.mp:
            return
        st = self.state()
        if st == VLC_PLAYING:
            self.lib.libvlc_media_player_pause(self.mp)
        elif st == VLC_PAUSED:
            self.lib.libvlc_media_player_play(self.mp)

    def state(self):
        return self.lib.libvlc_media_player_get_state(self.mp) if self.mp else 5

    def length_ms(self):
        return int(self.lib.libvlc_media_player_get_length(self.mp)) if self.mp else 0

    def time_ms(self):
        return int(self.lib.libvlc_media_player_get_time(self.mp)) if self.mp else 0

    def seek_ratio(self, ratio):
        if self.mp:
            self.lib.libvlc_media_player_set_position(self.mp, float(max(0.0, min(1.0, ratio))))

    def set_volume(self, vol):
        if self.mp:
            self.lib.libvlc_audio_set_volume(self.mp, int(max(0.0, min(2.0, vol)) * 100))

    def close(self):
        self.stop()
        if self.inst:
            self.lib.libvlc_release(self.inst)
            self.inst = None
        if self._dll_ctx:
            self._dll_ctx.close()
            self._dll_ctx = None


# ---------------------------------------------------------------------------
# Win32 控件辅助
# ---------------------------------------------------------------------------
def set_text(hwnd, text):
    buf = ctypes.create_unicode_buffer(str(text))
    SendMessageW(hwnd, WM_SETTEXT, 0, ctypes.addressof(buf))


def get_text(hwnd):
    n = SendMessageW(hwnd, WM_GETTEXTLENGTH, 0, 0)
    buf = ctypes.create_unicode_buffer(n + 1)
    SendMessageW(hwnd, WM_GETTEXT, n + 1, ctypes.addressof(buf))
    return buf.value


def _lparam_wstr(text):
    buf = ctypes.create_unicode_buffer(str(text))
    return ctypes.addressof(buf), buf


class Control:
    def __init__(self, parent, cls, text, x, y, w, h, cid, style=0, exstyle=0, font=None):
        self.id = cid
        self.hwnd = CreateWindowExW(exstyle, cls, text, WS_CHILD | WS_VISIBLE | style,
                                    x, y, w, h, parent, wt.HMENU(cid), None, None)
        if not self.hwnd:
            raise RuntimeError("创建控件失败: " + cls)
        if font:
            SendMessageW(self.hwnd, WM_SETFONT, wt.WPARAM(font), 1)

    def text(self):
        return get_text(self.hwnd)

    def set_text(self, t):
        set_text(self.hwnd, t)

    def checked(self):
        return SendMessageW(self.hwnd, BM_GETCHECK, 0, 0) == BST_CHECKED

    def set_checked(self, val):
        SendMessageW(self.hwnd, BM_SETCHECK, BST_CHECKED if val else BST_UNCHECKED, 0)

    def move(self, x, y, w, h):
        MoveWindow(self.hwnd, x, y, w, h, True)

    def show(self, visible):
        ShowWindow(self.hwnd, SW_SHOW if visible else SW_HIDE)

    def pos(self):
        return SendMessageW(self.hwnd, TBM_GETPOS, 0, 0)

    def set_pos(self, v):
        SendMessageW(self.hwnd, TBM_SETPOS, 1, v)


class ListCtrl(Control):
    def add(self, text):
        lp, _ = _lparam_wstr(text)
        return SendMessageW(self.hwnd, LB_ADDSTRING, 0, lp)

    def clear(self):
        SendMessageW(self.hwnd, LB_RESETCONTENT, 0, 0)

    def count(self):
        return SendMessageW(self.hwnd, LB_GETCOUNT, 0, 0)

    def cur_sel(self):
        return SendMessageW(self.hwnd, LB_GETCURSEL, 0, 0)

    def set_cur_sel(self, idx):
        SendMessageW(self.hwnd, LB_SETCURSEL, idx, 0)

    def item_text(self, idx):
        n = SendMessageW(self.hwnd, LB_GETTEXTLEN, idx, 0)
        buf = ctypes.create_unicode_buffer(n + 1)
        SendMessageW(self.hwnd, LB_GETTEXT, idx, ctypes.addressof(buf))
        return buf.value


class ComboCtrl(Control):
    def add(self, text):
        lp, _ = _lparam_wstr(text)
        return SendMessageW(self.hwnd, CB_ADDSTRING, 0, lp)

    def cur_sel(self):
        return SendMessageW(self.hwnd, CB_GETCURSEL, 0, 0)

    def set_cur_sel(self, idx):
        SendMessageW(self.hwnd, CB_SETCURSEL, idx, 0)

    def item_text(self, idx):
        n = SendMessageW(self.hwnd, CB_GETLBTEXTLEN, idx, 0)
        buf = ctypes.create_unicode_buffer(n + 1)
        SendMessageW(self.hwnd, CB_GETLBTEXT, idx, ctypes.addressof(buf))
        return buf.value


# ---------------------------------------------------------------------------
# 主应用
# ---------------------------------------------------------------------------
APP_NAME = "Win7 多功能视频循环 / 定时播放器"
BASE_DIR = os.path.dirname(os.path.abspath(sys.argv[0]))
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
VIDEO_EXTS = (".mp4", ".avi", ".mkv", ".wmv", ".mov", ".flv", ".ts", ".m2ts", ".mpg",
              ".mpeg", ".3gp", ".rmvb", ".rm", ".asf", ".webm", ".m4v", ".vob")

MODES = ["顺序连续播放（播完停止）", "列表循环（连续循环）", "单视频循环",
         "随机连续播放", "随机循环"]
MODE_SEQUENCE, MODE_LOOP_ALL, MODE_LOOP_ONE, MODE_SHUFFLE, MODE_SHUFFLE_LOOP = range(5)

ID = dict(
    play=101, stop=102, prev=103, next=104, fullscreen=105, topmost=106,
    volume=107, mute=108, status=109, progress=110,
    add_files=111, add_folder=112, del_item=113, move_up=114, move_down=115,
    clear=116, load_list=117, save_list=118, playlist=119,
    mode=120, per_video=121, autostart=122, note=123,
    start_enable=124, start_time=125, stop_enable=126, stop_time=127,
    duration_min=128, hide_on_start=129,
    tray_restore=201, tray_play=202, tray_stop=203, tray_full=204, tray_exit=205,
)


def parse_datetime(text):
    text = text.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.datetime.strptime(text, fmt)
        except ValueError:
            pass
    return None


def fmt_time(ms):
    s = int(max(0, ms) / 1000)
    return "%02d:%02d:%02d" % (s // 3600, (s % 3600) // 60, s % 60)


def fmt_dt(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def set_autostart(enabled):
    key = wt.HKEY()
    if RegOpenKeyExW(wt.HKEY_CURRENT_USER, REG_RUN_KEY, 0, 0x0002, ctypes.byref(key)) != 0:
        return False
    try:
        if enabled:
            script = os.path.abspath(sys.argv[0])
            pyw = sys.executable
            if os.path.basename(pyw).lower() == "python.exe":
                pyw = os.path.join(os.path.dirname(pyw), "pythonw.exe")
            cmd = ('"%s" "%s"\x00' % (pyw, script)).encode("utf-16-le")
            rc = RegSetValueExW(key, REG_RUN_NAME, 0, 1, cmd, len(cmd))
        else:
            rc = RegDeleteValueW(key, REG_RUN_NAME)
            if rc == 2:
                rc = 0
        return rc == 0
    finally:
        RegCloseKey(key)


class App:
    def __init__(self):
        self.hwnd = None
        self.ctl = {}
        self.vlc = None
        self.font = None
        self.cfg = self.load_config()
        self.playlist = list(self.cfg.get("playlist", []))
        self.index = -1
        self.active = False
        self.fullscreen = False
        self.saved_style = 0
        self.saved_rect = RECT()
        self.tray_added = False
        self.muted = False
        self.started_once = False
        self.session_start = None
        self.shuffle_order = []
        self.fired_start = None
        self.fired_stop = None

    # ---------------- 配置 ----------------
    def load_config(self):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def save_config(self):
        cfg = {
            "playlist": self.playlist,
            "mode": self.ctl[ID["mode"]].cur_sel(),
            "per_video_sec": self.ctl[ID["per_video"]].text().strip(),
            "start_enable": self.ctl[ID["start_enable"]].checked(),
            "start_time": self.ctl[ID["start_time"]].text().strip(),
            "stop_enable": self.ctl[ID["stop_enable"]].checked(),
            "stop_time": self.ctl[ID["stop_time"]].text().strip(),
            "duration_min": self.ctl[ID["duration_min"]].text().strip(),
            "volume": round(self.ctl[ID["volume"]].pos() / 100.0, 2),
            "topmost": self.ctl[ID["topmost"]].checked(),
            "hide_on_start": self.ctl[ID["hide_on_start"]].checked(),
            "autostart": self.ctl[ID["autostart"]].checked(),
        }
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(cfg, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    # ---------------- 窗口与控件 ----------------
    def create(self):
        h_inst = GetModuleHandleW(None)
        wc = WNDCLASSW()
        wc.style = 0
        self._wndproc = WNDPROC(self.wnd_proc)
        wc.lpfnWndProc = self._wndproc
        wc.hInstance = h_inst
        wc.hIcon = LoadIconW(None, wt.LPCWSTR(IDI_APPLICATION))
        wc.hCursor = LoadCursorW(None, wt.LPCWSTR(IDC_ARROW))
        wc.hbrBackground = CreateSolidBrush(0xF2F2F2)
        wc.lpszClassName = "Win7VideoLoopPlayerClass"
        RegisterClassW(ctypes.byref(wc))
        sw, sh = GetSystemMetrics(0), GetSystemMetrics(1)
        self.scale = max(0.65, min(1.0, (sw - 30) / 1000.0, (sh - 80) / 720.0))
        font_px = max(11, int(round(13 * self.scale)))
        self.font = CreateFontW(-font_px, 0, 0, 0, 400, 0, 0, 0, 134, 0, 0, 0, 0, "Microsoft YaHei")
        self.black_brush = CreateSolidBrush(0x000000)
        ww, wh = int(1000 * self.scale), int(720 * self.scale)
        wx = max(0, (sw - ww) // 2)
        wy = max(0, (sh - wh - 40) // 2)
        self.hwnd = CreateWindowExW(0, wc.lpszClassName, APP_NAME,
                                    WS_OVERLAPPEDWINDOW | WS_CLIPCHILDREN,
                                    wx, wy, ww, wh, None, None, h_inst, None)
        if not self.hwnd:
            raise RuntimeError("创建主窗口失败")
        self.build_ui()
        self.apply_config()
        self.refresh_list()
        self.add_tray()
        ShowWindow(self.hwnd, SW_SHOW)
        if self.cfg.get("hide_on_start"):
            ShowWindow(self.hwnd, SW_MINIMIZE)
        SetTimer(self.hwnd, 1, 250, None)

    def ctrl(self, cls, text, x, y, w, h, cid, style=0, exstyle=0):
        c = Control(self.hwnd, cls, text, x, y, w, h, cid, style, exstyle, self.font)
        self.ctl[cid] = c
        return c

    def build_ui(self):
        G = ID
        s = self.scale
        S = lambda v: int(round(v * s))
        # 视频显示区（libvlc 视频输出嵌入此处，黑色背景）
        self.video_hwnd = CreateWindowExW(0, "STATIC", "", WS_CHILD | WS_VISIBLE,
                                          S(12), S(12), S(976), S(270), self.hwnd, wt.HMENU(900), None, None)

        # 播放控制行
        self.ctrl("BUTTON", "播放 / 暂停", S(12), S(290), S(88), S(30), G["play"])
        self.ctrl("BUTTON", "停止", S(104), S(290), S(56), S(30), G["stop"])
        self.ctrl("BUTTON", "上一个", S(164), S(290), S(62), S(30), G["prev"])
        self.ctrl("BUTTON", "下一个", S(230), S(290), S(62), S(30), G["next"])
        self.ctrl("BUTTON", "全屏", S(296), S(290), S(56), S(30), G["fullscreen"])
        self.ctrl("BUTTON", "置顶", S(356), S(290), S(56), S(30), G["topmost"], BS_AUTOCHECKBOX)
        self.ctrl("STATIC", "音量", S(420), S(295), S(30), S(20), G["note"])
        v = self.ctrl("msctls_trackbar32", "", S(452), S(290), S(130), S(30), G["volume"], TBS_HORZ)
        SendMessageW(v.hwnd, TBM_SETRANGE, 1, (200 << 16) | 0)
        self.ctrl("BUTTON", "静音", S(588), S(290), S(56), S(30), G["mute"])
        self.ctrl("STATIC", "就绪 | 00:00:00 / 00:00:00", S(650), S(295), S(338), S(20), G["status"])

        p = self.ctrl("msctls_trackbar32", "", S(12), S(328), S(976), S(20), G["progress"], TBS_HORZ)
        SendMessageW(p.hwnd, TBM_SETRANGE, 1, (1000 << 16) | 0)

        # 播放列表工具条
        self.ctrl("BUTTON", "添加文件", S(12), S(352), S(70), S(26), G["add_files"])
        self.ctrl("BUTTON", "添加文件夹", S(86), S(352), S(78), S(26), G["add_folder"])
        self.ctrl("BUTTON", "删除", S(168), S(352), S(42), S(26), G["del_item"])
        self.ctrl("BUTTON", "上移", S(214), S(352), S(42), S(26), G["move_up"])
        self.ctrl("BUTTON", "下移", S(260), S(352), S(42), S(26), G["move_down"])
        self.ctrl("BUTTON", "清空", S(306), S(352), S(42), S(26), G["clear"])
        self.ctrl("BUTTON", "载入列表", S(352), S(352), S(62), S(26), G["load_list"])
        self.ctrl("BUTTON", "保存列表", S(418), S(352), S(62), S(26), G["save_list"])
        self.ctl[G["playlist"]] = ListCtrl(self.hwnd, "LISTBOX", "", S(12), S(382), S(470), S(296),
                                           G["playlist"], LBS_NOTIFY | WS_VSCROLL | WS_BORDER,
                                           WS_EX_CLIENTEDGE, self.font)

        # 播放设置组
        self.ctrl("BUTTON", "播放模式", S(492), S(352), S(496), S(140), 300, BS_GROUPBOX)
        self.ctrl("STATIC", "循环 / 顺序模式：", S(504), S(378), S(118), S(20), 301)
        cb = ComboCtrl(self.hwnd, "COMBOBOX", "", S(628), S(374), S(348), S(24), G["mode"],
                       CBS_DROPDOWNLIST | CBS_HASSTRINGS | WS_VSCROLL, font=self.font)
        self.ctl[G["mode"]] = cb
        for m in MODES:
            cb.add(m)
        cb.set_cur_sel(1)
        self.ctrl("STATIC", "单视频限时(秒,0=播完)：", S(504), S(414), S(156), S(20), 302)
        self.ctrl("EDIT", "0", S(668), S(410), S(180), S(22), G["per_video"], ES_AUTOHSCROLL, WS_EX_CLIENTEDGE)
        self.ctrl("STATIC", "快捷键：空格 播放/暂停 | F11 全屏 | Esc 退出 | ←→ 切换",
                  S(504), S(446), S(470), S(20), 303)
        self.ctrl("BUTTON", "开机自动运行", S(504), S(468), S(120), S(20), G["autostart"], BS_AUTOCHECKBOX)
        self.ctrl("BUTTON", "", S(630), S(468), S(16), S(20), G["hide_on_start"], BS_AUTOCHECKBOX)
        self.ctrl("STATIC", "启动后自动最小化", S(650), S(468), S(140), S(20), 304)

        # 定时设置组
        self.ctrl("BUTTON", "定时设置", S(492), S(498), S(496), S(180), 400, BS_GROUPBOX)
        self.ctrl("BUTTON", "定时开始：", S(504), S(520), S(80), S(20), G["start_enable"], BS_AUTOCHECKBOX)
        self.ctrl("EDIT", "", S(588), S(518), S(388), S(22), G["start_time"], ES_AUTOHSCROLL, WS_EX_CLIENTEDGE)
        self.ctrl("BUTTON", "定时停止：", S(504), S(552), S(80), S(20), G["stop_enable"], BS_AUTOCHECKBOX)
        self.ctrl("EDIT", "", S(588), S(550), S(388), S(22), G["stop_time"], ES_AUTOHSCROLL, WS_EX_CLIENTEDGE)
        self.ctrl("STATIC", "本次播放时长(分钟,0=不限)：", S(504), S(584), S(166), S(20), 402)
        self.ctrl("EDIT", "0", S(678), S(582), S(180), S(22), G["duration_min"], ES_AUTOHSCROLL, WS_EX_CLIENTEDGE)
        self.ctrl("STATIC", "时间格式：YYYY-MM-DD HH:MM:SS（如 2026-12-31 20:00:00）",
                  S(504), S(614), S(470), S(20), 403)
        self.ctrl("STATIC", "定时开始/停止可同时启用；到点自动执行并保存配置。",
                  S(504), S(638), S(470), S(20), 404)

    def apply_config(self):
        c = self.cfg
        G = ID
        mode = int(c.get("mode", 1))
        if 0 <= mode < len(MODES):
            self.ctl[G["mode"]].set_cur_sel(mode)
        self.ctl[G["per_video"]].set_text(str(c.get("per_video_sec", 0)))
        now = datetime.datetime.now()
        start_dt = parse_datetime(str(c.get("start_time", "")))
        start_on = bool(c.get("start_enable", False)) and start_dt is not None and start_dt > now - datetime.timedelta(minutes=5)
        self.ctl[G["start_enable"]].set_checked(start_on)
        default_start = (now + datetime.timedelta(minutes=2)).replace(second=0)
        self.ctl[G["start_time"]].set_text(fmt_dt(start_dt) if start_dt else str(c.get("start_time", "")) or fmt_dt(default_start))
        stop_dt = parse_datetime(str(c.get("stop_time", "")))
        stop_on = bool(c.get("stop_enable", False)) and stop_dt is not None and stop_dt > now - datetime.timedelta(minutes=5)
        self.ctl[G["stop_enable"]].set_checked(stop_on)
        default_stop = (now + datetime.timedelta(hours=2)).replace(second=0)
        self.ctl[G["stop_time"]].set_text(fmt_dt(stop_dt) if stop_dt else str(c.get("stop_time", "")) or fmt_dt(default_stop))
        self.ctl[G["duration_min"]].set_text(str(c.get("duration_min", 0)))
        self.ctl[G["volume"]].set_pos(int(max(0, min(2.0, float(c.get("volume", 1.0)))) * 100))
        self.ctl[G["topmost"]].set_checked(False)
        self.ctl[G["hide_on_start"]].set_checked(bool(c.get("hide_on_start", False)))
        self.ctl[G["autostart"]].set_checked(bool(c.get("autostart", False)))

    # ---------------- 托盘 ----------------
    def add_tray(self):
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = self.hwnd
        nid.uID = 1
        nid.uFlags = NIF_ICON | NIF_MESSAGE | NIF_TIP
        nid.uCallbackMessage = WM_TRAY
        nid.hIcon = LoadIconW(None, wt.LPCWSTR(IDI_APPLICATION))
        nid.szTip = APP_NAME
        self.tray_added = Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid)) != 0

    def remove_tray(self):
        if self.tray_added:
            nid = NOTIFYICONDATAW()
            nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
            nid.hWnd = self.hwnd
            nid.uID = 1
            Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
            self.tray_added = False

    def show_tray_menu(self):
        menu = CreatePopupMenu()
        G = ID
        AppendMenuW(menu, MF_STRING, G["tray_restore"], "显示主窗口")
        AppendMenuW(menu, MF_STRING, G["tray_play"], "播放 / 暂停")
        AppendMenuW(menu, MF_STRING, G["tray_stop"], "停止播放")
        AppendMenuW(menu, MF_STRING, G["tray_full"], "全屏 / 退出全屏")
        AppendMenuW(menu, MF_SEPARATOR, 0, None)
        AppendMenuW(menu, MF_STRING, G["tray_exit"], "退出程序")
        pt = wt.POINT()
        GetCursorPos(ctypes.byref(pt))
        cmd = TrackPopupMenu(menu, TPM_LEFTALIGN | TPM_RETURNCMD, pt.x, pt.y, 0, self.hwnd, None)
        DestroyMenu(menu)
        if cmd:
            self.handle_command(cmd, 0)

    # ---------------- 列表操作 ----------------
    def refresh_list(self):
        lb = self.ctl[ID["playlist"]]
        lb.clear()
        for p in self.playlist:
            lb.add(os.path.basename(p))
        if 0 <= self.index < len(self.playlist):
            lb.set_cur_sel(self.index)

    def add_paths(self, paths):
        added = 0
        for p in paths:
            p = os.path.abspath(p)
            if os.path.isfile(p) and p.lower().endswith(VIDEO_EXTS) and p not in self.playlist:
                self.playlist.append(p)
                added += 1
        self.refresh_list()
        if added and self.index < 0:
            self.index = 0
        self.set_status("已添加 %d 个视频，共 %d 个" % (added, len(self.playlist)))
        self.save_config()

    def select_files(self):
        buf = ctypes.create_unicode_buffer(65536)
        ofn = OPENFILENAMEW()
        ofn.lStructSize = ctypes.sizeof(OPENFILENAMEW)
        ofn.hwndOwner = self.hwnd
        ofn.lpstrFilter = "视频文件|*.mp4;*.avi;*.mkv;*.wmv;*.mov;*.flv;*.ts;*.m2ts;*.mpg;*.mpeg;*.rmvb;*.webm;*.3gp;*.m4v|所有文件|*.*"
        ofn.lpstrFile = buf
        ofn.nMaxFile = 65536
        ofn.lpstrTitle = "选择要播放的视频（可多选）"
        ofn.Flags = OFN_FILEMUSTEXIST | OFN_HIDEREADONLY | OFN_ALLOWMULTISELECT | OFN_EXPLORER
        if not GetOpenFileNameW(ctypes.byref(ofn)):
            return
        raw = buf.value.split("\x00")
        if len(raw) > 1 and raw[1]:
            folder = raw[0]
            paths = [os.path.join(folder, x) for x in raw[1:] if x]
        else:
            paths = [raw[0]] if raw[0] else []
        self.add_paths(paths)

    def select_folder(self):
        bi = BROWSEINFOW()
        bi.hwndOwner = self.hwnd
        bi.lpszTitle = "选择视频文件夹（递归扫描）"
        bi.ulFlags = 0x00000040
        pidl = SHBrowseForFolderW(ctypes.byref(bi))
        if not pidl:
            return
        out = ctypes.create_unicode_buffer(1024)
        ok = SHGetPathFromIDListW(pidl, out)
        CoTaskMemFree(pidl)
        if not ok:
            return
        paths = []
        for root, _dirs, files in os.walk(out.value):
            for name in sorted(files):
                if name.lower().endswith(VIDEO_EXTS):
                    paths.append(os.path.join(root, name))
        paths.sort()
        self.add_paths(paths)

    def load_list_file(self):
        buf = ctypes.create_unicode_buffer(1024)
        ofn = OPENFILENAMEW()
        ofn.lStructSize = ctypes.sizeof(OPENFILENAMEW)
        ofn.hwndOwner = self.hwnd
        ofn.lpstrFilter = "播放列表|*.json;*.txt|所有文件|*.*"
        ofn.lpstrFile = buf
        ofn.nMaxFile = 1024
        ofn.lpstrTitle = "载入播放列表"
        ofn.Flags = OFN_FILEMUSTEXIST | OFN_HIDEREADONLY
        if not GetOpenFileNameW(ctypes.byref(ofn)):
            return
        try:
            with open(buf.value, "r", encoding="utf-8") as f:
                data = json.load(f)
            items = data.get("playlist", []) if isinstance(data, dict) else data
            self.playlist = [os.path.abspath(p) for p in items if isinstance(p, str) and os.path.isfile(p)]
            self.index = 0 if self.playlist else -1
            self.refresh_list()
            self.set_status("已载入 %d 个视频" % len(self.playlist))
            self.save_config()
        except Exception as e:
            self.message_box("载入失败：%s" % e, "错误", MB_ICONERROR)

    def save_list_file(self):
        path = os.path.join(BASE_DIR, "playlist.json")
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"playlist": self.playlist}, f, ensure_ascii=False, indent=2)
            self.set_status("播放列表已保存至 " + path)
        except Exception as e:
            self.message_box("保存失败：%s" % e, "错误", MB_ICONERROR)

    def message_box(self, text, title="提示", flags=MB_OK | MB_ICONWARNING):
        MessageBoxW(self.hwnd, text, title, flags)

    def set_status(self, text):
        self.ctl[ID["status"]].set_text(text)

    # ---------------- 播放控制 ----------------
    def start_play(self, idx=None, reset_session=True):
        if not self.playlist:
            self.set_status("播放列表为空，请先添加视频")
            return False
        if idx is None:
            idx = self.index if 0 <= self.index < len(self.playlist) else 0
        self.index = idx
        path = self.playlist[idx]
        if not os.path.isfile(path):
            self.set_status("文件不存在：" + path)
            return False
        vol = 0.0 if self.muted else self.ctl[ID["volume"]].pos() / 100.0
        try:
            self.vlc.play(path, self.video_hwnd, vol)
        except Exception as e:
            self.set_status("播放失败：" + str(e))
            return False
        self.active = True
        self.started_once = True
        if reset_session:
            self.session_start = datetime.datetime.now()
        self.ctl[ID["playlist"]].set_cur_sel(idx)
        self.set_status("正在播放 (%d/%d)：%s" % (idx + 1, len(self.playlist), os.path.basename(path)))
        return True

    def stop_play(self):
        self.active = False
        if self.vlc:
            self.vlc.stop()
        self.ctl[ID["progress"]].set_pos(0)
        self.set_status("已停止 | 共 %d 个视频" % len(self.playlist))

    def next_index(self, finished=False):
        n = len(self.playlist)
        if n == 0:
            return -1
        mode = self.ctl[ID["mode"]].cur_sel()
        cur = self.index
        if mode == MODE_LOOP_ONE and finished:
            return cur
        if mode in (MODE_SHUFFLE, MODE_SHUFFLE_LOOP):
            if cur not in self.shuffle_order:
                others = [i for i in range(n) if i != cur]
                random.shuffle(others)
                self.shuffle_order = [cur] + others
            try:
                pos = self.shuffle_order.index(cur)
            except ValueError:
                pos = -1
            if pos + 1 < len(self.shuffle_order):
                return self.shuffle_order[pos + 1]
            if mode == MODE_SHUFFLE_LOOP or not finished:
                others = [i for i in range(n) if i != cur]
                random.shuffle(others)
                self.shuffle_order = [cur] + others
                return self.shuffle_order[1] if others else cur
            return -1
        nxt = cur + 1
        if nxt < n:
            return nxt
        if mode == MODE_LOOP_ALL or not finished:
            return 0
        return -1

    def on_item_finished(self):
        nxt = self.next_index(finished=True)
        if nxt >= 0:
            self.start_play(nxt, reset_session=False)
        else:
            self.stop_play()
            self.set_status("列表播放完毕")

    def step(self, direction):
        if not self.playlist:
            return
        idx = self.next_index(finished=False)
        if direction < 0:
            idx = (self.index - 1) % len(self.playlist)
        self.start_play(idx, reset_session=False)

    def toggle_fullscreen(self):
        if not self.fullscreen:
            GetWindowRect(self.hwnd, ctypes.byref(self.saved_rect))
            self.saved_style = GetWindowLongW(self.hwnd, GWL_STYLE)
            for c in self.ctl.values():
                c.show(False)
            SetWindowLongW(self.hwnd, GWL_STYLE, WS_POPUP | WS_VISIBLE | WS_CLIPCHILDREN)
            sw, sh = GetSystemMetrics(0), GetSystemMetrics(1)
            SetWindowPos(self.hwnd, wt.HWND(0), 0, 0, sw, sh, SWP_SHOWWINDOW | SWP_FRAMECHANGED)
            MoveWindow(self.video_hwnd, 0, 0, sw, sh, True)
            self.fullscreen = True
        else:
            SetWindowLongW(self.hwnd, GWL_STYLE, self.saved_style)
            for c in self.ctl.values():
                c.show(True)
            r = self.saved_rect
            SetWindowPos(self.hwnd, wt.HWND(0), r.left, r.top,
                         r.right - r.left, r.bottom - r.top, SWP_SHOWWINDOW | SWP_FRAMECHANGED)
            self.fullscreen = False
            self.relayout()

    def relayout(self):
        rc = RECT()
        GetClientRect(self.hwnd, ctypes.byref(rc))
        s = self.scale
        MoveWindow(self.video_hwnd, int(12 * s), int(12 * s),
                   max(100, rc.right - int(24 * s)), int(270 * s), True)

    # ---------------- 定时逻辑 ----------------
    def check_timers(self, now):
        G = ID
        if not self.started_once and self.ctl[G["start_enable"]].checked():
            dt = parse_datetime(self.ctl[G["start_time"]].text())
            if dt and now >= dt and self.fired_start != dt:
                self.fired_start = dt
                if now - dt < datetime.timedelta(minutes=5):
                    self.set_status("到达定时开始时间，启动播放")
                    self.start_play(0, reset_session=True)
                else:
                    self.set_status("定时开始时间已过期，已跳过")
                self.save_config()
        if self.ctl[G["stop_enable"]].checked():
            dt = parse_datetime(self.ctl[G["stop_time"]].text())
            if dt and now >= dt and self.fired_stop != dt:
                self.fired_stop = dt
                if now - dt < datetime.timedelta(minutes=5):
                    self.stop_play()
                    self.set_status("到达定时停止时间，已停止播放")
                else:
                    self.set_status("定时停止时间已过期，已跳过")
                self.save_config()
        dur = self.ctl[G["duration_min"]].text().strip()
        if self.active and dur.isdigit() and int(dur) > 0 and self.session_start:
            if (now - self.session_start).total_seconds() >= int(dur) * 60:
                self.stop_play()
                self.set_status("达到设定播放时长 %s 分钟，已停止" % dur)
        secs = self.ctl[G["per_video"]].text().strip()
        if self.active and secs.isdigit() and int(secs) > 0:
            if self.vlc.time_ms() >= int(secs) * 1000:
                self.on_item_finished()

    def on_tick(self):
        now = datetime.datetime.now()
        if self.vlc and self.active:
            st = self.vlc.state()
            if st == VLC_ENDED or st == VLC_ERROR:
                self.on_item_finished()
            else:
                length = self.vlc.length_ms()
                pos = self.vlc.time_ms()
                self.ctl[ID["progress"]].set_pos(int(pos * 1000 / length) if length > 0 else 0)
                label = "播放中" if st == VLC_PLAYING else VLC_STATE.get(st, "未知")
                if 0 <= self.index < len(self.playlist):
                    label += " (%d/%d) %s | %s / %s" % (
                        self.index + 1, len(self.playlist),
                        os.path.basename(self.playlist[self.index]), fmt_time(pos), fmt_time(length))
                self.set_status(label)
        elif self.ctl[ID["start_enable"]].checked() and not self.started_once:
            dt = parse_datetime(self.ctl[ID["start_time"]].text())
            if dt:
                left = max(0, int((dt - now).total_seconds()))
                self.set_status("距离定时开始还有 %02d:%02d:%02d | 共 %d 个视频" %
                                (left // 3600, left % 3600 // 60, left % 60, len(self.playlist)))
        self.check_timers(now)

    # ---------------- 消息处理 ----------------
    def handle_command(self, cid, lparam):
        G = ID
        hi = (lparam >> 16) & 0xFFFF
        if cid == G["play"]:
            if not self.active:
                self.start_play()
            else:
                self.vlc.toggle_pause()
        elif cid == G["stop"]:
            self.stop_play()
        elif cid == G["prev"]:
            self.step(-1)
        elif cid == G["next"]:
            self.step(1)
        elif cid == G["fullscreen"]:
            self.toggle_fullscreen()
        elif cid == G["topmost"]:
            SetWindowPos(self.hwnd, HWND_TOPMOST if self.ctl[G["topmost"]].checked() else HWND_NOTOPMOST,
                         0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE)
        elif cid == G["mute"]:
            self.muted = not self.muted
            self.vlc.set_volume(0.0 if self.muted else self.ctl[G["volume"]].pos() / 100.0)
            self.ctl[G["mute"]].set_text("取消静音" if self.muted else "静音")
        elif cid == G["add_files"]:
            self.select_files()
        elif cid == G["add_folder"]:
            self.select_folder()
        elif cid == G["del_item"]:
            idx = self.ctl[G["playlist"]].cur_sel()
            if 0 <= idx < len(self.playlist):
                self.playlist.pop(idx)
                self.index = min(self.index, len(self.playlist) - 1)
                self.refresh_list()
                self.save_config()
        elif cid == G["move_up"] or cid == G["move_down"]:
            idx = self.ctl[G["playlist"]].cur_sel()
            d = -1 if cid == G["move_up"] else 1
            j = idx + d
            if 0 <= idx < len(self.playlist) and 0 <= j < len(self.playlist):
                self.playlist[idx], self.playlist[j] = self.playlist[j], self.playlist[idx]
                if self.index == idx:
                    self.index = j
                elif self.index == j:
                    self.index = idx
                self.refresh_list()
                self.save_config()
        elif cid == G["clear"]:
            self.stop_play()
            self.playlist = []
            self.index = -1
            self.refresh_list()
            self.save_config()
        elif cid == G["load_list"]:
            self.load_list_file()
        elif cid == G["save_list"]:
            self.save_list_file()
        elif cid == G["playlist"] and hi == 2:  # LBN_DBLCLK
            idx = self.ctl[G["playlist"]].cur_sel()
            if 0 <= idx < len(self.playlist):
                self.start_play(idx)
        elif cid == G["autostart"]:
            if not set_autostart(self.ctl[G["autostart"]].checked()):
                self.message_box("设置开机自启失败（可能无权限）", "提示", MB_ICONERROR)
                self.ctl[G["autostart"]].set_checked(False)
            self.save_config()
        elif cid in (G["mode"], G["start_enable"], G["stop_enable"], G["hide_on_start"]):
            self.save_config()
        elif cid == G["start_time"]:
            self.fired_start = None
            self.save_config()
        elif cid == G["stop_time"]:
            self.fired_stop = None
            self.save_config()
        elif cid == G["tray_restore"]:
            ShowWindow(self.hwnd, SW_RESTORE)
        elif cid == G["tray_play"]:
            if not self.active:
                self.start_play()
            else:
                self.vlc.toggle_pause()
        elif cid == G["tray_stop"]:
            self.stop_play()
        elif cid == G["tray_full"]:
            self.toggle_fullscreen()
        elif cid == G["tray_exit"]:
            self.cleanup()
            kernel32.ExitProcess(0)

    def wnd_proc(self, hwnd, msg, wparam, lparam):
        G = ID
        if msg == WM_CREATE:
            return 0
        if msg == WM_SIZE:
            if not self.fullscreen:
                self.relayout()
            return 0
        if msg == 0x0138:  # WM_CTLCOLORSTATIC：视频区黑底
            if lparam == self.video_hwnd:
                return int(self.black_brush or 0)
            return DefWindowProcW(hwnd, msg, wparam, lparam)
        if msg == WM_COMMAND:
            self.handle_command(wparam & 0xFFFF, lparam)
            return 0
        if msg == WM_HSCROLL:
            code = wparam & 0xFFFF
            cid = GetWindowLongW(lparam, GWL_ID)
            if cid == G["volume"]:
                v = (wparam >> 16) & 0xFFFF if code in (SB_THUMBTRACK, SB_THUMBPOSITION) else self.ctl[G["volume"]].pos()
                self.muted = (v == 0)
                self.ctl[G["mute"]].set_text("取消静音" if self.muted else "静音")
                self.vlc.set_volume(v / 100.0)
                self.save_config()
            elif cid == G["progress"]:
                length = self.vlc.length_ms() if self.vlc else 0
                if length > 0:
                    pct = (wparam >> 16) & 0xFFFF if code in (SB_THUMBTRACK, SB_THUMBPOSITION) else self.ctl[G["progress"]].pos()
                    self.vlc.seek_ratio(pct / 1000.0)
            return 0
        if msg == WM_TIMER and wparam == 1:
            self.on_tick()
            return 0
        if msg == WM_TRAY:
            ev = lparam & 0xFFFF
            if ev == 0x0200:      # WM_RBUTTONUP
                self.show_tray_menu()
            elif ev == 0x0204:    # WM_LBUTTONDBLCLK
                ShowWindow(self.hwnd, SW_RESTORE)
            return 0
        if msg == WM_KEYDOWN:
            vk = wparam & 0xFFFF
            if vk == VK_F11 or (vk == VK_ESCAPE and self.fullscreen):
                self.toggle_fullscreen()
                return 0
            focus = GetFocus()
            if focus in (self.ctl[G["start_time"]].hwnd, self.ctl[G["stop_time"]].hwnd,
                         self.ctl[G["duration_min"]].hwnd, self.ctl[G["per_video"]].hwnd):
                return DefWindowProcW(hwnd, msg, wparam, lparam)
            if vk == VK_SPACE:
                self.handle_command(G["play"], 0)
                return 0
            if vk == VK_LEFT:
                self.step(-1)
                return 0
            if vk == VK_RIGHT:
                self.step(1)
                return 0
        if msg == WM_CLOSE:
            self.cleanup()
            kernel32.ExitProcess(0)
        return DefWindowProcW(hwnd, msg, wparam, lparam)

    def cleanup(self):
        KillTimer(self.hwnd, 1)
        self.remove_tray()
        if self.vlc:
            self.vlc.close()
        self.save_config()

    def run(self):
        vlc_dir = find_vlc_dir()
        if not vlc_dir:
            MessageBoxW(None,
                        "未找到 VLC 3.0.x 的 libvlc.dll。\n\n请安装 VLC 播放器：\n"
                        "https://www.videolan.org/vlc/releases/3.0.21.html\n\n"
                        "或将 VLC 目录设为环境变量 VLC_DIR。",
                        "缺少 VLC 运行库", MB_OK | MB_ICONERROR)
            return 1
        try:
            self.vlc = VlcPlayer(vlc_dir)
        except Exception as e:
            MessageBoxW(None, "VLC 初始化失败：%s" % e, "错误", MB_OK | MB_ICONERROR)
            return 1
        self.create()
        msg = MSG()
        while GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            TranslateMessage(ctypes.byref(msg))
            DispatchMessageW(ctypes.byref(msg))
        return 0


def main():
    try:
        return App().run()
    except Exception as e:
        MessageBoxW(None, "程序启动失败：%s" % e, "错误", MB_OK | MB_ICONERROR)
        return 1


if __name__ == "__main__":
    sys.exit(main())
