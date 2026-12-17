/* JotPill v0.3.0 -- Native C17 Win32 + Analytical 2D SDF + 64px Banded gdi32 Engine.
 * Zero CRT (/NODEFAULTLIB), zero gdiplus.dll, 0.0% idle CPU, sub-100us paint. */
#include <stddef.h>
#include <stdint.h>

int _fltused = 0x9875;

/* ==================== Minimal Zero-SDK Win32 ABI ==================== */
#define WAPI __stdcall
#define WIMP __declspec(dllimport)
typedef int32_t BOOL, LONG, INT; typedef uint8_t BYTE; typedef uint16_t WORD;
typedef uint32_t DWORD, UINT, COLORREF; typedef intptr_t LRESULT, LPARAM, INT_PTR;
typedef uintptr_t WPARAM, UINT_PTR, ULONG_PTR, SIZE_T;
typedef wchar_t WCHAR; typedef const WCHAR *LPCWSTR; typedef WCHAR *LPWSTR; typedef const char *LPCSTR;
typedef void *HANDLE, *HWND, *HDC, *HINSTANCE, *HMODULE, *HGDIOBJ, *HBITMAP, *HFONT, *HBRUSH, *HICON, *HCURSOR, *HMENU, *HMONITOR, *HGLOBAL, *HRGN;
typedef LRESULT(WAPI *WNDPROC)(HWND, UINT, WPARAM, LPARAM);
typedef struct { LONG x, y; } POINT; typedef struct { LONG cx, cy; } SIZE;
typedef struct { LONG left, top, right, bottom; } RECT; typedef struct { uint32_t d1; uint16_t d2, d3; uint8_t d4[8]; } GUID;
typedef struct {
    UINT cbSize, style; WNDPROC lpfnWndProc; INT cbClsExtra, cbWndExtra;
    HINSTANCE hInstance; HICON hIcon; HCURSOR hCursor; HBRUSH hbrBackground;
    LPCWSTR lpszMenuName, lpszClassName; HICON hIconSm;
} WNDCLASSEXW;
typedef struct { HWND hwnd; UINT message; WPARAM wParam; LPARAM lParam; DWORD time; POINT pt; } MSG;
typedef struct { HDC hdc; BOOL fErase; RECT rcPaint; BOOL fRestore, fIncUpdate; BYTE rgb[32]; } PAINTSTRUCT;
typedef struct { BYTE BlendOp, BlendFlags, SourceConstantAlpha, AlphaFormat; } BLENDFUNCTION;
typedef struct {
    DWORD biSize; LONG biWidth, biHeight; WORD biPlanes, biBitCount;
    DWORD biCompression, biSizeImage; LONG biXPelsPerMeter, biYPelsPerMeter;
    DWORD biClrUsed, biClrImportant;
} BITMAPINFOHEADER;
typedef struct { BITMAPINFOHEADER bmiHeader; DWORD bmiColors[3]; } BITMAPINFO;
typedef struct {
    LONG tmHeight, tmAscent, tmDescent, tmInternalLeading, tmExternalLeading;
    LONG tmAveCharWidth, tmMaxCharWidth, tmWeight, tmOverhang, tmDigitizedAspectX, tmDigitizedAspectY;
    WCHAR tmFirstChar, tmLastChar, tmDefaultChar, tmBreakChar;
    BYTE tmItalic, tmUnderlined, tmStruckOut, tmPitchAndFamily, tmCharSet;
} TEXTMETRICW;
typedef struct { DWORD cbSize, dwFlags; HWND hwndTrack; DWORD dwHoverTime; } TRACKMOUSEEVENT;
typedef struct { DWORD cbSize; RECT rcMonitor, rcWork; DWORD dwFlags; } MONITORINFO;
typedef struct {
    DWORD cbSize; HWND hWnd; UINT uID, uFlags, uCallbackMessage; HICON hIcon;
    WCHAR szTip[128]; DWORD dwState, dwStateMask; WCHAR szInfo[256];
    UINT uTimeoutOrVersion; WCHAR szInfoTitle[64]; DWORD dwInfoFlags;
    BYTE guidItem[16]; HICON hBalloonIcon;
} NOTIFYICONDATAW;
typedef struct {
    DWORD cb, PageFaultCount;
    SIZE_T PeakWorkingSetSize, WorkingSetSize, QuotaPeakPagedPoolUsage, QuotaPagedPoolUsage;
    SIZE_T QuotaPeakNonPagedPoolUsage, QuotaNonPagedPoolUsage, PagefileUsage, PeakPagefileUsage, PrivateUsage;
} PROCESS_MEMORY_COUNTERS_EX;
typedef struct {
    DWORD cb; LPWSTR lpReserved, lpDesktop, lpTitle;
    DWORD dwX, dwY, dwXSize, dwYSize, dwXCountChars, dwYCountChars, dwFillAttribute, dwFlags;
    WORD wShowWindow, cbReserved2; BYTE *lpReserved2; HANDLE hStdInput, hStdOutput, hStdError;
} STARTUPINFOW;
typedef struct { HANDLE hProcess, hThread; DWORD dwProcessId, dwThreadId; } PROCESS_INFORMATION;

/* Kernel32 */
WIMP void WAPI ExitProcess(UINT); WIMP HMODULE WAPI GetModuleHandleW(LPCWSTR);
WIMP HMODULE WAPI LoadLibraryW(LPCWSTR); WIMP BOOL WAPI FreeLibrary(HMODULE);
WIMP void *WAPI GetProcAddress(HMODULE, LPCSTR); WIMP HANDLE WAPI GetCurrentProcess(void);
WIMP DWORD WAPI GetCurrentProcessId(void); WIMP HANDLE WAPI OpenProcess(DWORD, BOOL, DWORD);
WIMP BOOL WAPI CloseHandle(HANDLE); WIMP HANDLE WAPI GetProcessHeap(void);
WIMP void *WAPI HeapAlloc(HANDLE, DWORD, SIZE_T); WIMP void *WAPI HeapReAlloc(HANDLE, DWORD, void *, SIZE_T);
WIMP BOOL WAPI HeapFree(HANDLE, DWORD, void *); WIMP SIZE_T WAPI HeapCompact(HANDLE, DWORD);
WIMP DWORD WAPI GetEnvironmentVariableW(LPCWSTR, LPWSTR, DWORD); WIMP DWORD WAPI GetModuleFileNameW(HMODULE, LPWSTR, DWORD);
WIMP BOOL WAPI CreateDirectoryW(LPCWSTR, void *); WIMP DWORD WAPI GetFileAttributesW(LPCWSTR);
WIMP HANDLE WAPI CreateFileW(LPCWSTR, DWORD, DWORD, void *, DWORD, DWORD, HANDLE);
WIMP BOOL WAPI GetFileSizeEx(HANDLE, int64_t *); WIMP BOOL WAPI FlushFileBuffers(HANDLE);
WIMP BOOL WAPI ReadFile(HANDLE, void *, DWORD, DWORD *, void *); WIMP BOOL WAPI WriteFile(HANDLE, const void *, DWORD, DWORD *, void *);
WIMP BOOL WAPI MoveFileExW(LPCWSTR, LPCWSTR, DWORD); WIMP BOOL WAPI DeleteFileW(LPCWSTR); WIMP BOOL WAPI CopyFileW(LPCWSTR, LPCWSTR, BOOL);
WIMP HANDLE WAPI GetStdHandle(DWORD); WIMP BOOL WAPI GetConsoleMode(HANDLE, DWORD *);
WIMP BOOL WAPI WriteConsoleW(HANDLE, const void *, DWORD, DWORD *, void *); WIMP LPWSTR WAPI GetCommandLineW(void);
WIMP INT WAPI MultiByteToWideChar(UINT, DWORD, LPCSTR, INT, LPWSTR, INT);
WIMP INT WAPI WideCharToMultiByte(UINT, DWORD, LPCWSTR, INT, char *, INT, LPCSTR, BOOL *);
WIMP BOOL WAPI QueryPerformanceCounter(int64_t *); WIMP BOOL WAPI QueryPerformanceFrequency(int64_t *);
WIMP DWORD WAPI GetTickCount(void);
WIMP BOOL WAPI CreateProcessW(LPCWSTR, LPWSTR, void *, void *, BOOL, DWORD, void *, LPCWSTR, STARTUPINFOW *, PROCESS_INFORMATION *);
WIMP HGLOBAL WAPI GlobalAlloc(UINT, SIZE_T); WIMP void *WAPI GlobalLock(HGLOBAL);
WIMP BOOL WAPI GlobalUnlock(HGLOBAL); WIMP HGLOBAL WAPI GlobalFree(HGLOBAL);

/* User32 */
WIMP WORD WAPI RegisterClassExW(const WNDCLASSEXW *); WIMP BOOL WAPI DestroyWindow(HWND);
WIMP HWND WAPI CreateWindowExW(DWORD, LPCWSTR, LPCWSTR, DWORD, INT, INT, INT, INT, HWND, HMENU, HINSTANCE, void *);
WIMP LRESULT WAPI DefWindowProcW(HWND, UINT, WPARAM, LPARAM); WIMP LRESULT WAPI CallWindowProcW(WNDPROC, HWND, UINT, WPARAM, LPARAM);
WIMP BOOL WAPI GetMessageW(MSG *, HWND, UINT, UINT); WIMP BOOL WAPI TranslateMessage(const MSG *);
WIMP LRESULT WAPI DispatchMessageW(const MSG *); WIMP void WAPI PostQuitMessage(INT);
WIMP LRESULT WAPI SendMessageW(HWND, UINT, WPARAM, LPARAM); WIMP BOOL WAPI PostMessageW(HWND, UINT, WPARAM, LPARAM);
WIMP HWND WAPI FindWindowW(LPCWSTR, LPCWSTR); WIMP DWORD WAPI GetWindowThreadProcessId(HWND, DWORD *);
WIMP BOOL WAPI ShowWindow(HWND, INT); WIMP BOOL WAPI SetWindowPos(HWND, HWND, INT, INT, INT, INT, UINT);
WIMP BOOL WAPI MoveWindow(HWND, INT, INT, INT, INT, BOOL); WIMP BOOL WAPI GetWindowRect(HWND, RECT *);
WIMP BOOL WAPI InvalidateRect(HWND, const RECT *, BOOL); WIMP HDC WAPI BeginPaint(HWND, PAINTSTRUCT *);
WIMP BOOL WAPI EndPaint(HWND, const PAINTSTRUCT *); WIMP HDC WAPI GetDC(HWND); WIMP INT WAPI ReleaseDC(HWND, HDC);
WIMP BOOL WAPI UpdateLayeredWindow(HWND, HDC, POINT *, SIZE *, HDC, POINT *, COLORREF, BLENDFUNCTION *, DWORD);
WIMP BOOL WAPI SetLayeredWindowAttributes(HWND, COLORREF, BYTE, DWORD);
WIMP INT_PTR WAPI GetWindowLongPtrW(HWND, INT); WIMP INT_PTR WAPI SetWindowLongPtrW(HWND, INT, INT_PTR);
WIMP BOOL WAPI SetForegroundWindow(HWND); WIMP HWND WAPI SetFocus(HWND);
WIMP HWND WAPI SetCapture(HWND); WIMP BOOL WAPI ReleaseCapture(void);
WIMP BOOL WAPI GetCursorPos(POINT *); WIMP int16_t WAPI GetKeyState(INT);
WIMP BOOL WAPI TrackMouseEvent(TRACKMOUSEEVENT *); WIMP UINT_PTR WAPI SetTimer(HWND, UINT_PTR, UINT, void *);
WIMP BOOL WAPI KillTimer(HWND, UINT_PTR); WIMP BOOL WAPI RegisterHotKey(HWND, INT, UINT, UINT);
WIMP BOOL WAPI UnregisterHotKey(HWND, INT); WIMP HMONITOR WAPI MonitorFromWindow(HWND, DWORD);
WIMP HMONITOR WAPI MonitorFromPoint(POINT, DWORD); WIMP BOOL WAPI GetMonitorInfoW(HMONITOR, MONITORINFO *);
WIMP HCURSOR WAPI LoadCursorW(HINSTANCE, LPCWSTR); WIMP HCURSOR WAPI SetCursor(HCURSOR);
WIMP HANDLE WAPI LoadImageW(HINSTANCE, LPCWSTR, UINT, INT, INT, UINT); WIMP BOOL WAPI DestroyIcon(HICON);
WIMP INT WAPI GetWindowTextLengthW(HWND); WIMP INT WAPI GetWindowTextW(HWND, LPWSTR, INT);
WIMP BOOL WAPI SetWindowTextW(HWND, LPCWSTR); WIMP HMENU WAPI CreatePopupMenu(void);
WIMP BOOL WAPI AppendMenuW(HMENU, UINT, UINT_PTR, LPCWSTR); WIMP BOOL WAPI TrackPopupMenuEx(HMENU, UINT, INT, INT, HWND, void *);
WIMP BOOL WAPI DestroyMenu(HMENU); WIMP BOOL WAPI OpenClipboard(HWND); WIMP BOOL WAPI EmptyClipboard(void);
WIMP HANDLE WAPI SetClipboardData(UINT, HANDLE); WIMP BOOL WAPI CloseClipboard(void);
WIMP INT WAPI GetSystemMetrics(INT); WIMP INT WAPI DrawTextW(HDC, LPCWSTR, INT, RECT *, UINT);
WIMP DWORD WAPI GetGuiResources(HANDLE, DWORD);

/* Gdi32 & Shell32 */
WIMP HDC WAPI CreateCompatibleDC(HDC); WIMP BOOL WAPI DeleteDC(HDC);
WIMP HBITMAP WAPI CreateDIBSection(HDC, const BITMAPINFO *, UINT, void **, HANDLE, DWORD);
WIMP HGDIOBJ WAPI SelectObject(HDC, HGDIOBJ); WIMP BOOL WAPI DeleteObject(HGDIOBJ);
WIMP BOOL WAPI BitBlt(HDC, INT, INT, INT, INT, HDC, INT, INT, DWORD); WIMP BOOL WAPI GdiFlush(void);
WIMP HBRUSH WAPI CreateSolidBrush(COLORREF); WIMP COLORREF WAPI SetTextColor(HDC, COLORREF);
WIMP COLORREF WAPI SetBkColor(HDC, COLORREF); WIMP INT WAPI SetBkMode(HDC, INT);
WIMP BOOL WAPI GetTextMetricsW(HDC, TEXTMETRICW *); WIMP BOOL WAPI GetTextExtentPoint32W(HDC, LPCWSTR, INT, SIZE *);
WIMP BOOL WAPI ExtTextOutW(HDC, INT, INT, UINT, const RECT *, LPCWSTR, UINT, const INT *);
WIMP BOOL WAPI SetViewportOrgEx(HDC, INT, INT, POINT *); WIMP INT WAPI IntersectClipRect(HDC, INT, INT, INT, INT);
WIMP INT WAPI SelectClipRgn(HDC, HRGN);
WIMP HFONT WAPI CreateFontW(INT, INT, INT, INT, INT, DWORD, DWORD, DWORD, DWORD, DWORD, DWORD, DWORD, DWORD, LPCWSTR);
WIMP BOOL WAPI Shell_NotifyIconW(DWORD, NOTIFYICONDATAW *);
WIMP HINSTANCE WAPI ShellExecuteW(HWND, LPCWSTR, LPCWSTR, LPCWSTR, LPCWSTR, INT);
WIMP LPWSTR *WAPI CommandLineToArgvW(LPCWSTR, INT *); WIMP HGLOBAL WAPI LocalFree(HGLOBAL);

/* Constants */
#define GENERIC_R 0x80000000u
#define GENERIC_W 0x40000000u
#define WS_POPUP_ 0x80000000u
#define WS_CHILD_ 0x40000000u
#define WS_VISIBLE_ 0x10000000u
#define WS_CLIPCHILDREN_ 0x02000000u
#define HKCU_ ((void *)(intptr_t)(int32_t)0x80000001u)
enum {
    CP_UTF8_ = 65001, HEAP_ZERO = 8, OPEN_EXISTING_ = 3, CREATE_ALWAYS_ = 2, MOVEFILE_REPLACE = 1, ES_AUTOHSCROLL_ = 0x80,
    WS_EX_TOPMOST_ = 0x08, WS_EX_TOOLWINDOW_ = 0x80, WS_EX_LAYERED_ = 0x80000, CS_HREDRAW_ = 2, CS_VREDRAW_ = 1, CS_DBLCLKS_ = 8,
    WM_DESTROY_ = 2, WM_ACTIVATE_ = 6, WM_SETFOCUS_ = 7, WM_KILLFOCUS_ = 8, WM_PAINT_ = 15, WM_CLOSE_ = 16,
    WM_ERASEBKGND_ = 20, WM_SETCURSOR_ = 32, WM_SETFONT_ = 48, WM_SETICON_ = 128, WM_KEYDOWN_ = 0x100, WM_CHAR_ = 0x102,
    WM_IME_START = 0x10D, WM_IME_END = 0x10E, WM_TIMER_ = 0x113, WM_CTLCOLOREDIT_ = 0x133, WM_MOUSEMOVE_ = 0x200,
    WM_LBUTTONDOWN_ = 0x201, WM_LBUTTONUP_ = 0x202, WM_LBUTTONDBLCLK_ = 0x203, WM_RBUTTONUP_ = 0x205, WM_MBUTTONUP_ = 0x208,
    WM_MOUSEWHEEL_ = 0x20A, WM_MOUSELEAVE_ = 0x2A3, WM_DPICHANGED_ = 0x2E0, WM_HOTKEY_ = 0x312, EM_SETSEL_ = 0xB1, EM_SETCUEBANNER_ = 0x1501,
    WM_JOT_RELOAD = 0x8001, WM_JOT_TOGGLE = 0x8002, WM_JOT_THEME = 0x8003, WM_JOT_MODE = 0x8004, WM_JOT_OPACITY = 0x8005,
    WM_JOT_TUCK = 0x8006, WM_JOT_CHECK0 = 0x8007, WM_JOT_EXPAND = 0x8008, WM_JOT_COLLAPSE = 0x8009, WM_JOT_TRAY = 0x800A,
    VK_RETURN_ = 0x0D, VK_CTRL_ = 0x11, VK_ESC_ = 0x1B, VK_UP_ = 0x26, VK_DOWN_ = 0x28, VK_DEL_ = 0x2E, VK_1_ = 0x31, VK_2_ = 0x32, VK_3_ = 0x33, VK_Z_ = 0x5A,
    SW_HIDE_ = 0, SW_SHOWNORM_ = 1, SW_SHOWNA_ = 4, SW_SHOW_ = 5, SWP_NOSIZE_ = 1, SWP_NOMOVE_ = 2, SWP_NOZORDER_ = 4, SWP_NOACT_ = 16, SWP_FRAME_ = 32,
    GWL_EXSTYLE_ = -20, GWLP_WNDPROC_ = -4, ULW_ALPHA_ = 2, LWA_ALPHA_ = 2, SRCCOPY_ = 0xCC0020,
    DT_LEFT_ = 0, DT_CENTER_ = 1, DT_RIGHT_ = 2, DT_VCENTER_ = 4, DT_SINGLELINE_ = 0x20, DT_NOPREFIX_ = 0x800, DT_END_ELLIPSIS_ = 0x8000,
    HOTKEY_ID = 0x4A50, TRAY_UID = 1, TMR_EXPAND = 1, TMR_TRIM = 2, TMR_OSD = 3, TMR_TUCK_ANIM = 4, TMR_TUCK_DELAY = 5, TMR_CHECK = 6,
    CMD_TOGGLE = 1001, CMD_COMPACT = 1002, CMD_FOCUS = 1003, CMD_PIN = 1004, CMD_TUCK = 1005, CMD_AUTO = 1006, CMD_SHORTCUT = 1007,
    CMD_RESET = 1008, CMD_OPEN = 1009, CMD_CLEAR = 1010, CMD_EXIT = 1011, CMD_THEME0 = 1100,
    CMD_REDIT = 2000, CMD_RCOPY = 2001, CMD_RPRIO = 2002, CMD_RTOG = 2003, CMD_RDEL = 2004,
    PILL_PAD = 8, PILL_H = 36, PILL_W_COMPACT = 96, PILL_W_FOCUS = 236, TUCK_VIS = 12,
    CARD_W = 336, CARD_H = 428, HDR_H = 44, INP_TOP = 46, TABS_TOP = 92, LIST_TOP = 126, FTR_H = 30, LIST_BOT = 398, ROW_H = 40, BAND_H = 64,
};

/* ==================== Zero-CRT Memory, Math & String Toolkit ==================== */
#if defined(__GNUC__) || defined(__clang__)
#define JOT_USED __attribute__((used))
#else
#define JOT_USED
#endif
void *memset(void *dst, int c, size_t n);
void *memcpy(void *dst, const void *src, size_t n);
void *memmove(void *dst, const void *src, size_t n);
#if defined(_MSC_VER) && !defined(__clang__)
#pragma function(memset, memcpy)
#endif
JOT_USED void *memset(void *dst, int c, size_t n) {
    uint8_t *p = (uint8_t *)dst;
    uint64_t v = (uint8_t)c;
    v |= v << 8; v |= v << 16; v |= v << 32;
#if defined(__clang__) || defined(__GNUC__)
    __asm__ __volatile__("rep stosb" : "+D"(p), "+c"(n) : "a"((uint8_t)c) : "memory");
#else
    volatile uint64_t *q = (volatile uint64_t *)p;
    while (n >= 8) { *q++ = v; n -= 8; }
    volatile uint8_t *r = (volatile uint8_t *)q;
    while (n--) *r++ = (uint8_t)c;
#endif
    return dst;
}
JOT_USED void *memcpy(void *dst, const void *src, size_t n) {
    uint8_t *d = (uint8_t *)dst;
    const uint8_t *s = (const uint8_t *)src;
#if defined(__clang__) || defined(__GNUC__)
    __asm__ __volatile__("rep movsb" : "+D"(d), "+S"(s), "+c"(n) :: "memory");
#else
    volatile uint8_t *vd = (volatile uint8_t *)d;
    while (n--) *vd++ = *s++;
#endif
    return dst;
}
JOT_USED void *memmove(void *dst, const void *src, size_t n) {
    volatile uint8_t *d = (volatile uint8_t *)dst;
    const uint8_t *s = (const uint8_t *)src;
    if (d < s) { for (size_t i = 0; i < n; i++) d[i] = s[i]; }
    else if (d > s) { while (n--) d[n] = s[n]; }
    return dst;
}

static inline float f_abs(float x) { return x < 0.0f ? -x : x; }
static inline float f_min(float a, float b) { return a < b ? a : b; }
static inline float f_max(float a, float b) { return a > b ? a : b; }
static inline float clamp01(float x) { return x < 0.0f ? 0.0f : (x > 1.0f ? 1.0f : x); }
#if defined(__clang__) || defined(__GNUC__)
static inline float f_sqrt(float x) { return x <= 0.0f ? 0.0f : __builtin_sqrtf(x); }
#else
static inline float f_sqrt(float x) {
    if (x <= 0.0f) return 0.0f;
    union { float f; uint32_t u; } v;
    v.f = x; v.u = 0x1fbd1df5u + (v.u >> 1);
    float y = 0.5f * (v.f + x / v.f);
    return 0.5f * (y + x / y);
}
#endif
static inline int i_clamp(int v, int lo, int hi) { return v < lo ? lo : (v > hi ? hi : v); }
static inline int lo16s(LPARAM l) { return (int)(int16_t)(l & 0xFFFF); }
static inline int hi16s(LPARAM l) { return (int)(int16_t)((l >> 16) & 0xFFFF); }

static float f_sin(float x) {
    const float PI = 3.14159265f, TWO_PI = 6.28318531f;
    while (x > PI) x -= TWO_PI; while (x < -PI) x += TWO_PI;
    if (x > PI * 0.5f) x = PI - x; else if (x < -PI * 0.5f) x = -PI - x;
    float x2 = x * x;
    return x * (1.0f - x2 * (0.16666667f - x2 * (0.00833333f - x2 * 0.00019841f)));
}
static float f_cos(float x) { return f_sin(x + 1.57079633f); }
static uint64_t now_ms(void) {
    typedef uint64_t(WAPI * fn_t)(void); static fn_t fn = NULL; static int init = 0;
    if (!init) { fn = (fn_t)GetProcAddress(GetModuleHandleW(L"kernel32.dll"), "GetTickCount64"); init = 1; }
    return fn ? fn() : (uint64_t)GetTickCount();
}
static size_t wlen(LPCWSTR s) { size_t n = 0; if (s) while (s[n]) n++; return n; }
static WCHAR wlow(WCHAR c) { return (c >= L'A' && c <= L'Z') ? (WCHAR)(c + 32) : c; }
static int wcmp(LPCWSTR a, LPCWSTR b) { while (*a && *a == *b) { a++; b++; } return (int)*a - (int)*b; }
static int wicmp(LPCWSTR a, LPCWSTR b) { while (*a && wlow(*a) == wlow(*b)) { a++; b++; } return (int)wlow(*a) - (int)wlow(*b); }
static void wcpy(LPWSTR d, size_t cap, LPCWSTR s) { size_t i = 0; if (!cap) return; if (s) for (; i + 1 < cap && s[i]; i++) d[i] = s[i]; d[i] = 0; }
static void wcat(LPWSTR d, size_t cap, LPCWSTR s) { size_t n = wlen(d); if (n < cap) wcpy(d + n, cap - n, s); }
static int parse_int(LPCWSTR s, int *ok) {
    while (*s == L' ' || *s == L'\t') s++;
    int neg = 0, any = 0, v = 0; if (*s == L'-') { neg = 1; s++; } else if (*s == L'+') s++;
    while (*s >= L'0' && *s <= L'9') { v = v * 10 + (*s++ - L'0'); any = 1; }
    while (*s == L' ' || *s == L'\t') s++;
    if (ok) *ok = (any && *s == 0); return neg ? -v : v;
}
static void fmt_i(LPWSTR buf, size_t cap, int64_t v) {
    WCHAR tmp[32]; int n = 0, neg = 0; if (v < 0) { neg = 1; v = -v; }
    do { tmp[n++] = (WCHAR)(L'0' + (v % 10)); v /= 10; } while (v && n < 30);
    size_t o = 0; if (neg && o + 1 < cap) buf[o++] = L'-';
    while (n > 0 && o + 1 < cap) buf[o++] = tmp[--n]; buf[o] = 0;
}
static void fmt_f(LPWSTR buf, size_t cap, double val, int dec) {
    if (val < 0) { wcpy(buf, cap, L"-"); val = -val; buf++; cap--; }
    int mul = (dec == 1) ? 10 : 100; int64_t sc = (int64_t)(val * mul + 0.5);
    WCHAR a[24], b[8]; fmt_i(a, 24, sc / mul); wcpy(buf, cap, a); wcat(buf, cap, L".");
    int frac = (int)(sc % mul); if (dec == 2 && frac < 10) wcat(buf, cap, L"0");
    fmt_i(b, 8, frac); wcat(buf, cap, b);
}
static void wcat_i(LPWSTR d, size_t cap, int64_t v) { WCHAR n[24]; fmt_i(n, 24, v); wcat(d, cap, n); }
static void wcat_f(LPWSTR d, size_t cap, double v, int dec) { WCHAR n[24]; fmt_f(n, 24, v, dec); wcat(d, cap, n); }
static void dir_of_self(LPWSTR out, size_t cap) {
    GetModuleFileNameW(NULL, out, (DWORD)cap);
    for (int i = (int)wlen(out) - 1; i >= 0; i--) if (out[i] == L'\\' || out[i] == L'/') { out[i + 1] = 0; break; }
}
static void *halloc(SIZE_T n) { return HeapAlloc(GetProcessHeap(), HEAP_ZERO, n ? n : 1); }
static void hfree(void *p) { if (p) HeapFree(GetProcessHeap(), 0, p); }
static void con_write_h(HANDLE h, LPCWSTR s) {
    if (!h || !s || !*s) return;
    DWORD mode = 0, written = 0;
    if (GetConsoleMode(h, &mode)) { WriteConsoleW(h, s, (DWORD)wlen(s), &written, NULL); return; }
    int n = WideCharToMultiByte(CP_UTF8_, 0, s, -1, NULL, 0, NULL, NULL); if (n <= 1) return;
    char *u8 = (char *)halloc((SIZE_T)n); if (!u8) return;
    WideCharToMultiByte(CP_UTF8_, 0, s, -1, u8, n, NULL, NULL);
    WriteFile(h, u8, (DWORD)(n - 1), &written, NULL); hfree(u8);
}
static void out_w(LPCWSTR s) { con_write_h(GetStdHandle((DWORD)-11), s); }
static void err_w(LPCWSTR s) { con_write_h(GetStdHandle((DWORD)-12), s); }

/* ==================== 4 Built-in Curated Themes ==================== */
typedef struct {
    LPCWSTR name, label; uint8_t is_dark, pill_alpha, border_a, hover_border_a, track_a, sb_a;
    uint32_t bg, surface, row_hover, input_bg, border, text, muted, accent, accent_text;
    uint32_t tag, tag_text, pill_bg, border_rgb, track_rgb, prio_hi, prio_med, danger, sb_rgb;
} Theme;
static const Theme THEMES[4] = {
    {L"obsidian", L"Obsidian", 1, 238, 38, 72, 34, 54, 0x131316, 0x18181E, 0x1C1C21, 0x1A1A20, 0x2A2A32, 0xF4F4F5, 0x8E8E98, 0x10B981, 0xFFFFFF, 0x6366F1, 0xA5B4FC, 0x131317, 0xFFFFFF, 0xFFFFFF, 0xF43F5E, 0xF59E0B, 0xF43F5E, 0xFFFFFF},
    {L"frost", L"Frost", 0, 242, 22, 48, 26, 46, 0xFAFAFC, 0xEFEFF4, 0xF1F1F5, 0xFFFFFF, 0xE2E2E8, 0x18181B, 0x71717A, 0x059669, 0xFFFFFF, 0x4F46E5, 0x4338CA, 0xFAFAFC, 0x000000, 0x000000, 0xE11D48, 0xD97706, 0xE11D48, 0x000000},
    {L"nord", L"Nord", 1, 240, 38, 72, 36, 54, 0x2E3440, 0x353C4A, 0x3B4252, 0x292E39, 0x434C5E, 0xECEFF4, 0x9AA5B8, 0x88C0D0, 0x1E232B, 0x81A1C1, 0xB4D0EC, 0x2E3440, 0xECEFF4, 0xECEFF4, 0xF43F5E, 0xF59E0B, 0xF43F5E, 0xECEFF4},
    {L"rosepine", L"Ros\u00E9 Pine", 1, 240, 38, 72, 36, 54, 0x232136, 0x29263E, 0x2A273F, 0x1F1D30, 0x393552, 0xE0DEF4, 0x908CAA, 0xEA9A97, 0x232136, 0xC4A7E7, 0xD8C4F2, 0x232136, 0xE0DEF4, 0xE0DEF4, 0xF43F5E, 0xF59E0B, 0xF43F5E, 0xE0DEF4},
};
static inline COLORREF to_cref(uint32_t rgb) { return ((rgb & 0xFF) << 16) | (rgb & 0xFF00) | ((rgb >> 16) & 0xFF); }
static uint32_t adj_rgb(uint32_t rgb, float d) {
    int r = (rgb >> 16) & 0xFF, g = (rgb >> 8) & 0xFF, b = rgb & 0xFF;
    if (d >= 0.0f) { r += (int)((255 - r) * d + 0.5f); g += (int)((255 - g) * d + 0.5f); b += (int)((255 - b) * d + 0.5f); }
    else { float k = 1.0f + d; r = (int)(r * k + 0.5f); g = (int)(g * k + 0.5f); b = (int)(b * k + 0.5f); }
    return ((uint32_t)i_clamp(r, 0, 255) << 16) | ((uint32_t)i_clamp(g, 0, 255) << 8) | (uint32_t)i_clamp(b, 0, 255);
}
static int find_theme(LPCWSTR name) {
    for (int i = 0; i < 4; i++) if (wicmp(THEMES[i].name, name) == 0) return i;
    return -1;
}

/* ==================== Paths, Config, Todo Store & 5-Step Undo ==================== */
typedef struct {
    int x, y, has_pos, pinned, theme, pill_mode, opacity, edge_tuck;
    WCHAR hotkey[48];
} Config;

typedef struct {
    WCHAR raw[224], title[224], tags[3][32], due[32];
    uint8_t done, priority, ntags;
    int16_t title_w, due_w, tag_w[2];
} Task;

typedef struct { int count; Task *items; } UndoSnap;

static void ensure_dirs(LPCWSTR path) {
    WCHAR buf[520]; wcpy(buf, 520, path);
    for (size_t i = 3; buf[i]; i++) {
        if (buf[i] == L'\\' || buf[i] == L'/') {
            WCHAR sv = buf[i]; buf[i] = 0;
            CreateDirectoryW(buf, NULL);
            buf[i] = sv;
        }
    }
    CreateDirectoryW(buf, NULL);
}
static void get_data_dir(LPWSTR out, size_t cap) {
    if (GetEnvironmentVariableW(L"JOTPILL_HOME", out, (DWORD)cap) > 0 && out[0]) return;
    WCHAR base[480];
    if (GetEnvironmentVariableW(L"APPDATA", base, 480) == 0) GetEnvironmentVariableW(L"USERPROFILE", base, 480);
    wcpy(out, cap, base); wcat(out, cap, L"\\jotpill");
}
static void get_data_file(LPWSTR out, size_t cap, LPCWSTR name) {
    get_data_dir(out, cap); wcat(out, cap, L"\\"); wcat(out, cap, name);
}

static WCHAR *read_file_w(LPCWSTR path) {
    HANDLE f = CreateFileW(path, GENERIC_R, 1 | 2, NULL, OPEN_EXISTING_, 0x80, NULL);
    if (f == (HANDLE)-1) return NULL;
    int64_t sz = 0;
    if (!GetFileSizeEx(f, &sz) || sz <= 0 || sz > 4 * 1024 * 1024) { CloseHandle(f); return NULL; }
    char *raw = (char *)halloc((SIZE_T)sz + 1);
    DWORD rd = 0;
    BOOL ok = raw && ReadFile(f, raw, (DWORD)sz, &rd, NULL);
    CloseHandle(f);
    if (!ok) { hfree(raw); return NULL; }
    const char *src = raw; DWORD slen = rd;
    if (slen >= 3 && (BYTE)src[0] == 0xEF && (BYTE)src[1] == 0xBB && (BYTE)src[2] == 0xBF) { src += 3; slen -= 3; }
    int wn = MultiByteToWideChar(CP_UTF8_, 0, src, (INT)slen, NULL, 0);
    WCHAR *w = (WCHAR *)halloc(((SIZE_T)wn + 2) * sizeof(WCHAR));
    if (w && wn > 0) MultiByteToWideChar(CP_UTF8_, 0, src, (INT)slen, w, wn);
    hfree(raw);
    return w;
}

static BOOL write_file_atomic_w(LPCWSTR path, LPCWSTR text) {
    WCHAR dir[520]; wcpy(dir, 520, path);
    for (int i = (int)wlen(dir) - 1; i >= 0; i--) if (dir[i] == L'\\' || dir[i] == L'/') { dir[i] = 0; break; }
    ensure_dirs(dir);
    WCHAR tmp[540], pids[16]; wcpy(tmp, 540, path); wcat(tmp, 540, L".");
    fmt_i(pids, 16, GetCurrentProcessId()); wcat(tmp, 540, pids); wcat(tmp, 540, L".tmp");
    int u8n = WideCharToMultiByte(CP_UTF8_, 0, text, -1, NULL, 0, NULL, NULL);
    if (u8n <= 0) return 0;
    char *u8 = (char *)halloc((SIZE_T)u8n);
    if (!u8) return 0;
    WideCharToMultiByte(CP_UTF8_, 0, text, -1, u8, u8n, NULL, NULL);
    HANDLE f = CreateFileW(tmp, GENERIC_W, 0, NULL, CREATE_ALWAYS_, 0x80, NULL);
    BOOL ok = 0;
    if (f != (HANDLE)-1) {
        DWORD wr = 0;
        ok = WriteFile(f, u8, (DWORD)(u8n - 1), &wr, NULL) && FlushFileBuffers(f);
        CloseHandle(f);
    }
    hfree(u8);
    if (!ok) { DeleteFileW(tmp); return 0; }
    if (!MoveFileExW(tmp, path, MOVEFILE_REPLACE)) { DeleteFileW(tmp); return 0; }
    return 1;
}

static void cfg_defaults(Config *c) {
    memset(c, 0, sizeof(*c));
    c->opacity = 100;
    wcpy(c->hotkey, 48, L"alt+shift+t");
}
static void cfg_load(Config *c) {
    cfg_defaults(c);
    WCHAR p[520]; get_data_file(p, 520, L"config.ini");
    WCHAR *txt = read_file_w(p);
    if (!txt) return;
    int got_x = 0, got_y = 0;
    WCHAR *cur = txt;
    while (*cur) {
        WCHAR *eol = cur;
        while (*eol && *eol != L'\n' && *eol != L'\r') eol++;
        WCHAR sv = *eol; *eol = 0;
        while (*cur == L' ' || *cur == L'\t') cur++;
        if (*cur && *cur != L'#' && *cur != L';' && *cur != L'[') {
            WCHAR *eq = cur;
            while (*eq && *eq != L'=') eq++;
            if (*eq == L'=') {
                *eq = 0;
                WCHAR *k = cur, *v = eq + 1;
                while (eq > k && (eq[-1] == L' ' || eq[-1] == L'\t')) *--eq = 0;
                while (*v == L' ' || *v == L'\t') v++;
                size_t vl = wlen(v);
                while (vl > 0 && (v[vl - 1] == L' ' || v[vl - 1] == L'\t')) v[--vl] = 0;
                int ok = 0, iv;
                if (wicmp(k, L"x") == 0) { iv = parse_int(v, &ok); if (ok) { c->x = iv; got_x = 1; } }
                else if (wicmp(k, L"y") == 0) { iv = parse_int(v, &ok); if (ok) { c->y = iv; got_y = 1; } }
                else if (wicmp(k, L"pinned") == 0) c->pinned = (wicmp(v, L"true") == 0 || wcmp(v, L"1") == 0 || wicmp(v, L"yes") == 0);
                else if (wicmp(k, L"theme") == 0) { int ti = find_theme(v); if (ti >= 0) c->theme = ti; }
                else if (wicmp(k, L"pill_mode") == 0) c->pill_mode = (wicmp(v, L"focus") == 0) ? 1 : 0;
                else if (wicmp(k, L"opacity") == 0) { iv = parse_int(v, &ok); if (ok) c->opacity = i_clamp(iv, 55, 100); }
                else if (wicmp(k, L"edge_tuck") == 0) c->edge_tuck = (wicmp(v, L"true") == 0 || wcmp(v, L"1") == 0);
                else if (wicmp(k, L"hotkey") == 0) wcpy(c->hotkey, 48, *v ? v : L"none");
            }
        }
        cur = sv ? eol + 1 : eol;
    }
    c->has_pos = (got_x && got_y);
    hfree(txt);
}
static void cfg_save(const Config *c) {
    WCHAR p[520], buf[512]; get_data_file(p, 520, L"config.ini");
    wcpy(buf, 512, L"# JotPill configuration\nx="); if (c->has_pos) wcat_i(buf, 512, c->x);
    wcat(buf, 512, L"\ny="); if (c->has_pos) wcat_i(buf, 512, c->y);
    wcat(buf, 512, L"\npinned="); wcat(buf, 512, c->pinned ? L"true" : L"false");
    wcat(buf, 512, L"\ntheme="); wcat(buf, 512, THEMES[i_clamp(c->theme, 0, 3)].name);
    wcat(buf, 512, L"\npill_mode="); wcat(buf, 512, c->pill_mode ? L"focus" : L"compact");
    wcat(buf, 512, L"\nhotkey="); wcat(buf, 512, c->hotkey[0] ? c->hotkey : L"none");
    wcat(buf, 512, L"\nopacity="); wcat_i(buf, 512, i_clamp(c->opacity, 55, 100));
    wcat(buf, 512, L"\nedge_tuck="); wcat(buf, 512, c->edge_tuck ? L"1\n" : L"0\n");
    write_file_atomic_w(p, buf);
}

static void task_parse(Task *t) {
    t->title[0] = 0; t->due[0] = 0; t->ntags = 0; t->priority = 0;
    WCHAR tmp[224]; wcpy(tmp, 224, t->raw);
    WCHAR *p = tmp;
    while (*p) {
        while (*p == L' ' || *p == L'\t') p++;
        if (!*p) break;
        WCHAR *tok = p;
        while (*p && *p != L' ' && *p != L'\t') p++;
        WCHAR sv = *p; *p = 0;
        if (wicmp(tok, L"!1") == 0 || wicmp(tok, L"!high") == 0) t->priority = 1;
        else if (wicmp(tok, L"!2") == 0 || wicmp(tok, L"!med") == 0 || wicmp(tok, L"!medium") == 0) {
            if (t->priority != 1) t->priority = 2;
        } else if (tok[0] == L'#' && tok[1]) {
            int nonhash = 0; for (size_t k = 1; tok[k]; k++) if (tok[k] != L'#') nonhash = 1;
            if (nonhash) {
                int dup = 0;
                for (int k = 0; k < t->ntags; k++) if (wicmp(t->tags[k], tok + 1) == 0) dup = 1;
                if (!dup && t->ntags < 3) wcpy(t->tags[t->ntags++], 32, tok + 1);
            } else { if (t->title[0]) wcat(t->title, 224, L" "); wcat(t->title, 224, tok); }
        } else if (tok[0] == L'@' && tok[1]) {
            int nonat = 0; for (size_t k = 1; tok[k]; k++) if (tok[k] != L'@') nonat = 1;
            if (nonat) wcpy(t->due, 32, tok + 1);
            else { if (t->title[0]) wcat(t->title, 224, L" "); wcat(t->title, 224, tok); }
        } else {
            if (t->title[0]) wcat(t->title, 224, L" ");
            wcat(t->title, 224, tok);
        }
        p = sv ? p + 1 : p;
    }
    if (!t->title[0]) wcpy(t->title, 224, t->raw);
}

typedef struct { Task *items; int count, cap; } TaskList;
static void tl_free(TaskList *tl) { hfree(tl->items); tl->items = NULL; tl->count = tl->cap = 0; }
static Task *tl_push(TaskList *tl, LPCWSTR raw, uint8_t done) {
    while (*raw == L' ' || *raw == L'\t') raw++;
    if (!*raw) return NULL;
    if (tl->count >= tl->cap) {
        int nc = tl->cap ? tl->cap * 2 : 16;
        Task *ni = tl->items ? (Task *)HeapReAlloc(GetProcessHeap(), HEAP_ZERO, tl->items, (SIZE_T)nc * sizeof(Task))
                             : (Task *)halloc((SIZE_T)nc * sizeof(Task));
        if (!ni) return NULL;
        tl->items = ni; tl->cap = nc;
    }
    Task *t = &tl->items[tl->count++];
    wcpy(t->raw, 224, raw);
    size_t n = wlen(t->raw);
    while (n > 0 && (t->raw[n - 1] == L' ' || t->raw[n - 1] == L'\t')) t->raw[--n] = 0;
    t->done = done;
    task_parse(t);
    return t;
}

static int parse_check_line(LPCWSTR ln, LPCWSTR *out_text, uint8_t *out_done) {
    while (*ln == L' ' || *ln == L'\t') ln++;
    if ((ln[0] == L'-' || ln[0] == L'*') && ln[1] == L' ' && ln[2] == L'[' &&
        (ln[3] == L' ' || ln[3] == L'x' || ln[3] == L'X') && ln[4] == L']' && ln[5] == L' ') {
        LPCWSTR s = ln + 6;
        while (*s == L' ' || *s == L'\t') s++;
        if (!*s) return 0;
        *out_text = s; *out_done = (ln[3] != L' ');
        return 1;
    }
    return 0;
}

static void tl_load(TaskList *tl) {
    tl->count = 0;
    WCHAR p[520]; get_data_file(p, 520, L"todo.md");
    WCHAR *txt = read_file_w(p);
    if (!txt) return;
    WCHAR *cur = txt;
    while (*cur) {
        WCHAR *eol = cur;
        while (*eol && *eol != L'\n' && *eol != L'\r') eol++;
        WCHAR sv = *eol; *eol = 0;
        LPCWSTR body = NULL; uint8_t done = 0;
        if (parse_check_line(cur, &body, &done)) tl_push(tl, body, done);
        cur = sv ? eol + 1 : eol;
    }
    hfree(txt);
}

static void tl_save(const TaskList *tl) {
    WCHAR p[520]; get_data_file(p, 520, L"todo.md");
    /* Preserve existing leading non-task Markdown header */
    WCHAR hdr[512]; wcpy(hdr, 512, L"# JotPill\n\n");
    WCHAR *old = read_file_w(p);
    if (old) {
        hdr[0] = 0;
        WCHAR *cur = old;
        while (*cur) {
            WCHAR *eol = cur;
            while (*eol && *eol != L'\n' && *eol != L'\r') eol++;
            WCHAR sv = *eol; *eol = 0;
            LPCWSTR b = NULL; uint8_t d = 0;
            if (parse_check_line(cur, &b, &d)) break;
            wcat(hdr, 512, cur); wcat(hdr, 512, L"\n");
            cur = sv ? eol + 1 : eol;
            if (sv == L'\r' && *cur == L'\n') cur++;
        }
        size_t hl = wlen(hdr);
        while (hl > 0 && (hdr[hl - 1] == L'\n' || hdr[hl - 1] == L'\r' || hdr[hl - 1] == L' ')) hdr[--hl] = 0;
        if (hl > 0) wcat(hdr, 512, L"\n\n");
        hfree(old);
    }
    size_t cap = wlen(hdr) + (size_t)tl->count * 240 + 64;
    WCHAR *out = (WCHAR *)halloc(cap * sizeof(WCHAR));
    if (!out) return;
    wcpy(out, cap, hdr);
    for (int i = 0; i < tl->count; i++) {
        wcat(out, cap, tl->items[i].done ? L"- [x] " : L"- [ ] ");
        wcat(out, cap, tl->items[i].raw);
        wcat(out, cap, L"\n");
    }
    if (!out[0]) wcpy(out, cap, L"# JotPill\n\n");
    write_file_atomic_w(p, out);
    hfree(out);
}

static void task_cycle_prio(Task *t) {
    WCHAR out[224], tmp[224]; out[0] = 0; wcpy(tmp, 224, t->raw);
    WCHAR *p = tmp;
    while (*p) {
        while (*p == L' ' || *p == L'\t') p++;
        if (!*p) break;
        WCHAR *tok = p; while (*p && *p != L' ' && *p != L'\t') p++;
        WCHAR sv = *p; *p = 0;
        if (wicmp(tok, L"!1") && wicmp(tok, L"!high") && wicmp(tok, L"!2") && wicmp(tok, L"!med") && wicmp(tok, L"!medium")) {
            if (out[0]) wcat(out, 224, L" ");
            wcat(out, 224, tok);
        }
        p = sv ? p + 1 : p;
    }
    if (t->priority == 0) { if (out[0]) wcat(out, 224, L" "); wcat(out, 224, L"!1"); }
    else if (t->priority == 1) { if (out[0]) wcat(out, 224, L" "); wcat(out, 224, L"!2"); }
    wcpy(t->raw, 224, out);
    task_parse(t);
}

static int prio_rank(uint8_t p) { return p == 1 ? 0 : (p == 2 ? 1 : 2); }
static int build_sorted(const TaskList *tl, int mode, int *idxs, int max_n) {
    int n = 0;
    for (int i = 0; i < tl->count && n < max_n; i++) {
        if (mode == 1 && tl->items[i].done) continue;
        if (mode == 2 && !tl->items[i].done) continue;
        idxs[n++] = i;
    }
    for (int i = 1; i < n; i++) {
        int key = idxs[i], j = i - 1;
        int kd = tl->items[key].done, kp = prio_rank(tl->items[key].priority);
        while (j >= 0) {
            int jd = tl->items[idxs[j]].done, jp = prio_rank(tl->items[idxs[j]].priority);
            if (jd > kd || (jd == kd && (jp > kp || (jp == kp && idxs[j] > key)))) { idxs[j + 1] = idxs[j]; j--; }
            else break;
        }
        idxs[j + 1] = key;
    }
    return n;
}

/* ==================== Analytical 2D SDF Rasterizer (Zero gdiplus.dll) ==================== */
typedef struct { uint32_t *px; int w, h, y_off, premul; } Canvas;

static inline uint32_t blend_px(uint32_t dst, uint32_t rgb, uint32_t sa, int premul) {
    if (sa == 0) return dst;
    uint32_t sr = (rgb >> 16) & 0xFF, sg = (rgb >> 8) & 0xFF, sb = rgb & 0xFF;
    if (sa >= 255) return 0xFF000000u | (sr << 16) | (sg << 8) | sb;
    uint32_t inv = 255 - sa;
    uint32_t db = dst & 0xFF, dg = (dst >> 8) & 0xFF, dr = (dst >> 16) & 0xFF;
    if (!premul) {
        uint32_t or_ = (sr * sa + dr * inv + 127) >> 8;
        uint32_t og = (sg * sa + dg * inv + 127) >> 8;
        uint32_t ob = (sb * sa + db * inv + 127) >> 8;
        return 0xFF000000u | (or_ << 16) | (og << 8) | ob;
    }
    uint32_t da = dst >> 24;
    uint32_t oa = sa + ((da * inv + 127) >> 8); if (oa > 255) oa = 255;
    uint32_t or_ = (sr * sa + dr * inv + 127) >> 8; if (or_ > oa) or_ = oa;
    uint32_t og = (sg * sa + dg * inv + 127) >> 8; if (og > oa) og = oa;
    uint32_t ob = (sb * sa + db * inv + 127) >> 8; if (ob > oa) ob = oa;
    return (oa << 24) | (or_ << 16) | (og << 8) | ob;
}

static inline uint32_t lerp_rgb(uint32_t c0, uint32_t c1, float t) {
    int it = (int)(clamp01(t) * 256.0f);
    int r = (int)((c0 >> 16) & 0xFF) + ((((int)((c1 >> 16) & 0xFF) - (int)((c0 >> 16) & 0xFF)) * it) >> 8);
    int g = (int)((c0 >> 8) & 0xFF) + ((((int)((c1 >> 8) & 0xFF) - (int)((c0 >> 8) & 0xFF)) * it) >> 8);
    int b = (int)(c0 & 0xFF) + ((((int)(c1 & 0xFF) - (int)(c0 & 0xFF)) * it) >> 8);
    return ((uint32_t)r << 16) | ((uint32_t)g << 8) | (uint32_t)b;
}

static inline float sd_rrect(float px, float py, float cx, float cy, float hx, float hy, float r) {
    float qx = f_abs(px - cx) - (hx - r), qy = f_abs(py - cy) - (hy - r);
    float ox = f_max(qx, 0.0f), oy = f_max(qy, 0.0f);
    return f_sqrt(ox * ox + oy * oy) + f_min(f_max(qx, qy), 0.0f) - r;
}

static void sdf_fill_rect_grad(Canvas *c, float x, float y, float w, float h, uint32_t c0, int a0, uint32_t c1, int a1) {
    int y0 = i_clamp((int)y, c->y_off, c->y_off + c->h), y1 = i_clamp((int)(y + h + 0.99f), c->y_off, c->y_off + c->h);
    int x0 = i_clamp((int)x, 0, c->w), x1 = i_clamp((int)(x + w + 0.99f), 0, c->w);
    if (x0 >= x1 || y0 >= y1) return;
    float invh = h > 1.0f ? 1.0f / h : 0.0f;
    for (int py = y0; py < y1; py++) {
        float t = clamp01(((float)py + 0.5f - y) * invh);
        uint32_t rgb = lerp_rgb(c0, c1, t);
        uint32_t sa = (uint32_t)(a0 + (int)((a1 - a0) * t + 0.5f));
        uint32_t *row = c->px + (py - c->y_off) * c->w;
        if (!c->premul && sa >= 255) {
            uint32_t solid = 0xFF000000u | rgb;
            for (int px = x0; px < x1; px++) row[px] = solid;
        } else {
            for (int px = x0; px < x1; px++) row[px] = blend_px(row[px], rgb, sa, c->premul);
        }
    }
}

static void sdf_fill_rrect_grad(Canvas *c, float x, float y, float w, float h, float r, uint32_t c0, int a0, uint32_t c1, int a1) {
    if (w <= 0.0f || h <= 0.0f) return;
    r = f_min(r, f_min(w * 0.5f, h * 0.5f));
    int y0 = i_clamp((int)y - 1, c->y_off, c->y_off + c->h), y1 = i_clamp((int)(y + h) + 2, c->y_off, c->y_off + c->h);
    int x0 = i_clamp((int)x - 1, 0, c->w), x1 = i_clamp((int)(x + w) + 2, 0, c->w);
    if (x0 >= x1 || y0 >= y1) return;
    float cx = x + w * 0.5f, cy = y + h * 0.5f, hx = w * 0.5f, hy = h * 0.5f;
    float invh = h > 1.0f ? 1.0f / h : 0.0f;
    int ix0 = i_clamp((int)(x + r + 1.5f), x0, x1), ix1 = i_clamp((int)(x + w - r - 1.5f), x0, x1);
    for (int py = y0; py < y1; py++) {
        float fy = (float)py + 0.5f;
        float t = clamp01((fy - y) * invh);
        uint32_t rgb = (c0 == c1) ? c0 : lerp_rgb(c0, c1, t);
        uint32_t base_a = (a0 == a1) ? (uint32_t)a0 : (uint32_t)(a0 + (int)((a1 - a0) * t + 0.5f));
        uint32_t *row = c->px + (py - c->y_off) * c->w;
        int mid_y = (fy >= y + 1.5f && fy <= y + h - 1.5f && ix0 < ix1);
        for (int px = x0; px < (mid_y ? ix0 : x1); px++) {
            float cov = clamp01(0.5f - sd_rrect((float)px + 0.5f, fy, cx, cy, hx, hy, r));
            if (cov > 0.0f) row[px] = blend_px(row[px], rgb, (uint32_t)(base_a * cov + 0.5f), c->premul);
        }
        if (mid_y) {
            if (!c->premul && base_a >= 255) {
                uint32_t solid = 0xFF000000u | rgb;
                for (int px = ix0; px < ix1; px++) row[px] = solid;
            } else if (c->premul) {
                uint32_t sr = ((rgb >> 16) & 0xFF) * base_a, sg = ((rgb >> 8) & 0xFF) * base_a, sb = (rgb & 0xFF) * base_a;
                uint32_t premul_src = (base_a << 24) | (((sr + 127) >> 8) << 16) | (((sg + 127) >> 8) << 8) | ((sb + 127) >> 8);
                uint32_t inv = 255 - base_a;
                for (int px = ix0; px < ix1; px++) {
                    uint32_t d = row[px];
                    if (d == 0) { row[px] = premul_src; continue; }
                    uint32_t oa = base_a + (((d >> 24) * inv + 127) >> 8); if (oa > 255) oa = 255;
                    uint32_t or_ = (sr + ((d >> 16) & 0xFF) * inv + 127) >> 8; if (or_ > oa) or_ = oa;
                    uint32_t og = (sg + ((d >> 8) & 0xFF) * inv + 127) >> 8; if (og > oa) og = oa;
                    uint32_t ob = (sb + (d & 0xFF) * inv + 127) >> 8; if (ob > oa) ob = oa;
                    row[px] = (oa << 24) | (or_ << 16) | (og << 8) | ob;
                }
            } else {
                for (int px = ix0; px < ix1; px++) row[px] = blend_px(row[px], rgb, base_a, 0);
            }
            for (int px = ix1; px < x1; px++) {
                float cov = clamp01(0.5f - sd_rrect((float)px + 0.5f, fy, cx, cy, hx, hy, r));
                if (cov > 0.0f) row[px] = blend_px(row[px], rgb, (uint32_t)(base_a * cov + 0.5f), c->premul);
            }
        }
    }
}

static inline void sdf_fill_rrect(Canvas *c, float x, float y, float w, float h, float r, uint32_t rgb, int a) {
    sdf_fill_rrect_grad(c, x, y, w, h, r, rgb, a, rgb, a);
}

static void sdf_stroke_rrect_grad(Canvas *c, float x, float y, float w, float h, float r, float sw, uint32_t rgb, int a0, int a1) {
    if (w <= 0.0f || h <= 0.0f) return;
    r = f_min(r, f_min(w * 0.5f, h * 0.5f));
    float hw = sw * 0.5f;
    int y0 = i_clamp((int)(y - sw) - 1, c->y_off, c->y_off + c->h), y1 = i_clamp((int)(y + h + sw) + 2, c->y_off, c->y_off + c->h);
    int x0 = i_clamp((int)(x - sw) - 1, 0, c->w), x1 = i_clamp((int)(x + w + sw) + 2, 0, c->w);
    if (x0 >= x1 || y0 >= y1) return;
    float cx = x + w * 0.5f, cy = y + h * 0.5f, hx = w * 0.5f, hy = h * 0.5f, invh = h > 1.0f ? 1.0f / h : 0.0f;
    int corner_l = i_clamp((int)(x + r + 1.5f), x0, x1), corner_r = i_clamp((int)(x + w - r - 1.5f), x0, x1);
    int skip_l = i_clamp((int)(x + sw + 2.0f), x0, x1), skip_r = i_clamp((int)(x + w - sw - 2.0f), x0, x1);
    for (int py = y0; py < y1; py++) {
        float fy = (float)py + 0.5f;
        uint32_t base_a = (a0 == a1) ? (uint32_t)a0 : (uint32_t)(a0 + (int)((a1 - a0) * clamp01((fy - y) * invh) + 0.5f));
        uint32_t *row = c->px + (py - c->y_off) * c->w;
        int skip_mid = (fy > y + r + sw + 1.5f && fy < y + h - r - sw - 1.5f && skip_l < skip_r);
        if (skip_mid) {
            for (int px = x0; px < skip_l; px++) {
                float d = f_abs((f_abs((float)px + 0.5f - cx) - hx) + hw) - hw;
                float cov = clamp01(0.5f - d);
                if (cov > 0.0f) row[px] = blend_px(row[px], rgb, (uint32_t)(base_a * cov + 0.5f), c->premul);
            }
            for (int px = skip_r; px < x1; px++) {
                float d = f_abs((f_abs((float)px + 0.5f - cx) - hx) + hw) - hw;
                float cov = clamp01(0.5f - d);
                if (cov > 0.0f) row[px] = blend_px(row[px], rgb, (uint32_t)(base_a * cov + 0.5f), c->premul);
            }
            continue;
        }
        /* Top/bottom corner + fast constant-alpha horizontal span */
        int has_span = (corner_l < corner_r);
        for (int px = x0; px < (has_span ? corner_l : x1); px++) {
            float d = f_abs(sd_rrect((float)px + 0.5f, fy, cx, cy, hx, hy, r) + hw) - hw;
            float cov = clamp01(0.5f - d);
            if (cov > 0.0f) row[px] = blend_px(row[px], rgb, (uint32_t)(base_a * cov + 0.5f), c->premul);
        }
        if (has_span) {
            float d = f_abs((f_abs(fy - cy) - hy) + hw) - hw;
            float cov = clamp01(0.5f - d);
            if (cov > 0.0f) {
                uint32_t sa = (uint32_t)(base_a * cov + 0.5f);
                for (int px = corner_l; px < corner_r; px++) row[px] = blend_px(row[px], rgb, sa, c->premul);
            }
            for (int px = corner_r; px < x1; px++) {
                float d2 = f_abs(sd_rrect((float)px + 0.5f, fy, cx, cy, hx, hy, r) + hw) - hw;
                float cov2 = clamp01(0.5f - d2);
                if (cov2 > 0.0f) row[px] = blend_px(row[px], rgb, (uint32_t)(base_a * cov2 + 0.5f), c->premul);
            }
        }
    }
}

static inline void shadow_dot(uint32_t *dst, float d, float blur, float invb, int max_a, int premul) {
    if (d >= blur) return;
    float t = clamp01(1.0f - f_max(d, 0.0f) * invb);
    uint32_t sa = (uint32_t)(max_a * t * t * t + 0.5f);
    if (sa > 0) *dst = blend_px(*dst, 0x000000, sa, premul);
}

static void sdf_rrect_shadow(Canvas *c, float x, float y, float w, float h, float r, float blur, float oy, int max_a) {
    int y0 = i_clamp((int)(y + oy - blur) - 1, c->y_off, c->y_off + c->h), y1 = i_clamp((int)(y + oy + h + blur) + 2, c->y_off, c->y_off + c->h);
    int x0 = i_clamp((int)(x - blur) - 1, 0, c->w), x1 = i_clamp((int)(x + w + blur) + 2, 0, c->w);
    if (x0 >= x1 || y0 >= y1) return;
    float cx = x + w * 0.5f, cy = y + oy + h * 0.5f, hx = w * 0.5f, hy = h * 0.5f, invb = 1.0f / f_max(1.0f, blur);
    float bcy = y + h * 0.5f, ir = f_max(0.0f, r - 1.5f), ir2 = ir * ir, lcx = x + r, rcx = x + w - r;
    int cov_l = i_clamp((int)(lcx + 1.0f), x0, x1), cov_r = i_clamp((int)(rcx - 1.0f), x0, x1);
    int cov_t = (int)(y + 2.0f), cov_b = (int)(y + h - 2.0f), has_mid = (cov_l < cov_r);
    for (int py = y0; py < y1; py++) {
        float fy = (float)py + 0.5f, bdy = fy - bcy, bdy2 = bdy * bdy;
        uint32_t *row = c->px + (py - c->y_off) * c->w;
        for (int px = x0; px < (has_mid ? cov_l : x1); px++) {
            float fx = (float)px + 0.5f, dx = fx - lcx;
            if ((dx >= 0.0f && py >= cov_t && py <= cov_b) || dx * dx + bdy2 < ir2) continue;
            shadow_dot(&row[px], sd_rrect(fx, fy, cx, cy, hx, hy, r), blur, invb, max_a, c->premul);
        }
        if (has_mid) {
            if (py < cov_t || py > cov_b) {
                float d = f_abs(fy - cy) - hy;
                if (d < blur) {
                    float t = clamp01(1.0f - f_max(d, 0.0f) * invb);
                    uint32_t sa = (uint32_t)(max_a * t * t * t + 0.5f);
                    if (sa > 0) {
                        for (int px = cov_l; px < cov_r; px++)
                            row[px] = (c->premul && !row[px]) ? (sa << 24) : blend_px(row[px], 0, sa, c->premul);
                    }
                }
            }
            for (int px = cov_r; px < x1; px++) {
                float fx = (float)px + 0.5f, dx = fx - rcx;
                if ((dx <= 0.0f && py >= cov_t && py <= cov_b) || dx * dx + bdy2 < ir2) continue;
                shadow_dot(&row[px], sd_rrect(fx, fy, cx, cy, hx, hy, r), blur, invb, max_a, c->premul);
            }
        }
    }
}

static void sdf_circle(Canvas *c, float cx, float cy, float r, uint32_t rgb, int a) {
    int y0 = i_clamp((int)(cy - r) - 1, c->y_off, c->y_off + c->h), y1 = i_clamp((int)(cy + r) + 2, c->y_off, c->y_off + c->h);
    int x0 = i_clamp((int)(cx - r) - 1, 0, c->w), x1 = i_clamp((int)(cx + r) + 2, 0, c->w);
    for (int py = y0; py < y1; py++) {
        float dy = (float)py + 0.5f - cy;
        uint32_t *row = c->px + (py - c->y_off) * c->w;
        for (int px = x0; px < x1; px++) {
            float dx = (float)px + 0.5f - cx;
            float cov = clamp01(0.5f - (f_sqrt(dx * dx + dy * dy) - r));
            if (cov > 0.0f) row[px] = blend_px(row[px], rgb, (uint32_t)(a * cov + 0.5f), c->premul);
        }
    }
}

static void sdf_arc_ring(Canvas *c, float cx, float cy, float r, float sw, float prog, uint32_t trk_rgb, int trk_a, uint32_t acc_rgb) {
    float hw = sw * 0.5f, pad = r + hw + 2.0f;
    int y0 = i_clamp((int)(cy - pad), c->y_off, c->y_off + c->h), y1 = i_clamp((int)(cy + pad) + 1, c->y_off, c->y_off + c->h);
    int x0 = i_clamp((int)(cx - pad), 0, c->w), x1 = i_clamp((int)(cx + pad) + 1, 0, c->w);
    if (x0 >= x1 || y0 >= y1) return;
    prog = clamp01(prog);
    float sweep = 6.2831853f * prog, ap = sweep * 0.5f, mid = -1.5707963f + ap;
    float ca = f_cos(mid), sa = f_sin(mid), scx = f_sin(ap), scy = f_cos(ap);
    for (int py = y0; py < y1; py++) {
        float dy = (float)py + 0.5f - cy;
        uint32_t *row = c->px + (py - c->y_off) * c->w;
        for (int px = x0; px < x1; px++) {
            float dx = (float)px + 0.5f - cx;
            float dist_r = f_sqrt(dx * dx + dy * dy);
            float ct = clamp01(0.5f - (f_abs(dist_r - r) - hw));
            if (ct > 0.0f && trk_a > 0) row[px] = blend_px(row[px], trk_rgb, (uint32_t)(trk_a * ct + 0.5f), c->premul);
            if (prog > 0.002f) {
                float d;
                if (prog >= 0.998f) d = f_abs(dist_r - r);
                else {
                    float qx = f_abs(dx * sa - dy * ca), qy = dx * ca + dy * sa;
                    d = (scy * qx > scx * qy)
                        ? f_sqrt((qx - r * scx) * (qx - r * scx) + (qy - r * scy) * (qy - r * scy))
                        : f_abs(dist_r - r);
                }
                float ca_cov = clamp01(0.5f - (d - hw));
                if (ca_cov > 0.0f) row[px] = blend_px(row[px], acc_rgb, (uint32_t)(255.0f * ca_cov + 0.5f), c->premul);
            }
        }
    }
}

static void sdf_seg(Canvas *c, float x1, float y1, float x2, float y2, float sw, uint32_t rgb, int a) {
    float hw = sw * 0.5f, pad = hw + 1.5f;
    int py0 = i_clamp((int)(f_min(y1, y2) - pad), c->y_off, c->y_off + c->h);
    int py1 = i_clamp((int)(f_max(y1, y2) + pad) + 1, c->y_off, c->y_off + c->h);
    int px0 = i_clamp((int)(f_min(x1, x2) - pad), 0, c->w);
    int px1 = i_clamp((int)(f_max(x1, x2) + pad) + 1, 0, c->w);
    if (px0 >= px1 || py0 >= py1) return;
    float vx = x2 - x1, vy = y2 - y1, vv = vx * vx + vy * vy;
    float inv_vv = vv > 1e-6f ? 1.0f / vv : 0.0f;
    for (int py = py0; py < py1; py++) {
        float fy = (float)py + 0.5f - y1;
        uint32_t *row = c->px + (py - c->y_off) * c->w;
        for (int px = px0; px < px1; px++) {
            float fx = (float)px + 0.5f - x1;
            float h = clamp01((fx * vx + fy * vy) * inv_vv);
            float ex = fx - vx * h, ey = fy - vy * h;
            float cov = clamp01(0.5f - (f_sqrt(ex * ex + ey * ey) - hw));
            if (cov > 0.0f) row[px] = blend_px(row[px], rgb, (uint32_t)(a * cov + 0.5f), c->premul);
        }
    }
}

static void sdf_checkmark(Canvas *c, float cx, float cy, float sz, float sw, float prog, uint32_t rgb, int a) {
    if (prog <= 0.01f) return;
    float x0 = cx - sz * 0.34f, y0 = cy + sz * 0.02f;
    float x1 = cx - sz * 0.08f, y1 = cy + sz * 0.28f;
    float x2 = cx + sz * 0.38f, y2 = cy - sz * 0.26f;
    if (prog >= 0.99f) { sdf_seg(c, x0, y0, x1, y1, sw, rgb, a); sdf_seg(c, x1, y1, x2, y2, sw, rgb, a); return; }
    if (prog <= 0.38f) {
        float t = prog / 0.38f;
        sdf_seg(c, x0, y0, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, sw, rgb, a);
    } else {
        float t = (prog - 0.38f) / 0.62f;
        sdf_seg(c, x0, y0, x1, y1, sw, rgb, a);
        sdf_seg(c, x1, y1, x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, sw, rgb, a);
    }
}

/* ==================== Dynamic Win10/11, DWM, Autostart & COM Shortcut Helpers ==================== */
static void enable_dpi_v2(void) {
    typedef BOOL(WAPI * ctx_t)(void *); typedef BOOL(WAPI * aw_t)(void);
    HMODULE u = GetModuleHandleW(L"user32.dll");
    ctx_t f1 = (ctx_t)GetProcAddress(u, "SetProcessDpiAwarenessContext");
    if (f1 && f1((void *)(intptr_t)-4)) return;
    aw_t f2 = (aw_t)GetProcAddress(u, "SetProcessDPIAware");
    if (f2) f2();
}
static int get_win_dpi(HWND h) {
    typedef UINT(WAPI * fn_t)(HWND);
    static fn_t fn = NULL; static int init = 0;
    if (!init) { fn = (fn_t)GetProcAddress(GetModuleHandleW(L"user32.dll"), "GetDpiForWindow"); init = 1; }
    int d = (fn && h) ? (int)fn(h) : 96;
    return d >= 96 ? d : 96;
}
static int get_metric_dpi(int idx, int dpi) {
    typedef INT(WAPI * fn_t)(INT, UINT);
    static fn_t fn = NULL; static int init = 0;
    if (!init) { fn = (fn_t)GetProcAddress(GetModuleHandleW(L"user32.dll"), "GetSystemMetricsForDpi"); init = 1; }
    int v = fn ? fn(idx, (UINT)dpi) : GetSystemMetrics(idx);
    return v > 16 ? v : 16;
}
static BOOL query_proc_mem(DWORD pid, SIZE_T *ws, SIZE_T *priv_ws, SIZE_T *priv) {
    typedef LONG(WAPI * ntq_t)(HANDLE, UINT, void *, ULONG_PTR, DWORD *);
    typedef BOOL(WAPI * pmc_t)(HANDLE, PROCESS_MEMORY_COUNTERS_EX *, DWORD);
    static ntq_t ntq = NULL; static pmc_t pmc = NULL; static int init = 0;
    if (!init) {
        ntq = (ntq_t)GetProcAddress(GetModuleHandleW(L"ntdll.dll"), "NtQueryInformationProcess");
        pmc = (pmc_t)GetProcAddress(GetModuleHandleW(L"kernel32.dll"), "K32GetProcessMemoryInfo");
        init = 1;
    }
    HANDLE h = pid ? OpenProcess(0x1010, 0, pid) : GetCurrentProcess();
    if (!h && pid) h = OpenProcess(0x1000, 0, pid);
    if (!h) return 0;
    BOOL ok = 0;
    if (ntq) {
        SIZE_T vm[14]; DWORD ret = 0; memset(vm, 0, sizeof(vm));
        if (ntq(h, 3, vm, sizeof(vm), &ret) == 0 && ret >= 104) {
            if (ws) *ws = vm[4];
            if (priv) *priv = vm[11];
            if (priv_ws) *priv_ws = vm[12];
            ok = 1;
        }
    }
    if (!ok && pmc) {
        PROCESS_MEMORY_COUNTERS_EX c; memset(&c, 0, sizeof(c)); c.cb = sizeof(c);
        if (pmc(h, &c, c.cb)) {
            if (ws) *ws = c.WorkingSetSize;
            if (priv) *priv = c.PrivateUsage;
            if (priv_ws) *priv_ws = c.WorkingSetSize;
            ok = 1;
        }
    }
    if (pid) CloseHandle(h);
    return ok;
}
static void trim_working_set(void) {
    typedef BOOL(WAPI * fn_t)(HANDLE);
    static fn_t fn = NULL; static int init = 0;
    if (!init) { fn = (fn_t)GetProcAddress(GetModuleHandleW(L"kernel32.dll"), "K32EmptyWorkingSet"); init = 1; }
    HeapCompact(GetProcessHeap(), 0);
    if (fn) fn(GetCurrentProcess());
}
static BOOL apply_dwm(HWND h, const Theme *th) {
    typedef LONG(WAPI * dwm_t)(HWND, DWORD, const void *, DWORD);
    static dwm_t fn = NULL; static int init = 0;
    if (!init) { HMODULE m = LoadLibraryW(L"dwmapi.dll"); if (m) fn = (dwm_t)GetProcAddress(m, "DwmSetWindowAttribute"); init = 1; }
    if (!fn || !h) return 0;
    INT dark = th->is_dark ? 1 : 0, corner = 2, backdrop = 3;
    DWORD border = to_cref(th->border);
    fn(h, 20, &dark, sizeof(dark));
    LONG hr = fn(h, 33, &corner, sizeof(corner));
    fn(h, 34, &border, sizeof(border));
    fn(h, 38, &backdrop, sizeof(backdrop));
    return hr == 0;
}

/* Dynamic advapi32.dll autostart (never loaded at resident startup) */
#define RUN_KEY L"Software\\Microsoft\\Windows\\CurrentVersion\\Run"
static BOOL autostart_query(LPWSTR out, size_t cap) {
    if (out && cap) out[0] = 0;
    HMODULE adv = LoadLibraryW(L"advapi32.dll"); if (!adv) return 0;
    LONG(WAPI * ro)(void *, LPCWSTR, DWORD, DWORD, void **) = (void *)GetProcAddress(adv, "RegOpenKeyExW");
    LONG(WAPI * rq)(void *, LPCWSTR, DWORD *, DWORD *, BYTE *, DWORD *) = (void *)GetProcAddress(adv, "RegQueryValueExW");
    LONG(WAPI * rc)(void *) = (void *)GetProcAddress(adv, "RegCloseKey");
    void *hk = NULL; BOOL found = 0;
    if (ro && rq && rc && ro(HKCU_, RUN_KEY, 0, 0x20019, &hk) == 0) {
        WCHAR buf[520]; DWORD sz = sizeof(buf), tp = 0;
        if (rq(hk, L"JotPill", NULL, &tp, (BYTE *)buf, &sz) == 0 && buf[0]) { if (out && cap) wcpy(out, cap, buf); found = 1; }
        rc(hk);
    }
    FreeLibrary(adv); return found;
}
static void get_deployed_gui_exe(LPWSTR out, size_t cap) {
    get_data_dir(out, cap); wcat(out, cap, L"\\bin\\jotpillw.exe");
    if (GetFileAttributesW(out) != (DWORD)-1) return;
    WCHAR cur[520]; dir_of_self(cur, 520); wcat(cur, 520, L"jotpillw.exe");
    if (GetFileAttributesW(cur) != (DWORD)-1) { wcpy(out, cap, cur); return; }
    GetModuleFileNameW(NULL, out, (DWORD)cap);
}
static BOOL autostart_set(BOOL enable) {
    HMODULE adv = LoadLibraryW(L"advapi32.dll"); if (!adv) return 0;
    LONG(WAPI * rcr)(void *, LPCWSTR, DWORD, LPWSTR, DWORD, DWORD, void *, void **, DWORD *) = (void *)GetProcAddress(adv, "RegCreateKeyExW");
    LONG(WAPI * rs)(void *, LPCWSTR, DWORD, DWORD, const BYTE *, DWORD) = (void *)GetProcAddress(adv, "RegSetValueExW");
    LONG(WAPI * rd)(void *, LPCWSTR) = (void *)GetProcAddress(adv, "RegDeleteValueW");
    LONG(WAPI * rc)(void *) = (void *)GetProcAddress(adv, "RegCloseKey");
    void *hk = NULL; BOOL ok = 0;
    if (rcr && rc && rcr(HKCU_, RUN_KEY, 0, NULL, 0, 2, NULL, &hk, NULL) == 0) {
        if (enable && rs) {
            WCHAR exe[520], cmd[540]; get_deployed_gui_exe(exe, 520);
            wcpy(cmd, 540, L"\""); wcat(cmd, 540, exe); wcat(cmd, 540, L"\"");
            ok = (rs(hk, L"JotPill", 0, 1, (const BYTE *)cmd, (DWORD)((wlen(cmd) + 1) * sizeof(WCHAR))) == 0);
        } else if (!enable && rd) { rd(hk, L"JotPill"); ok = 1; }
        rc(hk);
    }
    FreeLibrary(adv); return ok;
}

/* Dynamic ole32.dll COM IShellLinkW + SHGetKnownFolderPath (never loaded at resident startup) */
static BOOL known_folder(const GUID *fid, LPCWSTR env_ov, LPWSTR out, size_t cap) {
    if (env_ov && GetEnvironmentVariableW(env_ov, out, (DWORD)cap) > 0 && out[0]) return 1;
    LONG(WAPI * kf)(const GUID *, DWORD, HANDLE, LPWSTR *) = (void *)GetProcAddress(GetModuleHandleW(L"shell32.dll"), "SHGetKnownFolderPath");
    HMODULE ole = LoadLibraryW(L"ole32.dll");
    void(WAPI * cf)(void *) = ole ? (void *)GetProcAddress(ole, "CoTaskMemFree") : NULL;
    LPWSTR p = NULL; BOOL ok = 0;
    if (kf && cf && kf(fid, 0, NULL, &p) == 0 && p) { wcpy(out, cap, p); cf(p); ok = 1; }
    if (ole) FreeLibrary(ole);
    return ok;
}
static BOOL create_lnk(LPCWSTR lnk, LPCWSTR target, LPCWSTR wdir) {
    static const GUID CLSID_SL = {0x00021401, 0, 0, {0xC0, 0, 0, 0, 0, 0, 0, 0x46}};
    static const GUID IID_SLW = {0x000214F9, 0, 0, {0xC0, 0, 0, 0, 0, 0, 0, 0x46}};
    static const GUID IID_PF = {0x0000010B, 0, 0, {0xC0, 0, 0, 0, 0, 0, 0, 0x46}};
    HMODULE ole = LoadLibraryW(L"ole32.dll"); if (!ole) return 0;
    LONG(WAPI * ci)(void *) = (void *)GetProcAddress(ole, "CoInitialize");
    void(WAPI * cu)(void) = (void *)GetProcAddress(ole, "CoUninitialize");
    LONG(WAPI * cc)(const GUID *, void *, DWORD, const GUID *, void **) = (void *)GetProcAddress(ole, "CoCreateInstance");
    BOOL ok = 0;
    if (ci && cu && cc) {
        LONG hr_i = ci(NULL); void *sl = NULL, *pf = NULL;
        if (cc(&CLSID_SL, NULL, 1, &IID_SLW, &sl) == 0 && sl) {
            void **vt = *(void ***)sl;
            ((LONG(WAPI *)(void *, LPCWSTR))vt[20])(sl, target);
            ((LONG(WAPI *)(void *, LPCWSTR))vt[9])(sl, wdir);
            ((LONG(WAPI *)(void *, LPCWSTR))vt[7])(sl, L"JotPill \u2014 Ultra-Low-RAM Floating Todo Capsule");
            ((LONG(WAPI *)(void *, LPCWSTR, INT))vt[17])(sl, target, 0);
            if (((LONG(WAPI *)(void *, const GUID *, void **))vt[0])(sl, &IID_PF, &pf) == 0 && pf) {
                void **pvt = *(void ***)pf;
                ok = (((LONG(WAPI *)(void *, LPCWSTR, BOOL))pvt[6])(pf, lnk, 1) == 0);
                ((ULONG_PTR(WAPI *)(void *))pvt[2])(pf);
            }
            ((ULONG_PTR(WAPI *)(void *))vt[2])(sl);
        }
        if (hr_i == 0 || hr_i == 1) cu();
    }
    FreeLibrary(ole); return ok;
}
static BOOL install_shortcuts_impl(LPWSTR out_d, size_t dc, LPWSTR out_p, size_t pc, BOOL rm_only) {
    static const GUID FID_DESK = {0xB4BFCC3A, 0xDB2C, 0x424C, {0xB0, 0x29, 0x7F, 0xE9, 0x9A, 0x87, 0xC6, 0x41}};
    static const GUID FID_PROG = {0xA77F5D77, 0x2E2B, 0x44C3, {0xA6, 0xA2, 0xAB, 0xA6, 0x01, 0x05, 0x4A, 0x51}};
    WCHAR *buf = (WCHAR *)halloc(8 * 520 * sizeof(WCHAR));
    if (!buf) return 0;
    WCHAR *desk = buf, *prog = buf + 520, *bindir = buf + 1040, *sdir = buf + 1560;
    WCHAR *dw = buf + 2080, *dc_ = buf + 2600, *sw = buf + 3120, *sc = buf + 3640;
    BOOL ok = 0;
    if (known_folder(&FID_DESK, L"JOTPILL_TEST_DESKTOP", desk, 520) && known_folder(&FID_PROG, L"JOTPILL_TEST_PROGRAMS", prog, 520)) {
        ensure_dirs(desk); ensure_dirs(prog);
        wcpy(out_d, dc, desk); wcat(out_d, dc, L"\\JotPill.lnk"); wcpy(out_p, pc, prog); wcat(out_p, pc, L"\\JotPill.lnk");
        void(WAPI * scn)(LONG, UINT, void *, void *) = (void *)GetProcAddress(GetModuleHandleW(L"shell32.dll"), "SHChangeNotify");
        if (rm_only) { BOOL a = DeleteFileW(out_d), b = DeleteFileW(out_p); if ((a || b) && scn) scn(0x08000000, 0, NULL, NULL); ok = a || b; }
        else {
            get_data_dir(bindir, 520); wcat(bindir, 520, L"\\bin"); ensure_dirs(bindir); dir_of_self(sdir, 520);
            wcpy(sw, 520, sdir); wcat(sw, 520, L"jotpillw.exe"); wcpy(sc, 520, sdir); wcat(sc, 520, L"jotpill.exe");
            wcpy(dw, 520, bindir); wcat(dw, 520, L"\\jotpillw.exe"); wcpy(dc_, 520, bindir); wcat(dc_, 520, L"\\jotpill.exe");
            if (GetFileAttributesW(sw) != (DWORD)-1 && wicmp(sw, dw) != 0) CopyFileW(sw, dw, 0);
            if (GetFileAttributesW(sc) != (DWORD)-1 && wicmp(sc, dc_) != 0) CopyFileW(sc, dc_, 0);
            LPCWSTR tgt = (GetFileAttributesW(dw) != (DWORD)-1) ? dw : (GetFileAttributesW(sw) != (DWORD)-1 ? sw : dc_);
            ok = create_lnk(out_d, tgt, bindir) && create_lnk(out_p, tgt, bindir);
            if (ok && scn && !GetEnvironmentVariableW(L"JOTPILL_TEST_DESKTOP", desk, 16)) scn(0x08000000, 0, NULL, NULL);
        }
    }
    hfree(buf); return ok;
}

/* ==================== Application State & Geometry ==================== */
typedef struct {
    HINSTANCE hinst;
    Config cfg;
    TaskList tl;
    UndoSnap undo[5];
    int undo_n;
    int dpi; float scale;
    WCHAR font_name[48];
    HWND hwnd_pill, hwnd_card, hwnd_edit;
    WNDPROC orig_edit_proc;
    HCURSOR cur_arrow, cur_ibeam, cur_hand;
    HICON icon_sm, icon_big;
    BOOL tray_added, hk_reg, win11_corners;
    /* Card fonts & edit brush (created on expand, destroyed immediately on collapse!) */
    HFONT f_title, f_body, f_small, f_chip, f_tip, f_edit;
    int fh_title, fh_body, fh_small, fh_chip, fh_tip;
    HBRUSH br_edit;
    /* Pill state */
    BOOL pill_hover, pill_track, pill_down, pill_drag, tucked, tuck_anim, tuck_target;
    POINT drag_pt, drag_win;
    int focus_idx, tuck_side, tuck_x0, tuck_x1, tuck_y;
    uint64_t tuck_t0;
    WCHAR osd[32];
    /* Card state */
    BOOL expanded, in_menu, ime_comp, edit_focus, show_undo, card_track, card_drag, anim_exp;
    int edit_orig_idx, filter_mode, scroll_y, sel_row;
    int hov_zone, hov_row, hov_act; /* hover tuple diffing */
    int anim_x, anim_y0, anim_y1; uint64_t anim_t0;
    int chk_orig_idx, chk_target; float chk_t; uint64_t chk_t0;
    WCHAR ram_lbl[32];
    RECT rc_btn[4], rc_tab[3], rc_inp, rc_hdr, rc_clear, rc_undo;
    int vis_idx[512], vis_n;
} App;

static App g;

static inline int px(float v) { int r = (int)(v * g.scale + 0.5f); return r > 1 ? r : 1; }
static inline float fpx(float v) { return v * g.scale; }
static const Theme *cur_th(void) { return &THEMES[i_clamp(g.cfg.theme, 0, 3)]; }
static void pill_size(int *w, int *h) {
    *w = px((float)((g.cfg.pill_mode ? PILL_W_FOCUS : PILL_W_COMPACT) + PILL_PAD * 2));
    *h = px((float)(PILL_H + PILL_PAD * 2));
}
static RECT work_area(HWND h) {
    POINT z = {0, 0};
    HMONITOR m = h ? MonitorFromWindow(h, 2) : MonitorFromPoint(z, 2);
    MONITORINFO mi; mi.cbSize = sizeof(mi);
    if (m && GetMonitorInfoW(m, &mi)) return mi.rcWork;
    RECT d = {0, 0, 1920, 1040}; return d;
}
static void clamp_pos(int *x, int *y, int w, int h, RECT wa, int m) {
    int minx = wa.left + m, maxx = wa.right - w - m; if (maxx < minx) maxx = minx;
    int miny = wa.top + m, maxy = wa.bottom - h - m; if (maxy < miny) maxy = miny;
    *x = i_clamp(*x, minx, maxx); *y = i_clamp(*y, miny, maxy);
}
static void pill_untucked_pos(int *x, int *y) {
    int pw, ph; pill_size(&pw, &ph);
    RECT wa = work_area(g.hwnd_pill);
    if (g.cfg.has_pos) { *x = g.cfg.x; *y = g.cfg.y; clamp_pos(x, y, pw, ph, wa, 0); }
    else { *x = wa.right - pw - px(18); *y = wa.top + px(14); clamp_pos(x, y, pw, ph, wa, px(4)); }
}
static int detect_tuck(int x, int pw) {
    if (!g.cfg.edge_tuck) return 0;
    RECT wa = work_area(g.hwnd_pill);
    int th = px(24);
    if (x - wa.left <= th) return -1;
    if ((wa.right - pw) - x <= th) return 1;
    return 0;
}
static int tucked_x(int side, int pw) {
    RECT wa = work_area(g.hwnd_pill);
    int pad = px(PILL_PAD), vis = px(TUCK_VIS);
    return (side > 0) ? (wa.right - pad - vis) : (wa.left - (pw - pad - vis));
}

static void undo_push(void) {
    if (g.undo_n == 5) {
        hfree(g.undo[0].items);
        for (int i = 0; i < 4; i++) g.undo[i] = g.undo[i + 1];
        g.undo_n = 4;
    }
    UndoSnap *s = &g.undo[g.undo_n++];
    s->count = g.tl.count;
    s->items = g.tl.count ? (Task *)halloc((SIZE_T)g.tl.count * sizeof(Task)) : NULL;
    if (s->items) memcpy(s->items, g.tl.items, (SIZE_T)g.tl.count * sizeof(Task));
}
static BOOL undo_pop(void) {
    if (g.undo_n <= 0) return 0;
    UndoSnap s = g.undo[--g.undo_n];
    tl_free(&g.tl);
    g.tl.items = s.items; g.tl.count = g.tl.cap = s.count;
    tl_save(&g.tl);
    return 1;
}

static void cache_task_widths(HDC dc);
static void sync_visible(void) {
    g.vis_n = build_sorted(&g.tl, g.filter_mode, g.vis_idx, 512);
    if (g.f_body && g.f_chip) { HDC dc = GetDC(NULL); cache_task_widths(dc); ReleaseDC(NULL, dc); }
    int lh = px(LIST_BOT - LIST_TOP), ch = g.vis_n * px(ROW_H);
    int ms = ch > lh ? ch - lh : 0;
    g.scroll_y = i_clamp(g.scroll_y, 0, ms);
    if (g.vis_n == 0) g.sel_row = -1;
    else if (g.sel_row >= g.vis_n) g.sel_row = g.vis_n - 1;
}
static void refresh_ram_lbl(void) {
    SIZE_T ws = 0, pws = 0, priv = 0;
    if (!query_proc_mem(0, &ws, &pws, &priv)) { wcpy(g.ram_lbl, 32, L"-- KB RAM"); return; }
    SIZE_T d = pws ? pws : ws; g.ram_lbl[0] = 0;
    if (d < 1024 * 1024) { wcat_i(g.ram_lbl, 32, (int64_t)((d + 512) / 1024)); wcat(g.ram_lbl, 32, L" KB RAM"); }
    else { wcat_f(g.ram_lbl, 32, (double)d / 1048576.0, 2); wcat(g.ram_lbl, 32, L" MB RAM"); }
}

static HFONT make_font(float logical_px, int bold, DWORD quality) {
    return CreateFontW(-px(logical_px), 0, 0, 0, bold ? 600 : 400, 0, 0, 0, 1, 0, 0, quality, 0, g.font_name);
}
static void pick_font_name(void) {
    static const LPCWSTR chain[3] = {L"Segoe UI Variable Text", L"Segoe UI", L"Microsoft YaHei UI"};
    HDC hdc = GetDC(NULL);
    wcpy(g.font_name, 48, chain[2]);
    for (int i = 0; i < 3; i++) {
        HFONT f = CreateFontW(-14, 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0, chain[i]);
        if (f) {
            HGDIOBJ old = SelectObject(hdc, f);
            TEXTMETRICW tm; BOOL ok = GetTextMetricsW(hdc, &tm);
            SelectObject(hdc, old); DeleteObject(f);
            if (ok && tm.tmHeight > 0) { wcpy(g.font_name, 48, chain[i]); break; }
        }
    }
    ReleaseDC(NULL, hdc);
}

/* ==================== PillWindow PARGB SDF + Zero-Halo Text ==================== */
static HBITMAP make_dib(HDC dc, int w, int h, uint32_t **bits) {
    BITMAPINFO bi; memset(&bi, 0, sizeof(bi));
    bi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
    bi.bmiHeader.biWidth = w; bi.bmiHeader.biHeight = -h; bi.bmiHeader.biPlanes = 1; bi.bmiHeader.biBitCount = 32;
    return CreateDIBSection(dc, &bi, 0, (void **)bits, NULL, 0);
}

static void draw_pargb_text(Canvas *c, HFONT font, LPCWSTR text, int rx, int ry, int rw, int rh, uint32_t rgb, int alpha, UINT flags) {
    if (!text || !*text || rw <= 2 || rh <= 2) return;
    HDC sdc = GetDC(NULL), mdc = CreateCompatibleDC(sdc);
    uint32_t *tpx = NULL;
    HBITMAP bmp = make_dib(mdc, rw, rh, &tpx);
    if (bmp && tpx) {
        HGDIOBJ ob = SelectObject(mdc, bmp), of = SelectObject(mdc, font);
        SetTextColor(mdc, 0x00FFFFFF); SetBkMode(mdc, 1);
        RECT r = {0, 0, rw, rh};
        DrawTextW(mdc, text, -1, &r, flags | DT_SINGLELINE_ | DT_VCENTER_ | DT_NOPREFIX_);
        GdiFlush();
        for (int y = 0; y < rh; y++) {
            int dy = ry + y; if (dy < 0 || dy >= c->h) continue;
            uint32_t *dst = c->px + dy * c->w; const uint32_t *src = tpx + y * rw;
            for (int x = 0; x < rw; x++) {
                int dx = rx + x; if (dx < 0 || dx >= c->w) continue;
                uint32_t cov = src[x] & 0xFF;
                if (cov) dst[dx] = blend_px(dst[dx], rgb, (cov * (uint32_t)alpha + 127) >> 8, 1);
            }
        }
        SelectObject(mdc, of); SelectObject(mdc, ob); DeleteObject(bmp);
    }
    DeleteDC(mdc); ReleaseDC(NULL, sdc);
}

static void paint_pill_canvas(Canvas *c, HFONT f_main, HFONT f_badge) {
    const Theme *th = cur_th();
    float pad = fpx(PILL_PAD), cx0 = pad, cy0 = pad, cw = (float)c->w - pad * 2.0f, ch = (float)c->h - pad * 2.0f;
    float rad = ch * 0.5f;
    sdf_rrect_shadow(c, cx0, cy0, cw, ch, rad, fpx(6.5f), fpx(2.4f), th->is_dark ? 92 : 56);
    sdf_fill_rrect_grad(c, cx0, cy0, cw, ch, rad, adj_rgb(th->pill_bg, th->is_dark ? 0.06f : 0.03f), th->pill_alpha, adj_rgb(th->pill_bg, -0.04f), th->pill_alpha);
    int top_a = g.pill_hover ? th->hover_border_a : th->border_a;
    sdf_stroke_rrect_grad(c, cx0, cy0, cw, ch, rad, f_max(1.0f, fpx(1.05f)), th->border_rgb, top_a, top_a / 3 > 10 ? top_a / 3 : 10);

    if (g.tucked && !g.tuck_anim && g.tuck_side) {
        float bw = fpx(3.2f), bh = fpx(16.0f), by = cy0 + (ch - bh) * 0.5f;
        float bx = (g.tuck_side > 0) ? (cx0 + fpx(4.2f)) : (cx0 + cw - fpx(4.2f) - bw);
        sdf_fill_rrect(c, bx - fpx(1.5f), by - fpx(1.5f), bw + fpx(3.0f), bh + fpx(3.0f), (bw + fpx(3.0f)) * 0.5f, th->accent, 55);
        sdf_fill_rrect(c, bx, by, bw, bh, bw * 0.5f, th->accent, 255);
        return;
    }

    int done = 0, focus_idx[512];
    for (int i = 0; i < g.tl.count; i++) if (g.tl.items[i].done) done++;
    int pend = g.tl.count - done;
    int fn = build_sorted(&g.tl, 1, focus_idx, 512);
    float prog = g.tl.count > 0 ? (float)done / (float)g.tl.count : 1.0f;

    float rcx = cx0 + fpx(19.0f), rcy = cy0 + ch * 0.5f;
    sdf_arc_ring(c, rcx, rcy, fpx(8.0f), fpx(2.2f), prog, th->track_rgb, th->track_a, th->accent);
    if (pend > 0) {
        sdf_circle(c, rcx, rcy, fpx(4.2f), th->accent, 62);
        sdf_circle(c, rcx, rcy, fpx(2.3f), th->accent, 255);
    } else {
        sdf_checkmark(c, rcx, rcy, fpx(7.8f), fpx(1.7f), 1.0f, th->accent, 255);
    }

    int tx = (int)(cx0 + fpx(33.0f));
    if (g.osd[0]) {
        draw_pargb_text(c, f_main, g.osd, tx, (int)cy0, (int)(cx0 + cw - fpx(10.0f)) - tx, (int)ch, th->accent, 255, DT_LEFT_ | DT_END_ELLIPSIS_);
    } else if (g.cfg.pill_mode == 1) {
        if (fn > 0) {
            const Task *top = &g.tl.items[focus_idx[g.focus_idx % fn]];
            if (top->priority == 1 || top->priority == 2) {
                sdf_circle(c, (float)tx + fpx(3.0f), rcy, fpx(2.6f), top->priority == 1 ? th->prio_hi : th->prio_med, 255);
                tx += px(10.0f);
            }
            int rpad = px(12.0f);
            if (fn > 1) {
                WCHAR btxt[16], num[12]; wcpy(btxt, 16, L"+"); fmt_i(num, 12, fn - 1); wcat(btxt, 16, num);
                int bw = px(fn > 10 ? 28.0f : 23.0f), bh = px(18.0f);
                int bx = (int)(cx0 + cw) - rpad - bw, by = (int)(rcy - bh * 0.5f);
                sdf_fill_rrect(c, (float)bx, (float)by, (float)bw, (float)bh, bh * 0.5f, th->accent, 38);
                draw_pargb_text(c, f_badge, btxt, bx, by, bw, bh, th->accent, 255, DT_CENTER_);
                rpad += bw + px(6.0f);
            }
            draw_pargb_text(c, f_main, top->title, tx, (int)cy0, (int)(cx0 + cw) - rpad - tx, (int)ch, th->text, 245, DT_LEFT_ | DT_END_ELLIPSIS_);
        } else {
            draw_pargb_text(c, f_main, L"\u5168\u90E8\u5B8C\u6210 \u00B7 \u70B9\u51FB\u8BB0\u5F55", tx, (int)cy0, (int)(cx0 + cw - fpx(12.0f)) - tx, (int)ch, th->muted, 235, DT_LEFT_ | DT_END_ELLIPSIS_);
        }
    } else {
        WCHAR lbl[32], num[12];
        if (pend > 0) { fmt_i(num, 12, pend); wcpy(lbl, 32, num); wcat(lbl, 32, L" \u5F85\u529E"); }
        else wcpy(lbl, 32, L"\u2713 \u5B8C\u6210");
        draw_pargb_text(c, f_main, lbl, tx, (int)cy0, (int)(cx0 + cw - fpx(8.0f)) - tx, (int)ch, pend > 0 ? th->text : th->accent, 248, DT_LEFT_);
    }
}

static void render_pill(int ov_x, int ov_y, BOOL has_ov) {
    if (!g.hwnd_pill) return;
    int pw, ph, x, y; pill_size(&pw, &ph);
    if (has_ov) { x = ov_x; y = ov_y; }
    else if (g.tucked && g.tuck_side) { pill_untucked_pos(&x, &y); x = tucked_x(g.tuck_side, pw); }
    else {
        RECT r; if (GetWindowRect(g.hwnd_pill, &r)) { x = r.left; y = r.top; } else pill_untucked_pos(&x, &y);
        clamp_pos(&x, &y, pw, ph, work_area(g.hwnd_pill), 0);
    }
    HDC sdc = GetDC(NULL), mdc = CreateCompatibleDC(sdc);
    uint32_t *bits = NULL;
    HBITMAP bmp = make_dib(mdc, pw, ph, &bits);
    if (bmp && bits) {
        HGDIOBJ ob = SelectObject(mdc, bmp);
        Canvas cv = {bits, pw, ph, 0, 1};
        HFONT fm = make_font(12.2f, 0, 4), fb = make_font(10.5f, 1, 4);
        paint_pill_canvas(&cv, fm, fb);
        DeleteObject(fm); DeleteObject(fb);
        POINT pd = {x, y}, ps = {0, 0}; SIZE sz = {pw, ph};
        BYTE ca = (BYTE)i_clamp((255 * g.cfg.opacity + 50) / 100, 120, 255);
        BLENDFUNCTION bf = {0, 0, ca, 1};
        UpdateLayeredWindow(g.hwnd_pill, sdc, &pd, &sz, mdc, &ps, 0, &bf, ULW_ALPHA_);
        SelectObject(mdc, ob); DeleteObject(bmp);
    }
    DeleteDC(mdc); ReleaseDC(NULL, sdc);
}

/* ==================== CardWindow 64px Banded SDF + ClearType Paint ==================== */
static void update_card_rects(void) {
    int cw = px(CARD_W), ch = px(CARD_H), bsz = px(26), gap = px(4), ty = px(9), re = cw - px(10);
    for (int i = 3; i >= 0; i--) {
        g.rc_btn[i] = (RECT){re - bsz, ty, re, ty + bsz};
        re -= bsz + gap;
    }
    g.rc_hdr = (RECT){0, 0, g.rc_btn[0].left - px(4), px(HDR_H)};
    g.rc_inp = (RECT){px(12), px(INP_TOP + 4), cw - px(12), px(INP_TOP + 38)};
    int tx = px(12), tw = cw - px(24), seg = tw / 3, tby = px(TABS_TOP), tbh = px(26);
    g.rc_tab[0] = (RECT){tx, tby, tx + seg, tby + tbh};
    g.rc_tab[1] = (RECT){tx + seg, tby, tx + seg * 2, tby + tbh};
    g.rc_tab[2] = (RECT){tx + seg * 2, tby, tx + tw, tby + tbh};
    g.rc_clear = (RECT){cw - px(88), px(LIST_BOT + 2), cw - px(10), ch - px(2)};
    g.rc_undo = (RECT){cw - px(148), px(LIST_BOT + 2), cw - px(92), ch - px(2)};
}

static int measure_w(HDC dc, HFONT f, LPCWSTR s) {
    HGDIOBJ o = SelectObject(dc, f); SIZE sz = {0, 0};
    GetTextExtentPoint32W(dc, s, (INT)wlen(s), &sz);
    SelectObject(dc, o);
    return sz.cx;
}
static void cache_task_widths(HDC dc) {
    if (!g.f_body || !g.f_chip) return;
    WCHAR tmpc[40];
    HGDIOBJ ob = SelectObject(dc, g.f_body);
    for (int i = 0; i < g.tl.count; i++) {
        SIZE sz = {0, 0};
        GetTextExtentPoint32W(dc, g.tl.items[i].title, (INT)wlen(g.tl.items[i].title), &sz);
        g.tl.items[i].title_w = (int16_t)i_clamp(sz.cx, 0, 2000);
    }
    SelectObject(dc, g.f_chip);
    for (int i = 0; i < g.tl.count; i++) {
        Task *t = &g.tl.items[i]; SIZE sz = {0, 0};
        if (t->due[0]) {
            wcpy(tmpc, 40, L"@"); wcat(tmpc, 40, t->due);
            GetTextExtentPoint32W(dc, tmpc, (INT)wlen(tmpc), &sz);
            t->due_w = (int16_t)i_clamp(sz.cx + px(11), px(26), px(82));
        } else t->due_w = 0;
        for (int k = 0; k < 2; k++) {
            if (k < t->ntags) {
                wcpy(tmpc, 40, L"#"); wcat(tmpc, 40, t->tags[k]);
                GetTextExtentPoint32W(dc, tmpc, (INT)wlen(tmpc), &sz);
                t->tag_w[k] = (int16_t)i_clamp(sz.cx + px(11), px(26), px(86));
            } else t->tag_w[k] = 0;
        }
    }
    SelectObject(dc, ob);
}

static void draw_ct_fast(HDC dc, HFONT f, int fh, LPCWSTR s, RECT r, uint32_t rgb, UINT align, BOOL ellipsis, int known_w) {
    UINT len = (UINT)wlen(s);
    if (!len) return;
    HGDIOBJ o = SelectObject(dc, f);
    SetTextColor(dc, to_cref(rgb));
    int tw = known_w;
    if (tw < 0 && (align != DT_LEFT_ || ellipsis)) { SIZE sz = {0, 0}; GetTextExtentPoint32W(dc, s, (INT)len, &sz); tw = sz.cx; }
    if (ellipsis && tw > (r.right - r.left)) {
        DrawTextW(dc, s, (INT)len, &r, align | DT_SINGLELINE_ | DT_VCENTER_ | DT_NOPREFIX_ | DT_END_ELLIPSIS_);
    } else {
        int x = r.left;
        if (align == DT_CENTER_) x = r.left + ((r.right - r.left) - tw) / 2;
        else if (align == DT_RIGHT_) x = r.right - tw;
        int y = r.top + ((r.bottom - r.top) - fh) / 2;
        ExtTextOutW(dc, x, y, 4 /* ETO_CLIPPED */, &r, s, len, NULL);
    }
    SelectObject(dc, o);
}

static void paint_card_band(Canvas *c, HDC dc, int cw, int ch) {
    const Theme *th = cur_th();
    int by0 = c->y_off, by1 = by0 + c->h;
    int done = 0; for (int i = 0; i < g.tl.count; i++) if (g.tl.items[i].done) done++;
    int pend = g.tl.count - done;

    /* 1. Background + 48px ambient accent wash + 1px inner top gleam */
    uint32_t bg_solid = 0xFF000000u | th->bg;
    for (int i = 0; i < c->w * c->h; i++) c->px[i] = bg_solid;
    if (by0 < px(48)) {
        sdf_fill_rect_grad(c, 0, 0, (float)cw, fpx(48), th->accent, th->is_dark ? 14 : 12, th->accent, 0);
        sdf_fill_rect_grad(c, 0, 0, (float)cw, f_max(1.0f, fpx(1.0f)), th->is_dark ? 0xFFFFFF : 0x000000, th->is_dark ? 16 : 10, th->is_dark ? 0xFFFFFF : 0x000000, th->is_dark ? 16 : 10);
    }
    if (!g.win11_corners) sdf_stroke_rrect_grad(c, 0, 0, (float)cw, (float)ch, 0, 1.0f, th->border, 255, 255);

    /* 2. Header SDF (0..44) */
    WCHAR badge[32], num[12];
    int bw_b = 0, bx_b = px(70), bh_b = px(20), by_b = (px(HDR_H) - bh_b) / 2;
    int tip_w = 0, tip_x = 0, tip_y = 0, tip_h = px(20);
    LPCWSTR tip_txt = NULL;
    if (by0 < px(HDR_H)) {
        if (pend > 0) { fmt_i(num, 12, pend); wcpy(badge, 32, num); wcat(badge, 32, L" \u5F85\u529E"); }
        else { fmt_i(num, 12, done); wcpy(badge, 32, num); wcat(badge, 32, L"/"); fmt_i(num, 12, g.tl.count); wcat(badge, 32, num); wcat(badge, 32, L" \u5B8C\u6210"); }
        bw_b = measure_w(dc, g.f_chip, badge) + px(22);
        sdf_fill_rrect(c, (float)bx_b, (float)by_b, (float)bw_b, (float)bh_b, bh_b * 0.5f, th->surface, 255);
        sdf_stroke_rrect_grad(c, (float)bx_b, (float)by_b, (float)bw_b, (float)bh_b, bh_b * 0.5f, f_max(0.8f, fpx(0.9f)), th->border, 180, 180);
        sdf_circle(c, (float)bx_b + fpx(8.5f), (float)by_b + bh_b * 0.5f, fpx(2.4f), th->accent, 255);
        for (int i = 0; i < 4; i++) {
            RECT r = g.rc_btn[i];
            float cx = (r.left + r.right) * 0.5f, cy = (r.top + r.bottom) * 0.5f;
            BOOL hov = (g.hov_zone == 10 + i);
            BOOL act = (i == 1 && g.cfg.pill_mode == 1) || (i == 2 && g.cfg.pinned);
            if (hov) sdf_fill_rrect(c, (float)r.left, (float)r.top, (float)(r.right - r.left), (float)(r.bottom - r.top), fpx(6), th->row_hover, 255);
            else if (act) sdf_fill_rrect(c, (float)r.left, (float)r.top, (float)(r.right - r.left), (float)(r.bottom - r.top), fpx(6), th->accent, 34);
            uint32_t ic = act ? th->accent : (hov ? th->text : th->muted);
            if (i == 0) {
                sdf_arc_ring(c, cx, cy, fpx(5.4f), fpx(1.4f), 1.0f, hov ? th->text : th->muted, 220, hov ? th->text : th->muted);
                sdf_circle(c, cx, cy, fpx(3.0f), th->accent, 255);
            } else if (i == 1) {
                float pw = fpx(g.cfg.pill_mode ? 15.5f : 12.0f), ph = fpx(7.8f);
                sdf_stroke_rrect_grad(c, cx - pw * 0.5f, cy - ph * 0.5f, pw, ph, ph * 0.5f, fpx(1.5f), ic, 255, 255);
                if (g.cfg.pill_mode) { sdf_circle(c, cx - pw * 0.22f, cy, fpx(1.5f), ic, 255); sdf_seg(c, cx - fpx(0.3f), cy, cx + pw * 0.28f, cy, fpx(1.5f), ic, 255); }
                else sdf_circle(c, cx, cy, fpx(1.6f), ic, 255);
            } else if (i == 2) {
                float s = fpx(6.0f), sw = fpx(1.4f);
                sdf_seg(c, cx - s * 0.55f, cy - s * 0.65f, cx + s * 0.55f, cy - s * 0.65f, sw, ic, 255);
                sdf_seg(c, cx - s * 0.35f, cy - s * 0.65f, cx - s * 0.55f, cy + s * 0.1f, sw, ic, 255);
                sdf_seg(c, cx + s * 0.35f, cy - s * 0.65f, cx + s * 0.55f, cy + s * 0.1f, sw, ic, 255);
                sdf_seg(c, cx - s * 0.72f, cy + s * 0.12f, cx + s * 0.72f, cy + s * 0.12f, sw, ic, 255);
                sdf_seg(c, cx, cy + s * 0.12f, cx, cy + s * 0.82f, sw, ic, 255);
                if (g.cfg.pinned) sdf_circle(c, cx, cy - s * 0.24f, s * 0.26f, ic, 255);
            } else {
                sdf_seg(c, cx - fpx(4.8f), cy, cx + fpx(4.8f), cy, fpx(1.6f), ic, 255);
            }
        }
        if (g.hov_zone >= 10 && g.hov_zone <= 13) {
            static const LPCWSTR tips[4] = {L"\u5207\u6362\u4E3B\u9898", L"\u7126\u70B9\u80F6\u56CA", L"\u7F6E\u9876\u56FA\u5B9A", L"\u6536\u8D77\u80F6\u56CA"};
            tip_txt = tips[g.hov_zone - 10];
            tip_w = measure_w(dc, g.f_tip, tip_txt) + px(14); tip_x = g.rc_btn[0].left - tip_w - px(6); tip_y = (px(HDR_H) - tip_h) / 2;
            if (tip_x >= bx_b + bw_b + px(4)) {
                sdf_fill_rrect(c, (float)tip_x, (float)tip_y, (float)tip_w, (float)tip_h, tip_h * 0.5f, th->surface, 255);
                sdf_stroke_rrect_grad(c, (float)tip_x, (float)tip_y, (float)tip_w, (float)tip_h, tip_h * 0.5f, f_max(0.8f, fpx(0.9f)), th->border, 220, 220);
            } else tip_txt = NULL;
        }
    }

    /* 3. Quick Input Bar SDF (46..88) */
    BOOL is_ed = (g.edit_orig_idx >= 0);
    if (by1 > g.rc_inp.top - px(4) && by0 < g.rc_inp.bottom + px(4)) {
        float ix = (float)g.rc_inp.left, iy = (float)g.rc_inp.top, iw = (float)(g.rc_inp.right - g.rc_inp.left), ih = (float)(g.rc_inp.bottom - g.rc_inp.top);
        uint32_t rcol = is_ed ? th->tag : th->accent;
        if (g.edit_focus || is_ed) sdf_stroke_rrect_grad(c, ix - fpx(1.5f), iy - fpx(1.5f), iw + fpx(3), ih + fpx(3), fpx(9.5f), fpx(2.4f), rcol, 44, 44);
        sdf_fill_rrect(c, ix, iy, iw, ih, fpx(8), th->input_bg, 255);
        sdf_stroke_rrect_grad(c, ix, iy, iw, ih, fpx(8), fpx((g.edit_focus || is_ed) ? 1.2f : 1.0f), (g.edit_focus || is_ed) ? rcol : th->border, 240, 240);
        float pcx = ix + fpx(13.5f), pcy = iy + ih * 0.5f, pr = fpx(4.4f);
        uint32_t pc = (g.edit_focus || is_ed) ? rcol : th->muted;
        sdf_seg(c, pcx - pr, pcy, pcx + pr, pcy, fpx(1.5f), pc, 240);
        sdf_seg(c, pcx, pcy - pr, pcx, pcy + pr, fpx(1.5f), pc, 240);
        if (is_ed) sdf_fill_rrect(c, ix + iw - fpx(94), iy + (ih - fpx(20)) * 0.5f, fpx(88), fpx(20), fpx(5), th->tag, 42);
    }

    /* 4. Filter Tabs SDF (92..120) */
    if (by1 > g.rc_tab[0].top && by0 < g.rc_tab[0].bottom) {
        float tx = (float)g.rc_tab[0].left, ty = (float)g.rc_tab[0].top, tw = (float)(g.rc_tab[2].right - g.rc_tab[0].left), thb = (float)(g.rc_tab[0].bottom - g.rc_tab[0].top);
        sdf_fill_rrect(c, tx, ty, tw, thb, fpx(7), th->surface, 255);
        RECT tr = g.rc_tab[i_clamp(g.filter_mode, 0, 2)];
        float pt = fpx(2.5f);
        sdf_fill_rrect(c, tr.left + pt, tr.top + pt, (tr.right - tr.left) - pt * 2, (tr.bottom - tr.top) - pt * 2, fpx(5.2f), th->is_dark ? th->row_hover : th->input_bg, 255);
        sdf_stroke_rrect_grad(c, tr.left + pt, tr.top + pt, (tr.right - tr.left) - pt * 2, (tr.bottom - tr.top) - pt * 2, fpx(5.2f), f_max(0.8f, fpx(0.9f)), th->border, 190, 190);
    }

    /* 5. Scrollable Task List SDF (clipped strictly to [list_top, list_bot]) */
    int ltop = px(LIST_TOP), lbot = px(LIST_BOT), row_h = px(ROW_H);
    Canvas list_c = *c;
    int cl0 = by0 < ltop ? ltop : by0, cl1 = by1 > lbot ? lbot : by1;
    /* Cache per-band visible row measurements (at most 4 rows overlap a 64px band!) */
    typedef struct { int r, oi, ry, rlim, tx, avail, mt, due_w, tag_w[2], n_show_t; float cp; } RowDraw;
    RowDraw rdraws[6]; int n_rd = 0;
    if (cl0 < cl1) {
        list_c.px = c->px + (cl0 - by0) * c->w;
        list_c.y_off = cl0; list_c.h = cl1 - cl0;
        if (g.vis_n == 0) {
            float ecx = cw * 0.5f, ecy = (float)ltop + (lbot - ltop) * 0.44f, er = fpx(18);
            sdf_circle(&list_c, ecx, ecy, er, th->accent, 22);
            sdf_arc_ring(&list_c, ecx, ecy, er, fpx(1.5f), 1.0f, th->accent, 110, th->accent);
            sdf_checkmark(&list_c, ecx, ecy, fpx(14), fpx(1.9f), 1.0f, th->accent, 220);
        } else {
            int r_start = (cl0 - ltop + g.scroll_y) / row_h; if (r_start < 0) r_start = 0;
            for (int r = r_start; r < g.vis_n && n_rd < 6; r++) {
                int ry = ltop + r * row_h - g.scroll_y;
                if (ry >= cl1) break;
                if (ry + row_h <= cl0) continue;
                int oi = g.vis_idx[r]; const Task *t = &g.tl.items[oi];
                float rx = fpx(8), rw = (float)cw - fpx(16), rcy0 = (float)ry + fpx(2), rch = (float)row_h - fpx(4), midy = rcy0 + rch * 0.5f;
                BOOL hov = (g.hov_zone == 30 && g.hov_row == r), sel = (g.sel_row == r), ed = (g.edit_orig_idx == oi);
                if (hov || sel || ed) {
                    sdf_fill_rrect(&list_c, rx, rcy0, rw, rch, fpx(7), th->row_hover, 255);
                    if (sel || ed) sdf_stroke_rrect_grad(&list_c, rx + fpx(0.5f), rcy0 + fpx(0.5f), rw - fpx(1), rch - fpx(1), fpx(7), fpx(1), ed ? th->tag : th->accent, 130, 130);
                }
                if (t->priority == 1 || t->priority == 2)
                    sdf_fill_rrect(&list_c, rx + fpx(4), midy - fpx(9), fpx(3), fpx(18), fpx(1.5f), t->priority == 1 ? th->prio_hi : th->prio_med, t->done ? 110 : 255);

                float cp = t->done ? 1.0f : 0.0f, pulse = 1.0f;
                if (g.chk_orig_idx == oi) {
                    float e = 1.0f - (1.0f - g.chk_t) * (1.0f - g.chk_t) * (1.0f - g.chk_t);
                    cp = g.chk_target ? e : (1.0f - e);
                    pulse = 1.0f + 0.12f * (1.0f - f_abs(2.0f * g.chk_t - 1.0f));
                }
                float cbs = fpx(16) * pulse, cbcx = rx + fpx(21), cbr = fpx(4.5f) * pulse;
                if (cp <= 0.01f) sdf_stroke_rrect_grad(&list_c, cbcx - cbs * 0.5f, midy - cbs * 0.5f, cbs, cbs, cbr, fpx(1.5f), (hov || sel) ? th->accent : th->muted, (hov || sel) ? 235 : 175, (hov || sel) ? 235 : 175);
                else {
                    int fa = (int)(255.0f * f_min(1.0f, cp * 1.25f) + 0.5f);
                    sdf_fill_rrect(&list_c, cbcx - cbs * 0.5f, midy - cbs * 0.5f, cbs, cbs, cbr, th->accent, fa);
                    sdf_checkmark(&list_c, cbcx, midy, cbs * 0.68f, fpx(1.8f), cp, th->accent_text, 255);
                }
                int rlim = (int)(rx + rw) - px(10);
                if (hov || sel) {
                    float ds = fpx(22), dx = rx + rw - ds - fpx(6), dy = midy - ds * 0.5f;
                    BOOL dh = hov && g.hov_act == 2;
                    if (dh) sdf_fill_rrect(&list_c, dx, dy, ds, ds, fpx(5), th->danger, 36);
                    uint32_t xc = dh ? th->danger : th->muted;
                    float xcx = dx + ds * 0.5f, xcy = dy + ds * 0.5f, xr = fpx(3.8f);
                    sdf_seg(&list_c, xcx - xr, xcy - xr, xcx + xr, xcy + xr, fpx(1.5f), xc, dh ? 255 : 210);
                    sdf_seg(&list_c, xcx + xr, xcy - xr, xcx - xr, xcy + xr, fpx(1.5f), xc, dh ? 255 : 210);
                    rlim = (int)dx - px(6);
                }
                RowDraw *rd = &rdraws[n_rd++];
                rd->r = r; rd->oi = oi; rd->ry = ry; rd->rlim = rlim; rd->cp = cp;
                rd->due_w = 0; rd->tag_w[0] = rd->tag_w[1] = 0; rd->n_show_t = 0;
                int chip_tot = 0, cgap = px(4.5f), chp_h = px(18);
                if (t->due[0]) { rd->due_w = t->due_w ? t->due_w : px(48); chip_tot += rd->due_w + cgap; }
                for (int k = 0; k < t->ntags && k < 2; k++) {
                    int tw = t->tag_w[k] ? t->tag_w[k] : px(44);
                    if (chip_tot + tw <= px(138)) { rd->tag_w[rd->n_show_t++] = tw; chip_tot += tw + cgap; }
                }
                rd->tx = (int)rx + px(39);
                rd->avail = rlim - rd->tx - (chip_tot ? chip_tot + px(4) : 0);
                if (rd->avail < px(36)) rd->avail = px(36);
                int mt = t->title_w > 0 ? t->title_w : measure_w(dc, g.f_body, t->title);
                rd->mt = mt < rd->avail ? mt : rd->avail;
                float cxp = (float)(rd->tx + rd->mt) + fpx(6), cyp = midy - chp_h * 0.5f;
                float dim = cp > 0.5f ? 0.55f : 1.0f;
                if (rd->due_w && cxp + rd->due_w <= rlim + 1.0f) {
                    sdf_fill_rrect(&list_c, cxp, cyp, (float)rd->due_w, (float)chp_h, fpx(5), th->prio_med, (int)(22 * dim));
                    sdf_stroke_rrect_grad(&list_c, cxp, cyp, (float)rd->due_w, (float)chp_h, fpx(5), f_max(0.8f, fpx(0.9f)), th->prio_med, (int)(115 * dim), (int)(115 * dim));
                    cxp += rd->due_w + cgap;
                }
                for (int k = 0; k < rd->n_show_t; k++) {
                    if (cxp + rd->tag_w[k] > rlim + 1.0f) break;
                    sdf_fill_rrect(&list_c, cxp, cyp, (float)rd->tag_w[k], (float)chp_h, fpx(5), th->tag, (int)(42 * dim));
                    cxp += rd->tag_w[k] + cgap;
                }
            }
            int content_h = g.vis_n * row_h, lh = lbot - ltop;
            if (content_h > lh + 1) {
                float tp = fpx(4), tht = (float)lh - tp * 2, thm = f_max(fpx(24), tht * ((float)lh / (float)content_h));
                float ty = (float)ltop + tp + (tht - thm) * ((float)g.scroll_y / (float)(content_h - lh));
                sdf_fill_rrect(&list_c, (float)cw - fpx(6), ty, fpx(3), thm, fpx(1.5f), th->sb_rgb, th->sb_a);
            }
        }
    }

    /* 6. Footer SDF (398..428) */
    if (by1 > lbot) {
        sdf_fill_rect_grad(c, fpx(12), (float)lbot, (float)cw - fpx(24), f_max(0.8f, fpx(1)), th->border, 165, th->border, 165);
        sdf_circle(c, fpx(18), (float)lbot + fpx(FTR_H) * 0.5f, fpx(2.8f), th->accent, 255);
        if (g.show_undo && g.undo_n > 0) {
            float uh = fpx(19), uy = (float)lbot + (fpx(FTR_H) - uh) * 0.5f;
            sdf_fill_rrect(c, (float)g.rc_undo.left, uy, (float)(g.rc_undo.right - g.rc_undo.left), uh, fpx(5), th->accent, g.hov_zone == 41 ? 44 : 26);
        }
    }

    /* ==================== Fast ClearType gdi32 ExtTextOutW Pass ==================== */
    SetBkMode(dc, 1);
    SetViewportOrgEx(dc, 0, -by0, NULL);

    if (by0 < px(HDR_H)) {
        draw_ct_fast(dc, g.f_title, g.fh_title, L"JotPill", (RECT){px(14), 0, px(76), px(HDR_H)}, th->text, DT_LEFT_, 0, -1);
        draw_ct_fast(dc, g.f_chip, g.fh_chip, badge, (RECT){bx_b + px(14), by_b, bx_b + bw_b - px(4), by_b + bh_b}, th->muted, DT_LEFT_, 0, -1);
        if (tip_txt) draw_ct_fast(dc, g.f_tip, g.fh_tip, tip_txt, (RECT){tip_x, tip_y, tip_x + tip_w, tip_y + tip_h}, th->text, DT_CENTER_, 0, tip_w - px(14));
    }
    if (is_ed && by1 > g.rc_inp.top && by0 < g.rc_inp.bottom) {
        int ix = g.rc_inp.right - px(94);
        draw_ct_fast(dc, g.f_tip, g.fh_tip, L"\u7F16\u8F91\u4E2D \u00B7 Esc\u53D6\u6D88", (RECT){ix, g.rc_inp.top, ix + px(88), g.rc_inp.bottom}, th->tag_text, DT_CENTER_, 0, -1);
    }
    if (by1 > g.rc_tab[0].top && by0 < g.rc_tab[0].bottom) {
        WCHAR tl0[24], tl1[24], tl2[24];
        wcpy(tl0, 24, L"\u5168\u90E8 "); fmt_i(num, 12, g.tl.count); wcat(tl0, 24, num);
        wcpy(tl1, 24, L"\u5F85\u529E "); fmt_i(num, 12, pend); wcat(tl1, 24, num);
        wcpy(tl2, 24, L"\u5DF2\u5B8C\u6210 "); fmt_i(num, 12, done); wcat(tl2, 24, num);
        LPCWSTR tl[3] = {tl0, tl1, tl2};
        for (int i = 0; i < 3; i++)
            draw_ct_fast(dc, g.f_small, g.fh_small, tl[i], g.rc_tab[i], (g.filter_mode == i || g.hov_zone == 20 + i) ? th->text : th->muted, DT_CENTER_, 0, -1);
    }
    if (cl0 < cl1) {
        IntersectClipRect(dc, 0, cl0, cw, cl1);
        if (g.vis_n == 0) {
            int ecy = ltop + (int)((lbot - ltop) * 0.44f) + px(26);
            LPCWSTR em = (g.filter_mode == 2) ? L"\u6682\u65E0\u5DF2\u5B8C\u6210\u4E8B\u9879" : L"\u4E00\u5207\u4E95\u4E95\u6709\u6761 \u00B7 \u56DE\u8F66\u968F\u65F6\u8BB0\u5F55";
            draw_ct_fast(dc, g.f_small, g.fh_small, em, (RECT){px(20), ecy, cw - px(20), ecy + px(24)}, th->muted, DT_CENTER_, 0, -1);
        } else {
            int chp_h = px(18), cgap = px(4.5f);
            WCHAR tmpc[40];
            for (int idx = 0; idx < n_rd; idx++) {
                RowDraw *rd = &rdraws[idx];
                const Task *t = &g.tl.items[rd->oi];
                uint32_t tcol = lerp_rgb(th->text, th->bg, rd->cp * 0.54f);
                draw_ct_fast(dc, g.f_body, g.fh_body, t->title, (RECT){rd->tx, rd->ry + px(2), rd->tx + rd->avail, rd->ry + row_h - px(2)}, tcol, DT_LEFT_, 1, t->title_w ? t->title_w : -1);
                int cxp = rd->tx + rd->mt + px(6), cyp = rd->ry + (row_h - chp_h) / 2;
                uint32_t due_tc = rd->cp > 0.5f ? lerp_rgb(th->prio_med, th->bg, 0.45f) : th->prio_med;
                uint32_t tag_tc = rd->cp > 0.5f ? lerp_rgb(th->tag_text, th->bg, 0.45f) : th->tag_text;
                if (rd->due_w && cxp + rd->due_w <= rd->rlim + 1) {
                    wcpy(tmpc, 40, L"@"); wcat(tmpc, 40, t->due);
                    draw_ct_fast(dc, g.f_chip, g.fh_chip, tmpc, (RECT){cxp, cyp, cxp + rd->due_w, cyp + chp_h}, due_tc, DT_CENTER_, 0, rd->due_w - px(11));
                    cxp += rd->due_w + cgap;
                }
                for (int k = 0; k < rd->n_show_t; k++) {
                    if (cxp + rd->tag_w[k] > rd->rlim + 1) break;
                    wcpy(tmpc, 40, L"#"); wcat(tmpc, 40, t->tags[k]);
                    draw_ct_fast(dc, g.f_chip, g.fh_chip, tmpc, (RECT){cxp, cyp, cxp + rd->tag_w[k], cyp + chp_h}, tag_tc, DT_CENTER_, 0, rd->tag_w[k] - px(11));
                    cxp += rd->tag_w[k] + cgap;
                }
            }
            int any_strike = 0;
            for (int idx = 0; idx < n_rd; idx++) if (rdraws[idx].cp > 0.05f && rdraws[idx].mt > 2) any_strike = 1;
            if (any_strike) {
                GdiFlush();
                for (int idx = 0; idx < n_rd; idx++) {
                    RowDraw *rd = &rdraws[idx];
                    if (rd->cp > 0.05f && rd->mt > 2)
                        sdf_seg(&list_c, (float)rd->tx, (float)rd->ry + row_h * 0.5f + fpx(0.5f), (float)rd->tx + rd->mt * rd->cp, (float)rd->ry + row_h * 0.5f + fpx(0.5f), fpx(1.1f), th->muted, (int)(165 * rd->cp));
                }
            }
        }
        SelectClipRgn(dc, NULL);
    }
    if (by1 > lbot) {
        draw_ct_fast(dc, g.f_small, g.fh_small, g.ram_lbl, (RECT){px(26), lbot, px(155), ch}, th->muted, DT_LEFT_, 0, -1);
        if (g.show_undo && g.undo_n > 0) draw_ct_fast(dc, g.f_small, g.fh_small, L"\u64A4\u9500", g.rc_undo, th->accent, DT_CENTER_, 0, -1);
        if (done > 0) draw_ct_fast(dc, g.f_small, g.fh_small, L"\u6E05\u7406\u5DF2\u5B8C\u6210", g.rc_clear, g.hov_zone == 40 ? th->text : th->muted, DT_RIGHT_, 0, -1);
        else if (g.cfg.hotkey[0] && wicmp(g.cfg.hotkey, L"none") != 0)
            draw_ct_fast(dc, g.f_small, g.fh_small, g.cfg.hotkey, (RECT){cw - px(110), lbot, cw - px(12), ch}, th->muted, DT_RIGHT_, 0, -1);
    }
    SetViewportOrgEx(dc, 0, 0, NULL);
}

static void paint_card(void) {
    PAINTSTRUCT ps;
    HDC hdc = BeginPaint(g.hwnd_card, &ps);
    if (!hdc) return;
    int cw = px(CARD_W), ch = px(CARD_H), bh_max = px(BAND_H);
    HDC sdc = CreateCompatibleDC(hdc);
    uint32_t *bits = NULL;
    HBITMAP bmp = make_dib(sdc, cw, bh_max, &bits);
    if (bmp && bits) {
        HGDIOBJ ob = SelectObject(sdc, bmp);
        for (int by = 0; by < ch; by += bh_max) {
            int bh = (by + bh_max <= ch) ? bh_max : (ch - by);
            Canvas cv = {bits, cw, bh, by, 0};
            paint_card_band(&cv, sdc, cw, ch);
            BitBlt(hdc, 0, by, cw, bh, sdc, 0, 0, SRCCOPY_);
        }
        SelectObject(sdc, ob); DeleteObject(bmp);
    }
    DeleteDC(sdc);
    EndPaint(g.hwnd_card, &ps);
}

/* ==================== Card Lifecycle (True DestroyWindow on Collapse!) ==================== */
static void free_card_gdi(void) {
    HFONT *fs[6] = {&g.f_title, &g.f_body, &g.f_small, &g.f_chip, &g.f_tip, &g.f_edit};
    for (int i = 0; i < 6; i++) if (*fs[i]) { DeleteObject(*fs[i]); *fs[i] = NULL; }
    if (g.br_edit) { DeleteObject(g.br_edit); g.br_edit = NULL; }
}
static int font_h(HDC dc, HFONT f, int fallback) {
    HGDIOBJ o = SelectObject(dc, f); TEXTMETRICW tm;
    int h = (GetTextMetricsW(dc, &tm) && tm.tmHeight > 0) ? tm.tmHeight : fallback;
    SelectObject(dc, o); return h;
}
static void build_card_gdi(void) {
    free_card_gdi();
    g.f_title = make_font(14.0f, 1, 5);
    g.f_body = make_font(12.8f, 0, 5);
    g.f_small = make_font(11.0f, 0, 5);
    g.f_chip = make_font(10.2f, 1, 5);
    g.f_tip = make_font(10.0f, 0, 5);
    g.f_edit = make_font(13.5f, 0, 5);
    HDC dc = GetDC(NULL);
    g.fh_title = font_h(dc, g.f_title, px(16));
    g.fh_body = font_h(dc, g.f_body, px(15));
    g.fh_small = font_h(dc, g.f_small, px(13));
    g.fh_chip = font_h(dc, g.f_chip, px(12));
    g.fh_tip = font_h(dc, g.f_tip, px(12));
    cache_task_widths(dc);
    ReleaseDC(NULL, dc);
    g.br_edit = CreateSolidBrush(to_cref(cur_th()->input_bg));
    if (g.hwnd_edit) SendMessageW(g.hwnd_edit, WM_SETFONT_, (WPARAM)g.f_edit, 1);
}
static void layout_edit(void) {
    if (!g.hwnd_edit) return;
    int sh = g.rc_inp.bottom - g.rc_inp.top, eh = px(19);
    HDC dc = GetDC(g.hwnd_edit);
    if (dc && g.f_edit) {
        HGDIOBJ o = SelectObject(dc, g.f_edit); TEXTMETRICW tm;
        if (GetTextMetricsW(dc, &tm) && tm.tmHeight > 0) eh = tm.tmHeight + px(2);
        SelectObject(dc, o);
    }
    if (dc) ReleaseDC(g.hwnd_edit, dc);
    if (eh > sh - px(6)) eh = sh - px(6);
    int ey = g.rc_inp.top + (sh - eh) / 2, ex = px(36), rr = px(g.edit_orig_idx >= 0 ? 108 : 18);
    MoveWindow(g.hwnd_edit, ex, ey, px(CARD_W) - ex - rr, eh, 1);
}

static LRESULT WAPI edit_proc(HWND, UINT, WPARAM, LPARAM);
static void collapse_card(void);

static void commit_check(void) {
    if (g.chk_orig_idx < 0) return;
    if (g.hwnd_card) KillTimer(g.hwnd_card, TMR_CHECK);
    int oi = g.chk_orig_idx, tgt = g.chk_target;
    g.chk_orig_idx = -1; g.chk_t = 0.0f;
    if (oi >= 0 && oi < g.tl.count) {
        undo_push();
        g.tl.items[oi].done = (uint8_t)tgt;
        tl_save(&g.tl);
        sync_visible();
        refresh_ram_lbl();
    }
}
static void start_check(int oi) {
    if (oi < 0 || oi >= g.tl.count) return;
    if (g.chk_orig_idx >= 0) commit_check();
    if (oi >= g.tl.count) return;
    g.chk_orig_idx = oi; g.chk_t0 = now_ms(); g.chk_t = 0.0f;
    g.chk_target = !g.tl.items[oi].done;
    SetTimer(g.hwnd_card, TMR_CHECK, 16, NULL);
    InvalidateRect(g.hwnd_card, NULL, 0);
}

static void expand_card(void) {
    if (g.expanded && g.hwnd_card) { SetForegroundWindow(g.hwnd_card); if (g.hwnd_edit) SetFocus(g.hwnd_edit); return; }
    KillTimer(g.hwnd_pill, TMR_TRIM); KillTimer(g.hwnd_pill, TMR_TUCK_ANIM); KillTimer(g.hwnd_pill, TMR_TUCK_DELAY);
    g.tuck_anim = 0;
    tl_load(&g.tl); sync_visible(); refresh_ram_lbl();

    RECT wa = work_area(g.hwnd_pill);
    int px0, py0, pw, ph; pill_untucked_pos(&px0, &py0); pill_size(&pw, &ph);
    int cw = px(CARD_W), ch = px(CARD_H), pad = px(PILL_PAD);
    int tx = (px0 + pw / 2 >= (wa.left + wa.right) / 2) ? (px0 + pw - pad - cw) : (px0 + pad);
    int ty, aoff;
    if (py0 + ph / 2 >= wa.top + ((wa.bottom - wa.top) * 2) / 3 || py0 + pad + ch > wa.bottom - px(8)) {
        ty = py0 + ph - pad - ch; aoff = px(6);
    } else { ty = py0 + pad; aoff = -px(6); }
    clamp_pos(&tx, &ty, cw, ch, wa, px(8));

    g.hwnd_card = CreateWindowExW(WS_EX_TOPMOST_ | WS_EX_TOOLWINDOW_ | WS_EX_LAYERED_, L"JotPillCardWnd", L"JotPill",
        WS_POPUP_ | WS_CLIPCHILDREN_, tx, ty + aoff, cw, ch, NULL, NULL, g.hinst, NULL);
    if (!g.hwnd_card) return;
    g.win11_corners = apply_dwm(g.hwnd_card, cur_th());
    if (g.icon_sm) SendMessageW(g.hwnd_card, WM_SETICON_, 0, (LPARAM)g.icon_sm);
    if (g.icon_big) SendMessageW(g.hwnd_card, WM_SETICON_, 1, (LPARAM)g.icon_big);

    update_card_rects();
    g.edit_orig_idx = -1; g.sel_row = -1; g.show_undo = 0; g.hov_zone = 0; g.hov_row = -1; g.hov_act = 0;
    g.hwnd_edit = CreateWindowExW(0, L"EDIT", L"", WS_CHILD_ | WS_VISIBLE_ | ES_AUTOHSCROLL_,
        px(36), px(58), cw - px(54), px(20), g.hwnd_card, NULL, g.hinst, NULL);
    build_card_gdi(); layout_edit();
    if (g.hwnd_edit) {
        SendMessageW(g.hwnd_edit, EM_SETCUEBANNER_, 1, (LPARAM)L"\u6DFB\u52A0\u5F85\u529E\u2026 \u652F\u6301 #\u6807\u7B7E @\u65F6\u95F4 !1 !2");
        g.orig_edit_proc = (WNDPROC)SetWindowLongPtrW(g.hwnd_edit, GWLP_WNDPROC_, (INT_PTR)edit_proc);
    }
    ShowWindow(g.hwnd_pill, SW_HIDE_);
    g.expanded = 1;
    SetLayeredWindowAttributes(g.hwnd_card, 0, 180, LWA_ALPHA_);
    ShowWindow(g.hwnd_card, SW_SHOW_);
    SetForegroundWindow(g.hwnd_card);
    if (g.hwnd_edit) SetFocus(g.hwnd_edit);
    g.anim_exp = 1; g.anim_t0 = now_ms(); g.anim_x = tx; g.anim_y0 = ty + aoff; g.anim_y1 = ty;
    SetTimer(g.hwnd_card, TMR_EXPAND, 12, NULL);
}

static void collapse_card(void) {
    commit_check();
    g.expanded = 0; g.edit_focus = 0; g.ime_comp = 0; g.show_undo = 0; g.edit_orig_idx = -1; g.anim_exp = 0;
    if (g.hwnd_card) { DestroyWindow(g.hwnd_card); g.hwnd_card = NULL; g.hwnd_edit = NULL; }
    free_card_gdi();
    int px0, py0, pw, ph; pill_untucked_pos(&px0, &py0); pill_size(&pw, &ph);
    g.tuck_side = detect_tuck(px0, pw); g.tucked = (g.tuck_side != 0);
    render_pill(g.tucked ? tucked_x(g.tuck_side, pw) : px0, py0, 1);
    ShowWindow(g.hwnd_pill, SW_SHOWNA_);
    SetTimer(g.hwnd_pill, TMR_TRIM, 250, NULL);
}

/* ==================== Interactions, Hotkey, Menus & Tray ==================== */
static void register_hk(void) {
    if (g.hk_reg && g.hwnd_pill) { UnregisterHotKey(g.hwnd_pill, HOTKEY_ID); g.hk_reg = 0; }
    if (!g.cfg.hotkey[0] || wicmp(g.cfg.hotkey, L"none") == 0) return;
    WCHAR tmp[48]; wcpy(tmp, 48, g.cfg.hotkey);
    UINT mods = 0x4000, vk = 0;
    for (WCHAR *p = tmp; *p;) {
        WCHAR *t = p; while (*p && *p != L'+') p++;
        WCHAR sv = *p; *p = 0;
        if (wicmp(t, L"alt") == 0) mods |= 1;
        else if (wicmp(t, L"ctrl") == 0 || wicmp(t, L"control") == 0) mods |= 2;
        else if (wicmp(t, L"shift") == 0) mods |= 4;
        else if (wicmp(t, L"win") == 0) mods |= 8;
        else if (wlen(t) == 1) { WCHAR c = t[0]; if (c >= L'a' && c <= L'z') c -= 32; vk = (UINT)c; }
        else if (wlow(t[0]) == L'f' && t[1]) { int ok = 0, fn = parse_int(t + 1, &ok); if (ok && fn >= 1 && fn <= 12) vk = (UINT)(0x6F + fn); }
        p = sv ? p + 1 : p;
    }
    if (vk && RegisterHotKey(g.hwnd_pill, HOTKEY_ID, mods, vk)) g.hk_reg = 1;
}

static void setup_tray(void) {
    NOTIFYICONDATAW n; memset(&n, 0, sizeof(n));
    n.cbSize = sizeof(n); n.hWnd = g.hwnd_pill; n.uID = TRAY_UID;
    n.uFlags = 1 | 2 | 4; n.uCallbackMessage = WM_JOT_TRAY; n.hIcon = g.icon_sm;
    wcpy(n.szTip, 128, L"JotPill \u2014 Floating Todo");
    if (Shell_NotifyIconW(g.tray_added ? 1 : 0, &n)) g.tray_added = 1;
}

static void set_theme(int ti) {
    g.cfg.theme = i_clamp(ti, 0, 3); cfg_save(&g.cfg);
    if (g.hwnd_card) {
        g.win11_corners = apply_dwm(g.hwnd_card, cur_th());
        if (g.br_edit) DeleteObject(g.br_edit);
        g.br_edit = CreateSolidBrush(to_cref(cur_th()->input_bg));
        InvalidateRect(g.hwnd_card, NULL, 0);
        if (g.hwnd_edit) InvalidateRect(g.hwnd_edit, NULL, 1);
    } else render_pill(0, 0, 0);
}
static void set_pill_mode(int mode) {
    if (g.cfg.pill_mode == mode) return;
    int ow, oh, x, y; pill_size(&ow, &oh); pill_untucked_pos(&x, &y);
    RECT wa = work_area(g.hwnd_pill);
    BOOL ralign = (x + ow / 2 >= (wa.left + wa.right) / 2);
    g.cfg.pill_mode = mode; g.focus_idx = 0;
    int nw, nh; pill_size(&nw, &nh);
    if (ralign) x += ow - nw;
    clamp_pos(&x, &y, nw, nh, wa, 0);
    g.cfg.x = x; g.cfg.y = y; g.cfg.has_pos = 1; cfg_save(&g.cfg);
    g.tuck_side = detect_tuck(x, nw);
    SetWindowPos(g.hwnd_pill, (HWND)-1, x, y, nw, nh, SWP_NOACT_);
    if (g.expanded) InvalidateRect(g.hwnd_card, NULL, 0);
    else render_pill(x, y, 1);
}

static void toggle_tuck_mode(void) {
    g.cfg.edge_tuck = !g.cfg.edge_tuck; cfg_save(&g.cfg);
    int x, y, pw, ph; pill_untucked_pos(&x, &y); pill_size(&pw, &ph);
    g.tuck_side = detect_tuck(x, pw); g.tucked = (g.tuck_side != 0);
    if (!g.expanded) render_pill(g.tucked ? tucked_x(g.tuck_side, pw) : x, y, 1);
}
static void set_opacity_osd(int op) {
    g.cfg.opacity = i_clamp(op, 55, 100); cfg_save(&g.cfg);
    WCHAR n[8]; fmt_i(n, 8, g.cfg.opacity);
    wcpy(g.osd, 32, L"\u900F\u660E\u5EA6 "); wcat(g.osd, 32, n); wcat(g.osd, 32, L"%");
    SetTimer(g.hwnd_pill, TMR_OSD, 700, NULL);
    if (!g.expanded) render_pill(0, 0, 0);
}
static void clear_completed(void) {
    undo_push();
    int k = 0; for (int i = 0; i < g.tl.count; i++) if (!g.tl.items[i].done) g.tl.items[k++] = g.tl.items[i];
    g.tl.count = k; tl_save(&g.tl); g.show_undo = 1; sync_visible(); refresh_ram_lbl();
    if (g.expanded) InvalidateRect(g.hwnd_card, NULL, 0); else render_pill(0, 0, 0);
}
static void begin_edit_task(int oi) {
    if (!g.hwnd_edit || oi < 0 || oi >= g.tl.count) return;
    g.edit_orig_idx = oi; layout_edit(); SetWindowTextW(g.hwnd_edit, g.tl.items[oi].raw);
    SetFocus(g.hwnd_edit); SendMessageW(g.hwnd_edit, EM_SETSEL_, 0, -1); InvalidateRect(g.hwnd_card, NULL, 0);
}
static BOOL do_undo_refresh(void) {
    if (!undo_pop()) return 0;
    g.show_undo = (g.undo_n > 0); sync_visible(); refresh_ram_lbl(); InvalidateRect(g.hwnd_card, NULL, 0);
    return 1;
}

static void show_app_menu(HWND owner) {
    g.in_menu = 1;
    HMENU m = CreatePopupMenu(), sub = CreatePopupMenu();
    int done = 0; for (int i = 0; i < g.tl.count; i++) if (g.tl.items[i].done) done++;
    BOOL aon = autostart_query(NULL, 0);
    AppendMenuW(m, 0, CMD_TOGGLE, g.expanded ? L"\u6536\u8D77\u80F6\u56CA" : L"\u5C55\u5F00\u9762\u677F");
    AppendMenuW(m, 0x800, 0, NULL);
    AppendMenuW(m, g.cfg.pill_mode == 0 ? 8 : 0, CMD_COMPACT, L"\u80F6\u56CA\u6A21\u5F0F\uFF1A\u6781\u7B80");
    AppendMenuW(m, g.cfg.pill_mode == 1 ? 8 : 0, CMD_FOCUS, L"\u80F6\u56CA\u6A21\u5F0F\uFF1A\u7126\u70B9\u9884\u89C8");
    AppendMenuW(m, 0x800, 0, NULL);
    for (int i = 0; i < 4; i++) AppendMenuW(sub, g.cfg.theme == i ? 8 : 0, CMD_THEME0 + i, THEMES[i].label);
    AppendMenuW(m, 0x10, (UINT_PTR)sub, L"\u5207\u6362\u4E3B\u9898");
    AppendMenuW(m, g.cfg.pinned ? 8 : 0, CMD_PIN, L"\u7F6E\u9876\u56FA\u5B9A (Pin)");
    AppendMenuW(m, g.cfg.edge_tuck ? 8 : 0, CMD_TUCK, L"\u8D34\u8FB9\u81EA\u52A8\u534A\u9690");
    AppendMenuW(m, aon ? 8 : 0, CMD_AUTO, L"\u5F00\u673A\u81EA\u52A8\u542F\u52A8");
    AppendMenuW(m, 0, CMD_SHORTCUT, L"\u521B\u5EFA\u684C\u9762\u4E0E\u5F00\u59CB\u83DC\u5355\u56FE\u6807");
    AppendMenuW(m, 0, CMD_RESET, L"\u91CD\u7F6E\u4F4D\u7F6E");
    AppendMenuW(m, 0x800, 0, NULL);
    AppendMenuW(m, 0, CMD_OPEN, L"\u6253\u5F00 todo.md");
    AppendMenuW(m, done > 0 ? 0 : 1, CMD_CLEAR, L"\u6E05\u7406\u5DF2\u5B8C\u6210");
    AppendMenuW(m, 0x800, 0, NULL);
    AppendMenuW(m, 0, CMD_EXIT, L"\u9000\u51FA JotPill");
    POINT pt; GetCursorPos(&pt); SetForegroundWindow(owner);
    UINT cmd = (UINT)TrackPopupMenuEx(m, 0x182, pt.x, pt.y, owner, NULL);
    PostMessageW(owner, 0, 0, 0);
    DestroyMenu(m);
    g.in_menu = 0;
    if (cmd == CMD_TOGGLE) { if (g.expanded) collapse_card(); else expand_card(); }
    else if (cmd == CMD_COMPACT) set_pill_mode(0);
    else if (cmd == CMD_FOCUS) set_pill_mode(1);
    else if (cmd == CMD_PIN) { g.cfg.pinned = !g.cfg.pinned; cfg_save(&g.cfg); if (g.expanded) InvalidateRect(g.hwnd_card, NULL, 0); }
    else if (cmd == CMD_TUCK) toggle_tuck_mode();
    else if (cmd == CMD_AUTO) autostart_set(!aon);
    else if (cmd == CMD_SHORTCUT) { WCHAR d[520], p[520]; install_shortcuts_impl(d, 520, p, 520, 0); }
    else if (cmd == CMD_RESET) {
        g.cfg.has_pos = 0; int x, y, pw, ph; pill_untucked_pos(&x, &y); pill_size(&pw, &ph);
        g.cfg.x = x; g.cfg.y = y; g.cfg.has_pos = 1; cfg_save(&g.cfg);
        g.tucked = 0; g.tuck_side = detect_tuck(x, pw);
        if (!g.expanded) render_pill(x, y, 1);
    } else if (cmd == CMD_OPEN) {
        WCHAR tp[520]; get_data_file(tp, 520, L"todo.md");
        if (GetFileAttributesW(tp) == (DWORD)-1) tl_save(&g.tl);
        ShellExecuteW(g.hwnd_pill, L"open", tp, NULL, NULL, SW_SHOWNORM_);
    } else if (cmd == CMD_CLEAR) clear_completed();
    else if (cmd == CMD_EXIT) PostMessageW(g.hwnd_pill, WM_CLOSE_, 0, 0);
    else if (cmd >= CMD_THEME0 && cmd < CMD_THEME0 + 4) set_theme((int)(cmd - CMD_THEME0));
}

static void copy_clip(HWND h, LPCWSTR s) {
    if (!OpenClipboard(h)) return;
    EmptyClipboard();
    SIZE_T nb = (wlen(s) + 1) * sizeof(WCHAR);
    HGLOBAL hg = GlobalAlloc(2, nb);
    if (hg) {
        void *p = GlobalLock(hg);
        if (p) { memcpy(p, s, nb); GlobalUnlock(hg); if (!SetClipboardData(13, hg)) GlobalFree(hg); }
        else GlobalFree(hg);
    }
    CloseClipboard();
}

static void delete_at(int oi) {
    commit_check();
    if (oi < 0 || oi >= g.tl.count) return;
    undo_push();
    for (int i = oi; i + 1 < g.tl.count; i++) g.tl.items[i] = g.tl.items[i + 1];
    g.tl.count--;
    if (g.edit_orig_idx == oi) { g.edit_orig_idx = -1; if (g.hwnd_edit) SetWindowTextW(g.hwnd_edit, L""); layout_edit(); }
    tl_save(&g.tl); g.show_undo = 1; sync_visible(); refresh_ram_lbl();
    InvalidateRect(g.hwnd_card, NULL, 0);
}

static void submit_edit(void) {
    if (!g.hwnd_edit) return;
    WCHAR buf[224]; int n = GetWindowTextW(g.hwnd_edit, buf, 224);
    WCHAR *s = buf; while (*s == L' ' || *s == L'\t') s++;
    while (n > 0 && (buf[n - 1] == L' ' || buf[n - 1] == L'\t')) buf[--n] = 0;
    if (!*s) { if (g.edit_orig_idx >= 0) { g.edit_orig_idx = -1; layout_edit(); InvalidateRect(g.hwnd_card, NULL, 0); } return; }
    undo_push();
    if (g.edit_orig_idx >= 0 && g.edit_orig_idx < g.tl.count) {
        wcpy(g.tl.items[g.edit_orig_idx].raw, 224, s);
        task_parse(&g.tl.items[g.edit_orig_idx]);
        g.edit_orig_idx = -1; layout_edit();
    } else {
        tl_push(&g.tl, s, 0);
        if (g.filter_mode == 2) g.filter_mode = 0;
    }
    tl_save(&g.tl); SetWindowTextW(g.hwnd_edit, L"");
    g.show_undo = 0; sync_visible(); refresh_ram_lbl();
    InvalidateRect(g.hwnd_card, NULL, 0); SetFocus(g.hwnd_edit);
}

static BOOL handle_key(UINT vk, BOOL from_edit) {
    BOOL ctrl = (GetKeyState(VK_CTRL_) & 0x8000) != 0;
    if (vk == VK_ESC_) {
        if (g.edit_orig_idx >= 0) { g.edit_orig_idx = -1; if (g.hwnd_edit) SetWindowTextW(g.hwnd_edit, L""); layout_edit(); InvalidateRect(g.hwnd_card, NULL, 0); return 1; }
        collapse_card(); return 1;
    }
    if (vk == VK_UP_ || vk == VK_DOWN_) {
        if (g.vis_n > 0) {
            if (vk == VK_UP_) g.sel_row = (g.sel_row <= 0) ? g.vis_n - 1 : g.sel_row - 1;
            else g.sel_row = (g.sel_row < 0 || g.sel_row >= g.vis_n - 1) ? 0 : g.sel_row + 1;
            int rh = px(ROW_H), lh = px(LIST_BOT - LIST_TOP), top = g.sel_row * rh;
            if (top < g.scroll_y) g.scroll_y = top;
            else if (top + rh > g.scroll_y + lh) g.scroll_y = top + rh - lh;
            InvalidateRect(g.hwnd_card, NULL, 0);
        }
        return 1;
    }
    if (ctrl && vk == VK_RETURN_ && g.sel_row >= 0 && g.sel_row < g.vis_n) { start_check(g.vis_idx[g.sel_row]); return 1; }
    if (ctrl && vk == VK_DEL_ && g.sel_row >= 0 && g.sel_row < g.vis_n) { delete_at(g.vis_idx[g.sel_row]); return 1; }
    if (ctrl && vk >= VK_1_ && vk <= VK_3_) { g.filter_mode = (int)(vk - VK_1_); g.scroll_y = 0; g.sel_row = -1; sync_visible(); InvalidateRect(g.hwnd_card, NULL, 0); return 1; }
    if (ctrl && vk == VK_Z_ && (!from_edit || GetWindowTextLengthW(g.hwnd_edit) == 0)) return do_undo_refresh();
    return 0;
}

static BOOL pt_in(int x, int y, RECT r) { return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom; }
static void hit_card(int x, int y, int *z, int *row, int *act) {
    *z = 0; *row = -1; *act = 0;
    for (int i = 0; i < 4; i++) if (pt_in(x, y, g.rc_btn[i])) { *z = 10 + i; return; }
    for (int i = 0; i < 3; i++) if (pt_in(x, y, g.rc_tab[i])) { *z = 20 + i; return; }
    if (g.show_undo && g.undo_n > 0 && pt_in(x, y, g.rc_undo)) { *z = 41; return; }
    int done = 0; for (int i = 0; i < g.tl.count; i++) if (g.tl.items[i].done) done++;
    if (done > 0 && pt_in(x, y, g.rc_clear)) { *z = 40; return; }
    if (pt_in(x, y, g.rc_inp)) { *z = 2; return; }
    if (pt_in(x, y, g.rc_hdr)) { *z = 1; return; }
    int lt = px(LIST_TOP), lb = px(LIST_BOT);
    if (y >= lt && y < lb && g.vis_n > 0) {
        int r = (y - lt + g.scroll_y) / px(ROW_H);
        if (r >= 0 && r < g.vis_n) {
            *z = 30; *row = r;
            int cw = px(CARD_W);
            if (x >= cw - px(38) && x <= cw - px(10)) *act = 2;
            else if (x >= px(14) && x <= px(44)) *act = 1;
        }
    }
}

/* ==================== Window Procedures ==================== */
static void start_tuck(BOOL tuck_in) {
    if (!g.tuck_side) return;
    KillTimer(g.hwnd_pill, TMR_TUCK_DELAY);
    int pw, ph, fx, fy; pill_size(&pw, &ph); pill_untucked_pos(&fx, &fy);
    RECT r; GetWindowRect(g.hwnd_pill, &r);
    int tx = tuck_in ? tucked_x(g.tuck_side, pw) : fx;
    if (r.left == tx && g.tucked == tuck_in) return;
    g.tucked = tuck_in; g.tuck_anim = 1; g.tuck_t0 = now_ms();
    g.tuck_x0 = r.left; g.tuck_x1 = tx; g.tuck_y = fy; g.tuck_target = tuck_in;
    if (!tuck_in) render_pill(r.left, fy, 1);
    SetTimer(g.hwnd_pill, TMR_TUCK_ANIM, 12, NULL);
}

static LRESULT WAPI pill_proc(HWND h, UINT msg, WPARAM wp, LPARAM lp) {
    if (msg == WM_MOUSEMOVE_) {
        if (!g.pill_track) { TRACKMOUSEEVENT t = {sizeof(t), 2, h, 0}; TrackMouseEvent(&t); g.pill_track = 1; }
        if (g.tucked && !g.tuck_anim) { g.pill_hover = 1; start_tuck(0); }
        else { KillTimer(h, TMR_TUCK_DELAY); if (!g.pill_hover) { g.pill_hover = 1; render_pill(0, 0, 0); } }
        if (g.pill_down) {
            POINT pt; GetCursorPos(&pt);
            int dx = pt.x - g.drag_pt.x, dy = pt.y - g.drag_pt.y, th = px(4);
            if (!g.pill_drag && (dx > th || dx < -th || dy > th || dy < -th)) g.pill_drag = 1;
            if (g.pill_drag) SetWindowPos(h, (HWND)-1, g.drag_win.x + dx, g.drag_win.y + dy, 0, 0, SWP_NOSIZE_ | SWP_NOACT_);
        }
        return 0;
    }
    if (msg == WM_MOUSELEAVE_) {
        g.pill_track = 0;
        if (g.pill_hover) { g.pill_hover = 0; if (!g.tuck_anim) render_pill(0, 0, 0); }
        if (g.cfg.edge_tuck && g.tuck_side && !g.tucked && !g.pill_drag && !g.in_menu && !g.expanded)
            SetTimer(h, TMR_TUCK_DELAY, 600, NULL);
        return 0;
    }
    if (msg == WM_TIMER_) {
        if (wp == TMR_TRIM) { KillTimer(h, TMR_TRIM); if (!g.expanded) trim_working_set(); return 0; }
        if (wp == TMR_OSD) { KillTimer(h, TMR_OSD); g.osd[0] = 0; if (!g.expanded) render_pill(0, 0, 0); return 0; }
        if (wp == TMR_TUCK_DELAY) { KillTimer(h, TMR_TUCK_DELAY); if (!g.pill_hover && !g.expanded && !g.in_menu) start_tuck(1); return 0; }
        if (wp == TMR_TUCK_ANIM) {
            float t = clamp01((float)(now_ms() - g.tuck_t0) / 110.0f), e = 1.0f - (1.0f - t) * (1.0f - t) * (1.0f - t);
            int cx = g.tuck_x0 + (int)((g.tuck_x1 - g.tuck_x0) * e + 0.5f);
            SetWindowPos(h, (HWND)-1, cx, g.tuck_y, 0, 0, SWP_NOSIZE_ | SWP_NOACT_);
            if (t >= 1.0f) { KillTimer(h, TMR_TUCK_ANIM); g.tuck_anim = 0; g.tucked = g.tuck_target; render_pill(g.tuck_x1, g.tuck_y, 1); }
            return 0;
        }
    }
    if (msg == WM_SETCURSOR_ && (lp & 0xFFFF) == 1) { SetCursor(g.cur_hand); return 1; }
    if (msg == WM_LBUTTONDOWN_) {
        GetCursorPos(&g.drag_pt); RECT r; GetWindowRect(h, &r); g.drag_win = (POINT){r.left, r.top};
        g.pill_down = 1; g.pill_drag = 0; SetCapture(h); return 0;
    }
    if (msg == WM_LBUTTONUP_ && g.pill_down) {
        BOOL dr = g.pill_drag; g.pill_down = g.pill_drag = 0; ReleaseCapture();
        if (dr) {
            RECT r, wa = work_area(h); GetWindowRect(h, &r);
            int pw, ph; pill_size(&pw, &ph);
            int sx = r.left, sy = r.top, th = px(16), m = px(6);
            clamp_pos(&sx, &sy, pw, ph, wa, 0);
            if (sx - wa.left <= th) sx = wa.left + m; else if ((wa.right - pw) - sx <= th) sx = wa.right - pw - m;
            if (sy - wa.top <= th) sy = wa.top + m; else if ((wa.bottom - ph) - sy <= th) sy = wa.bottom - ph - m;
            SetWindowPos(h, (HWND)-1, sx, sy, 0, 0, SWP_NOSIZE_ | SWP_NOACT_);
            g.cfg.x = sx; g.cfg.y = sy; g.cfg.has_pos = 1; cfg_save(&g.cfg);
            g.tuck_side = detect_tuck(sx, pw); g.tucked = 0;
        } else expand_card();
        return 0;
    }
    if (msg == WM_MBUTTONUP_) { set_pill_mode(!g.cfg.pill_mode); return 0; }
    if (msg == WM_MOUSEWHEEL_) {
        int d = hi16s((LPARAM)wp), k = (int)(wp & 0xFFFF);
        if (k & 8) { set_opacity_osd(g.cfg.opacity + (d > 0 ? 5 : -5)); return 0; }
        int fi[512], fn = build_sorted(&g.tl, 1, fi, 512);
        if (k & 4) {
            if (!g.cfg.pill_mode) set_pill_mode(1);
            if (fn > 1) { g.focus_idx = (g.focus_idx + (d > 0 ? fn - 1 : 1)) % fn; render_pill(0, 0, 0); }
            return 0;
        }
        if (d < 0) { if (!g.cfg.pill_mode) set_pill_mode(1); else if (fn > 1) { g.focus_idx = (g.focus_idx + 1) % fn; render_pill(0, 0, 0); } else set_pill_mode(0); }
        else { if (g.cfg.pill_mode) { if (fn > 1 && g.focus_idx > 0) { g.focus_idx--; render_pill(0, 0, 0); } else set_pill_mode(0); } else set_pill_mode(1); }
        return 0;
    }
    if (msg == WM_RBUTTONUP_) { show_app_menu(h); return 0; }
    if (msg == WM_HOTKEY_ && wp == HOTKEY_ID) { if (g.expanded) collapse_card(); else expand_card(); return 0; }
    if (msg == WM_JOT_TRAY) {
        UINT ev = (UINT)(lp & 0xFFFF);
        if (ev == WM_LBUTTONUP_) { if (g.expanded) collapse_card(); else expand_card(); }
        else if (ev == WM_RBUTTONUP_) show_app_menu(h);
        return 0;
    }
    if (msg == WM_JOT_RELOAD) {
        cfg_load(&g.cfg); tl_load(&g.tl); sync_visible(); register_hk();
        if (g.expanded) { set_theme(g.cfg.theme); refresh_ram_lbl(); InvalidateRect(g.hwnd_card, NULL, 0); }
        else render_pill(0, 0, 0);
        return 0;
    }
    if (msg == WM_JOT_TOGGLE) { if (g.expanded) collapse_card(); else expand_card(); return 0; }
    if (msg == WM_JOT_THEME) { set_theme((g.cfg.theme + 1) % 4); return 0; }
    if (msg == WM_JOT_MODE) { set_pill_mode(!g.cfg.pill_mode); return 0; }
    if (msg == WM_JOT_OPACITY) { set_opacity_osd((int)wp); return 0; }
    if (msg == WM_JOT_TUCK) { toggle_tuck_mode(); return 0; }
    if (msg == WM_JOT_CHECK0 && g.expanded && g.vis_n > 0) { start_check(g.vis_idx[0]); return 0; }
    if (msg == WM_JOT_EXPAND) { expand_card(); return 0; }
    if (msg == WM_JOT_COLLAPSE) { if (g.expanded) collapse_card(); return 0; }
    if (msg == WM_DPICHANGED_) {
        int nd = lo16s((LPARAM)wp);
        if (nd >= 96 && nd != g.dpi) { g.dpi = nd; g.scale = (float)nd / 96.0f; if (!g.expanded) render_pill(0, 0, 0); }
        return 0;
    }
    if (msg == WM_CLOSE_) {
        if (g.hk_reg) UnregisterHotKey(h, HOTKEY_ID);
        if (g.tray_added) { NOTIFYICONDATAW n; memset(&n, 0, sizeof(n)); n.cbSize = sizeof(n); n.hWnd = h; n.uID = TRAY_UID; Shell_NotifyIconW(2, &n); }
        if (g.hwnd_card) { DestroyWindow(g.hwnd_card); g.hwnd_card = NULL; }
        free_card_gdi();
        if (g.icon_sm) DestroyIcon(g.icon_sm);
        if (g.icon_big) DestroyIcon(g.icon_big);
        DestroyWindow(h);
        return 0;
    }
    if (msg == WM_DESTROY_) { PostQuitMessage(0); return 0; }
    return DefWindowProcW(h, msg, wp, lp);
}

static LRESULT WAPI card_proc(HWND h, UINT msg, WPARAM wp, LPARAM lp) {
    if (msg == WM_ERASEBKGND_) return 1;
    if (msg == WM_PAINT_) { paint_card(); return 0; }
    if (msg == WM_CTLCOLOREDIT_) {
        SetTextColor((HDC)wp, to_cref(cur_th()->text));
        SetBkColor((HDC)wp, to_cref(cur_th()->input_bg));
        return (LRESULT)g.br_edit;
    }
    if (msg == WM_TIMER_) {
        if (wp == TMR_EXPAND) {
            float t = clamp01((float)(now_ms() - g.anim_t0) / 120.0f), e = 1.0f - (1.0f - t) * (1.0f - t) * (1.0f - t);
            SetWindowPos(h, (HWND)-1, g.anim_x, g.anim_y0 + (int)((g.anim_y1 - g.anim_y0) * e + 0.5f), 0, 0, SWP_NOSIZE_ | SWP_NOACT_);
            SetLayeredWindowAttributes(h, 0, (BYTE)(180 + (int)(75 * e + 0.5f)), LWA_ALPHA_);
            if (t >= 1.0f) {
                KillTimer(h, TMR_EXPAND); g.anim_exp = 0;
                INT_PTR ex = GetWindowLongPtrW(h, GWL_EXSTYLE_);
                SetWindowLongPtrW(h, GWL_EXSTYLE_, ex & ~(INT_PTR)WS_EX_LAYERED_);
                SetWindowPos(h, (HWND)-1, g.anim_x, g.anim_y1, 0, 0, SWP_NOSIZE_ | SWP_NOACT_ | SWP_FRAME_);
                InvalidateRect(h, NULL, 0);
            }
            return 0;
        }
        if (wp == TMR_CHECK) {
            g.chk_t = clamp01((float)(now_ms() - g.chk_t0) / 160.0f);
            if (g.chk_t >= 1.0f) commit_check();
            InvalidateRect(h, NULL, 0);
            return 0;
        }
    }
    if (msg == WM_ACTIVATE_ && (wp & 0xFFFF) == 0) {
        if (g.expanded && !g.cfg.pinned && !g.in_menu && !g.ime_comp && (HWND)lp != g.hwnd_edit && (HWND)lp != g.hwnd_pill)
            collapse_card();
        return 0;
    }
    if (msg == WM_MOUSEMOVE_) {
        if (!g.card_track) { TRACKMOUSEEVENT t = {sizeof(t), 2, h, 0}; TrackMouseEvent(&t); g.card_track = 1; }
        if (g.card_drag) {
            POINT pt; GetCursorPos(&pt);
            SetWindowPos(h, (HWND)-1, g.drag_win.x + pt.x - g.drag_pt.x, g.drag_win.y + pt.y - g.drag_pt.y, 0, 0, SWP_NOSIZE_ | SWP_NOACT_);
            return 0;
        }
        int z, r, a; hit_card(lo16s(lp), hi16s(lp), &z, &r, &a);
        if (z != g.hov_zone || r != g.hov_row || a != g.hov_act) { g.hov_zone = z; g.hov_row = r; g.hov_act = a; InvalidateRect(h, NULL, 0); }
        return 0;
    }
    if (msg == WM_MOUSELEAVE_) {
        g.card_track = 0;
        if (g.hov_zone || g.hov_row >= 0) { g.hov_zone = 0; g.hov_row = -1; g.hov_act = 0; InvalidateRect(h, NULL, 0); }
        return 0;
    }
    if (msg == WM_SETCURSOR_ && (lp & 0xFFFF) == 1) {
        SetCursor(g.hov_zone == 2 ? g.cur_ibeam : (g.hov_zone >= 10 ? g.cur_hand : g.cur_arrow));
        return 1;
    }
    if (msg == WM_LBUTTONDOWN_) {
        int z, r, a; hit_card(lo16s(lp), hi16s(lp), &z, &r, &a);
        if (z == 1) { GetCursorPos(&g.drag_pt); RECT rc; GetWindowRect(h, &rc); g.drag_win = (POINT){rc.left, rc.top}; g.card_drag = 1; SetCapture(h); return 0; }
        if (z == 2) { if (g.hwnd_edit) SetFocus(g.hwnd_edit); return 0; }
        if (z == 10) set_theme((g.cfg.theme + 1) % 4);
        else if (z == 11) set_pill_mode(!g.cfg.pill_mode);
        else if (z == 12) { g.cfg.pinned = !g.cfg.pinned; cfg_save(&g.cfg); InvalidateRect(h, NULL, 0); }
        else if (z == 13) collapse_card();
        else if (z >= 20 && z <= 22) { g.filter_mode = z - 20; g.scroll_y = 0; g.sel_row = -1; sync_visible(); InvalidateRect(h, NULL, 0); }
        else if (z == 40) clear_completed();
        else if (z == 41) do_undo_refresh();
        else if (z == 30 && r >= 0 && r < g.vis_n) {
            int oi = g.vis_idx[r];
            if (a == 2) delete_at(oi);
            else if (a == 1) start_check(oi);
            else { g.sel_row = r; InvalidateRect(h, NULL, 0); }
        }
        return 0;
    }
    if (msg == WM_LBUTTONDBLCLK_) {
        int z, r, a; hit_card(lo16s(lp), hi16s(lp), &z, &r, &a);
        if (z == 30 && a != 2 && r >= 0 && r < g.vis_n) { g.sel_row = r; begin_edit_task(g.vis_idx[r]); }
        return 0;
    }
    if (msg == WM_LBUTTONUP_ && g.card_drag) {
        g.card_drag = 0; ReleaseCapture();
        RECT rc, wa = work_area(h); GetWindowRect(h, &rc);
        int x = rc.left, y = rc.top; clamp_pos(&x, &y, px(CARD_W), px(CARD_H), wa, px(4));
        SetWindowPos(h, (HWND)-1, x, y, 0, 0, SWP_NOSIZE_ | SWP_NOACT_);
        return 0;
    }
    if (msg == WM_RBUTTONUP_) {
        int z, r, a; hit_card(lo16s(lp), hi16s(lp), &z, &r, &a);
        if (z == 30 && r >= 0 && r < g.vis_n) {
            int oi = g.vis_idx[r]; g.in_menu = 1;
            HMENU m = CreatePopupMenu();
            AppendMenuW(m, 0, CMD_REDIT, L"\u7F16\u8F91\u4EFB\u52A1 (\u53CC\u51FB)");
            AppendMenuW(m, 0, CMD_RCOPY, L"\u590D\u5236\u4EFB\u52A1\u6587\u672C");
            AppendMenuW(m, 0, CMD_RPRIO, L"\u5207\u6362\u4F18\u5148\u7EA7 (!1 / !2 / \u666E\u901A)");
            AppendMenuW(m, 0, CMD_RTOG, g.tl.items[oi].done ? L"\u6062\u590D\u5F85\u529E" : L"\u6807\u8BB0\u5B8C\u6210");
            AppendMenuW(m, 0x800, 0, NULL);
            AppendMenuW(m, 0, CMD_RDEL, L"\u5220\u9664\u4EFB\u52A1");
            POINT pt; GetCursorPos(&pt);
            UINT c = (UINT)TrackPopupMenuEx(m, 0x182, pt.x, pt.y, h, NULL);
            DestroyMenu(m); g.in_menu = 0;
            if (c == CMD_REDIT) begin_edit_task(oi);
            else if (c == CMD_RCOPY) copy_clip(h, g.tl.items[oi].title);
            else if (c == CMD_RPRIO) { undo_push(); task_cycle_prio(&g.tl.items[oi]); tl_save(&g.tl); sync_visible(); InvalidateRect(h, NULL, 0); }
            else if (c == CMD_RTOG) start_check(oi);
            else if (c == CMD_RDEL) delete_at(oi);
        } else show_app_menu(h);
        return 0;
    }
    if (msg == WM_MOUSEWHEEL_) {
        g.scroll_y -= (hi16s((LPARAM)wp) * px(36)) / 120;
        sync_visible(); InvalidateRect(h, NULL, 0); return 0;
    }
    if (msg == WM_KEYDOWN_ && handle_key((UINT)wp, 0)) return 0;
    if (msg == WM_DPICHANGED_) {
        int nd = lo16s((LPARAM)wp);
        if (nd >= 96 && nd != g.dpi) {
            g.dpi = nd; g.scale = (float)nd / 96.0f;
            update_card_rects(); build_card_gdi(); layout_edit();
            SetWindowPos(h, (HWND)-1, 0, 0, px(CARD_W), px(CARD_H), SWP_NOMOVE_ | SWP_NOACT_);
            InvalidateRect(h, NULL, 0);
        }
        return 0;
    }
    if (msg == WM_CLOSE_) { collapse_card(); return 0; }
    return DefWindowProcW(h, msg, wp, lp);
}

static LRESULT WAPI edit_proc(HWND h, UINT msg, WPARAM wp, LPARAM lp) {
    if (msg == WM_IME_START) g.ime_comp = 1;
    else if (msg == WM_IME_END) g.ime_comp = 0;
    else if (msg == WM_KEYDOWN_) {
        if (wp == VK_RETURN_ && !(GetKeyState(VK_CTRL_) & 0x8000)) { submit_edit(); return 0; }
        if (handle_key((UINT)wp, 1)) return 0;
    } else if (msg == WM_CHAR_ && (wp == VK_RETURN_ || wp == VK_ESC_)) return 0;
    else if (msg == WM_SETFOCUS_) { g.edit_focus = 1; InvalidateRect(g.hwnd_card, NULL, 0); }
    else if (msg == WM_KILLFOCUS_) { g.edit_focus = 0; InvalidateRect(g.hwnd_card, NULL, 0); }
    return CallWindowProcW(g.orig_edit_proc, h, msg, wp, lp);
}

/* ==================== Benchmark, Visual Snapshot & GUI Main ==================== */
#ifndef JOTPILL_GUI_SUBSYSTEM
static void write_bmp(LPCWSTR path, int w, int h, const uint32_t *px_buf) {
    uint8_t hdr[54]; memset(hdr, 0, 54);
    uint32_t img = (uint32_t)(w * h * 4), fsz = 54 + img;
    hdr[0] = 'B'; hdr[1] = 'M'; memcpy(hdr + 2, &fsz, 4); hdr[10] = 54; hdr[14] = 40;
    int32_t neg_h = -h;
    memcpy(hdr + 18, &w, 4); memcpy(hdr + 22, &neg_h, 4); hdr[26] = 1; hdr[28] = 32; memcpy(hdr + 34, &img, 4);
    HANDLE f = CreateFileW(path, GENERIC_W, 0, NULL, CREATE_ALWAYS_, 0x80, NULL);
    if (f != (HANDLE)-1) { DWORD wr = 0; WriteFile(f, hdr, 54, &wr, NULL); WriteFile(f, px_buf, img, &wr, NULL); CloseHandle(f); }
}

static int run_snapshot(LPCWSTR out_dir) {
    ensure_dirs(out_dir);
    g.chk_orig_idx = -1; g.edit_orig_idx = -1; g.sel_row = 1; g.hov_row = -1; g.hov_zone = 11;
    pick_font_name(); g.dpi = 144; g.scale = 1.5f; g.cfg.opacity = 100; g.win11_corners = 1;
    tl_push(&g.tl, L"\u63D0\u4EA4\u6210\u7EE9\u8868 @12-20 #UCAS !1", 0);
    tl_push(&g.tl, L"\u4F18\u5316 C17 SDF \u6E32\u67D3\u5F15\u64CE @\u4ECA\u5929 #UI !2", 0);
    tl_push(&g.tl, L"\u53D1\u5E03 v0.3 \u6781\u81F4\u539F\u751F\u7248 #docs", 0);
    tl_push(&g.tl, L"\u9A8C\u8BC1 50 \u8F6E\u96F6\u53E5\u67C4\u6CC4\u6F0F #\u6027\u80FD", 1);
    undo_push(); g.show_undo = 1; sync_visible(); update_card_rects();
    wcpy(g.ram_lbl, 32, L"380 KB RAM"); g.edit_focus = 1; g.edit_orig_idx = 0;

    /* Pill snapshots (composited over #222630 backdrop for clean inspection) */
    for (int m = 0; m < 2; m++) {
        g.cfg.pill_mode = m; int pw, ph; pill_size(&pw, &ph);
        uint32_t *buf = (uint32_t *)halloc((SIZE_T)pw * ph * 4);
        Canvas c = {buf, pw, ph, 0, 1};
        HFONT fm = make_font(12.2f, 0, 4), fb = make_font(10.5f, 1, 4);
        paint_pill_canvas(&c, fm, fb);
        DeleteObject(fm); DeleteObject(fb);
        for (int i = 0; i < pw * ph; i++) {
            uint32_t a = buf[i] >> 24, inv = 255 - a;
            uint32_t r = ((buf[i] >> 16) & 0xFF) + ((0x22 * inv + 127) >> 8);
            uint32_t gg = ((buf[i] >> 8) & 0xFF) + ((0x26 * inv + 127) >> 8);
            uint32_t b = (buf[i] & 0xFF) + ((0x30 * inv + 127) >> 8);
            buf[i] = 0xFF000000u | (r << 16) | (gg << 8) | b;
        }
        WCHAR p[520]; wcpy(p, 520, out_dir); wcat(p, 520, m ? L"\\pill_focus.bmp" : L"\\pill_compact.bmp");
        write_bmp(p, pw, ph, buf); hfree(buf);
    }

    /* 4 Theme Card snapshots */
    static const LPCWSTR cnames[4] = {L"\\card_obsidian.bmp", L"\\card_frost.bmp", L"\\card_nord.bmp", L"\\card_rosepine.bmp"};
    int cw = px(CARD_W), ch = px(CARD_H), bh_max = px(BAND_H);
    HDC sdc = GetDC(NULL), mdc = CreateCompatibleDC(sdc);
    uint32_t *strip = NULL; HBITMAP sb = make_dib(mdc, cw, bh_max, &strip);
    HGDIOBJ ob = SelectObject(mdc, sb);
    uint32_t *full = (uint32_t *)halloc((SIZE_T)cw * ch * 4);
    for (int ti = 0; ti < 4; ti++) {
        g.cfg.theme = ti; build_card_gdi();
        for (int by = 0; by < ch; by += bh_max) {
            int bh = (by + bh_max <= ch) ? bh_max : (ch - by);
            Canvas cv = {strip, cw, bh, by, 0};
            paint_card_band(&cv, mdc, cw, ch); GdiFlush();
            memcpy(full + by * cw, strip, (SIZE_T)cw * bh * 4);
        }
        WCHAR p[520]; wcpy(p, 520, out_dir); wcat(p, 520, cnames[ti]);
        write_bmp(p, cw, ch, full);
    }
    hfree(full); SelectObject(mdc, ob); DeleteObject(sb); DeleteDC(mdc); ReleaseDC(NULL, sdc);
    free_card_gdi(); tl_free(&g.tl);
    return 0;
}

static int run_bench(void) {
    int64_t freq = 1, t0, t1; QueryPerformanceFrequency(&freq);
    g.chk_orig_idx = -1; g.edit_orig_idx = -1; g.sel_row = -1; g.hov_row = -1;
    pick_font_name(); g.dpi = 96; g.scale = 1.0f; g.cfg.opacity = 100; g.win11_corners = 1;
    tl_push(&g.tl, L"\u63D0\u4EA4\u6210\u7EE9\u8868 @12-20 #UCAS !1", 0);
    tl_push(&g.tl, L"Optimize C17 SDF rasterizer @today #UI !2", 0);
    tl_push(&g.tl, L"Ship v0.3 native binary #release", 0);
    tl_push(&g.tl, L"Verify zero handle leak #perf", 1);
    sync_visible(); update_card_rects(); build_card_gdi(); wcpy(g.ram_lbl, 32, L"380 KB RAM");

    Task tmp; wcpy(tmp.raw, 224, L"\u63D0\u4EA4\u6210\u7EE9\u8868 @12-20 #UCAS !1");
    for (int i = 0; i < 200; i++) task_parse(&tmp);
    QueryPerformanceCounter(&t0);
    for (int i = 0; i < 1000; i++) task_parse(&tmp);
    QueryPerformanceCounter(&t1);
    double parse_us = (double)(t1 - t0) * 1e6 / (double)freq / 1000.0;

    g.cfg.pill_mode = 0; int pw, ph; pill_size(&pw, &ph);
    uint32_t *pbuf = (uint32_t *)halloc((SIZE_T)pw * ph * 4);
    Canvas pc = {pbuf, pw, ph, 0, 1}; const Theme *th = cur_th();
    for (int i = 0; i < 120; i++) {
        memset(pbuf, 0, (SIZE_T)pw * ph * 4);
        sdf_rrect_shadow(&pc, 8, 8, (float)(pw - 16), 36, 18, 6.5f, 2.4f, 92);
        sdf_fill_rrect_grad(&pc, 8, 8, (float)(pw - 16), 36, 18, adj_rgb(th->pill_bg, 0.06f), th->pill_alpha, adj_rgb(th->pill_bg, -0.04f), th->pill_alpha);
        sdf_stroke_rrect_grad(&pc, 8, 8, (float)(pw - 16), 36, 18, 1.05f, th->border_rgb, th->border_a, 12);
        sdf_arc_ring(&pc, 27, 26, 8, 2.2f, 0.75f, th->track_rgb, th->track_a, th->accent);
        sdf_circle(&pc, 27, 26, 2.3f, th->accent, 255);
        if (i == 119) QueryPerformanceCounter(&t0);
    }
    for (int i = 0; i < 1000; i++) {
        memset(pbuf, 0, (SIZE_T)pw * ph * 4);
        sdf_rrect_shadow(&pc, 8, 8, (float)(pw - 16), 36, 18, 6.5f, 2.4f, 92);
        sdf_fill_rrect_grad(&pc, 8, 8, (float)(pw - 16), 36, 18, adj_rgb(th->pill_bg, 0.06f), th->pill_alpha, adj_rgb(th->pill_bg, -0.04f), th->pill_alpha);
        sdf_stroke_rrect_grad(&pc, 8, 8, (float)(pw - 16), 36, 18, 1.05f, th->border_rgb, th->border_a, 12);
        sdf_arc_ring(&pc, 27, 26, 8, 2.2f, 0.75f, th->track_rgb, th->track_a, th->accent);
        sdf_circle(&pc, 27, 26, 2.3f, th->accent, 255);
    }
    QueryPerformanceCounter(&t1);
    double pill_us = (double)(t1 - t0) * 1e6 / (double)freq / 1000.0; hfree(pbuf);

    int cw = CARD_W, ch = CARD_H; HDC sdc = GetDC(NULL), mdc = CreateCompatibleDC(sdc);
    uint32_t *strip = NULL; HBITMAP sb = make_dib(mdc, cw, BAND_H, &strip); HGDIOBJ ob = SelectObject(mdc, sb);
    QueryPerformanceCounter(&t0);
    for (int i = 0; i < 200; i++) {
        for (int by = 0; by < ch; by += BAND_H) {
            int bh = (by + BAND_H <= ch) ? BAND_H : (ch - by); Canvas cv = {strip, cw, bh, by, 0};
            uint32_t bg = 0xFF000000u | th->bg; for (int k = 0; k < cw * bh; k++) strip[k] = bg;
            if (by < 48) sdf_fill_rect_grad(&cv, 0, 0, (float)cw, 48, th->accent, 14, th->accent, 0);
            sdf_fill_rrect(&cv, 12, 50, (float)(cw - 24), 34, 8, th->input_bg, 255);
            sdf_stroke_rrect_grad(&cv, 12, 50, (float)(cw - 24), 34, 8, 1.2f, th->accent, 240, 240);
            sdf_fill_rrect(&cv, 12, 92, (float)(cw - 24), 26, 7, th->surface, 255);
            for (int r = 0; r < 4; r++) {
                float ry = 126.0f + r * 40.0f; if (ry + 40 <= by || ry >= by + bh) continue;
                sdf_fill_rrect(&cv, 21, ry + 12, 16, 16, 4.5f, r == 3 ? th->accent : th->row_hover, 255);
                if (r == 3) sdf_checkmark(&cv, 29, ry + 20, 11, 1.8f, 1.0f, th->accent_text, 255);
                sdf_fill_rrect(&cv, 180, ry + 11, 52, 18, 5, th->tag, 42);
            }
        }
    }
    QueryPerformanceCounter(&t1); double card_sdf_us = (double)(t1 - t0) * 1e6 / (double)freq / 200.0;
    QueryPerformanceCounter(&t0);
    for (int i = 0; i < 200; i++) for (int by = 0; by < ch; by += BAND_H) {
        Canvas cv = {strip, cw, (by + BAND_H <= ch) ? BAND_H : (ch - by), by, 0}; paint_card_band(&cv, mdc, cw, ch);
    }
    QueryPerformanceCounter(&t1); double card_us = (double)(t1 - t0) * 1e6 / (double)freq / 200.0;
    SelectObject(mdc, ob); DeleteObject(sb); DeleteDC(mdc); ReleaseDC(NULL, sdc); free_card_gdi(); tl_free(&g.tl);
    WCHAR line[288]; wcpy(line, 288, L"JotPill v0.3.0 Native C17 Benchmark (QPC)\n  parse_us=");
    wcat_f(line, 288, parse_us, 2); wcat(line, 288, L"\n  pill_sdf_us="); wcat_f(line, 288, pill_us, 2);
    wcat(line, 288, L"\n  card_sdf_us="); wcat_f(line, 288, card_sdf_us, 2);
    wcat(line, 288, L"\n  card_frame_us="); wcat_f(line, 288, card_us, 2); wcat(line, 288, L"\n");
    out_w(line);
    return 0;
}
#endif

static int run_gui(void) {
    HWND ex = FindWindowW(L"JotPillPillWnd", NULL);
    if (ex) { PostMessageW(ex, WM_JOT_TOGGLE, 0, 0); return 0; }
    typedef LONG(WAPI * appid_t)(LPCWSTR);
    appid_t set_id = (appid_t)GetProcAddress(GetModuleHandleW(L"shell32.dll"), "SetCurrentProcessExplicitAppUserModelID");
    if (set_id) set_id(L"JotPill.Desktop.Capsule");
    enable_dpi_v2();
    g.hinst = GetModuleHandleW(NULL);
    g.chk_orig_idx = -1; g.edit_orig_idx = -1; g.sel_row = -1; g.hov_row = -1;
    cfg_load(&g.cfg); tl_load(&g.tl); pick_font_name();
    g.cur_arrow = LoadCursorW(NULL, (LPCWSTR)(uintptr_t)32512);
    g.cur_ibeam = LoadCursorW(NULL, (LPCWSTR)(uintptr_t)32513);
    g.cur_hand = LoadCursorW(NULL, (LPCWSTR)(uintptr_t)32649);
    g.dpi = 96; g.scale = 1.0f;

    WNDCLASSEXW wp; memset(&wp, 0, sizeof(wp));
    wp.cbSize = sizeof(wp); wp.style = CS_HREDRAW_ | CS_VREDRAW_; wp.lpfnWndProc = pill_proc;
    wp.hInstance = g.hinst; wp.hCursor = g.cur_arrow; wp.lpszClassName = L"JotPillPillWnd";
    RegisterClassExW(&wp);
    WNDCLASSEXW wc = wp; wc.style |= CS_DBLCLKS_; wc.lpfnWndProc = card_proc; wc.lpszClassName = L"JotPillCardWnd";
    RegisterClassExW(&wc);

    int x, y, pw, ph; pill_untucked_pos(&x, &y); pill_size(&pw, &ph);
    g.hwnd_pill = CreateWindowExW(WS_EX_TOPMOST_ | WS_EX_TOOLWINDOW_ | WS_EX_LAYERED_, L"JotPillPillWnd", L"JotPill",
        WS_POPUP_, x, y, pw, ph, NULL, NULL, g.hinst, NULL);
    if (!g.hwnd_pill) return 1;
    g.dpi = get_win_dpi(g.hwnd_pill); g.scale = (float)g.dpi / 96.0f;
    g.icon_sm = (HICON)LoadImageW(g.hinst, (LPCWSTR)(uintptr_t)1, 1, get_metric_dpi(49, g.dpi), get_metric_dpi(49, g.dpi), 0);
    g.icon_big = (HICON)LoadImageW(g.hinst, (LPCWSTR)(uintptr_t)1, 1, get_metric_dpi(11, g.dpi), get_metric_dpi(11, g.dpi), 0);
    if (g.icon_sm) SendMessageW(g.hwnd_pill, WM_SETICON_, 0, (LPARAM)g.icon_sm);
    if (g.icon_big) SendMessageW(g.hwnd_pill, WM_SETICON_, 1, (LPARAM)g.icon_big);
    setup_tray(); register_hk();

    pill_untucked_pos(&x, &y); pill_size(&pw, &ph);
    g.tuck_side = detect_tuck(x, pw); g.tucked = (g.tuck_side != 0);
    render_pill(g.tucked ? tucked_x(g.tuck_side, pw) : x, y, 1);
    ShowWindow(g.hwnd_pill, SW_SHOWNA_);
    trim_working_set();
    SetTimer(g.hwnd_pill, TMR_TRIM, 250, NULL);

    MSG msg;
    while (GetMessageW(&msg, NULL, 0, 0) > 0) { TranslateMessage(&msg); DispatchMessageW(&msg); }
    for (int i = 0; i < g.undo_n; i++) hfree(g.undo[i].items);
    tl_free(&g.tl);
    return (int)msg.wParam;
}

/* ==================== Native CLI & Dual Entry Points ==================== */
#ifndef JOTPILL_GUI_SUBSYSTEM
static void notify_gui(void) { HWND h = FindWindowW(L"JotPillPillWnd", NULL); if (h) PostMessageW(h, WM_JOT_RELOAD, 0, 0); }
static void spawn_gui_exe(void) {
    HWND h = FindWindowW(L"JotPillPillWnd", NULL);
    if (h) { PostMessageW(h, WM_JOT_TOGGLE, 0, 0); return; }
    WCHAR exe[520], cmd[540]; dir_of_self(exe, 520); wcat(exe, 520, L"jotpillw.exe");
    if (GetFileAttributesW(exe) == (DWORD)-1) { run_gui(); return; }
    wcpy(cmd, 540, L"\""); wcat(cmd, 540, exe); wcat(cmd, 540, L"\"");
    STARTUPINFOW si; memset(&si, 0, sizeof(si)); si.cb = sizeof(si);
    PROCESS_INFORMATION pi; memset(&pi, 0, sizeof(pi));
    if (CreateProcessW(exe, cmd, NULL, NULL, 0, 0x08000208, NULL, NULL, &si, &pi)) { CloseHandle(pi.hThread); CloseHandle(pi.hProcess); }
}

static WCHAR cli_b[3][520];
static int run_cli(int argc, LPWSTR *argv) {
    int a = 1; while (a < argc && wicmp(argv[a], L"--plain") == 0) a++;
    if (a >= argc) { spawn_gui_exe(); return 0; }
    LPCWSTR cmd = argv[a];
    if (wicmp(cmd, L"--foreground") == 0) return run_gui();
    if (wicmp(cmd, L"-v") == 0 || wicmp(cmd, L"--version") == 0) { out_w(L"jotpill 0.3.0\n"); return 0; }
    if (wicmp(cmd, L"-h") == 0 || wicmp(cmd, L"--help") == 0) {
        out_w(L"jotpill 0.3.0 \u2014 Native C17 Floating Todo Capsule & CLI\nCommands: add, ls/list, done, undo, rm, clear, theme, shortcut, autostart, mem, path, bench\n");
        return 0;
    }
    if (wicmp(cmd, L"bench") == 0) return run_bench();
    if (wicmp(cmd, L"--snapshot") == 0 && a + 1 < argc) return run_snapshot(argv[a + 1]);
    if (wicmp(cmd, L"path") == 0) {
        get_data_dir(cli_b[0], 520); get_data_file(cli_b[1], 520, L"todo.md"); get_data_file(cli_b[2], 520, L"config.ini");
        out_w(L"data:   "); out_w(cli_b[0]); out_w(L"\ntodo:   "); out_w(cli_b[1]); out_w(L"\nconfig: "); out_w(cli_b[2]); out_w(L"\n"); return 0;
    }
    if (wicmp(cmd, L"mem") == 0) {
        HWND h = FindWindowW(L"JotPillPillWnd", NULL);
        if (!h) { out_w(L"JotPill GUI is not currently running.\n"); return 0; }
        DWORD pid = 0; GetWindowThreadProcessId(h, &pid); SIZE_T ws = 0, pws = 0, priv = 0;
        if (!query_proc_mem(pid, &ws, &pws, &priv)) { err_w(L"Error: unable to query memory.\n"); return 1; }
        HANDLE hp = OpenProcess(0x1000, 0, pid);
        DWORD gdi = hp ? GetGuiResources(hp, 0) : 0, usr = hp ? GetGuiResources(hp, 1) : 0; if (hp) CloseHandle(hp);
        WCHAR *b = cli_b[0]; wcpy(b, 520, L"JotPill GUI (PID "); wcat_i(b, 520, pid);
        wcat(b, 520, L")\n  Private WS:     "); wcat_f(b, 520, (double)pws / 1048576.0, 2); wcat(b, 520, L" MB ("); wcat_i(b, 520, (int64_t)(pws / 1024));
        wcat(b, 520, L" KB)\n  Total WS:       "); wcat_f(b, 520, (double)ws / 1048576.0, 2); wcat(b, 520, L" MB ("); wcat_i(b, 520, (int64_t)(ws / 1024));
        wcat(b, 520, L" KB)\n  Private Commit: "); wcat_f(b, 520, (double)priv / 1048576.0, 2); wcat(b, 520, L" MB ("); wcat_i(b, 520, (int64_t)(priv / 1024));
        wcat(b, 520, L" KB)\n  GDI / USER:     "); wcat_i(b, 520, gdi); wcat(b, 520, L" GDI handles \u00B7 "); wcat_i(b, 520, usr); wcat(b, 520, L" USER handles\n");
        out_w(b); return 0;
    }
    if (wicmp(cmd, L"shortcut") == 0) {
        BOOL rm = (a + 1 < argc && wicmp(argv[a + 1], L"--remove") == 0);
        BOOL ok = install_shortcuts_impl(cli_b[0], 520, cli_b[1], 520, rm);
        if (rm) { out_w(ok ? L"Removed JotPill shortcuts.\n" : L"No JotPill shortcuts found.\n"); return 0; }
        if (!ok) { err_w(L"Error: failed to create shortcuts.\n"); return 1; }
        out_w(L"Desktop:    "); out_w(cli_b[0]); out_w(L"\nStart Menu: "); out_w(cli_b[1]); out_w(L"\n"); return 0;
    }
    if (wicmp(cmd, L"autostart") == 0) {
        LPCWSTR act = (a + 1 < argc && wicmp(argv[a + 1], L"--plain") != 0) ? argv[a + 1] : L"status";
        if (wicmp(act, L"status") == 0) {
            if (autostart_query(cli_b[0], 520)) { out_w(L"Autostart: enabled ("); out_w(cli_b[0]); out_w(L")\n"); } else out_w(L"Autostart: disabled\n");
            return 0;
        }
        if (wicmp(act, L"on") == 0) { autostart_set(1); out_w(L"Autostart enabled.\n"); return 0; }
        if (wicmp(act, L"off") == 0) { autostart_set(0); out_w(L"Autostart disabled.\n"); return 0; }
        err_w(L"Error: use on | off | status.\n"); return 2;
    }
    if (wicmp(cmd, L"theme") == 0) {
        cfg_load(&g.cfg); LPCWSTR tn = NULL;
        for (int i = a + 1; i < argc; i++) if (wicmp(argv[i], L"--plain") != 0) { tn = argv[i]; break; }
        if (!tn) { for (int i = 0; i < 4; i++) { out_w(g.cfg.theme == i ? L"* " : L"  "); out_w(THEMES[i].name); out_w(L"  "); out_w(THEMES[i].label); out_w(L"\n"); } return 0; }
        int ti = find_theme(tn);
        if (ti < 0) { err_w(L"Error: unknown theme. Available: obsidian, frost, nord, rosepine\n"); return 2; }
        g.cfg.theme = ti; cfg_save(&g.cfg); notify_gui();
        out_w(L"Theme set to "); out_w(THEMES[ti].label); out_w(L" ("); out_w(THEMES[ti].name); out_w(L")\n"); return 0;
    }
    if (wicmp(cmd, L"add") == 0) {
        WCHAR raw[224]; raw[0] = 0;
        for (int i = a + 1; i < argc; i++) if (wicmp(argv[i], L"--plain") != 0) { if (raw[0]) wcat(raw, 224, L" "); wcat(raw, 224, argv[i]); }
        if (!raw[0]) { err_w(L"Error: task text cannot be empty.\n"); return 2; }
        tl_load(&g.tl); Task *t = tl_push(&g.tl, raw, 0); tl_save(&g.tl); notify_gui();
        WCHAR o[288]; wcpy(o, 288, L"Added #"); wcat_i(o, 288, g.tl.count); wcat(o, 288, L": [ ] "); wcat(o, 288, t ? t->raw : raw); wcat(o, 288, L"\n");
        out_w(o); tl_free(&g.tl); return 0;
    }
    if (wicmp(cmd, L"ls") == 0 || wicmp(cmd, L"list") == 0) {
        int mode = 0; LPCWSTR tag = NULL;
        for (int i = a + 1; i < argc; i++) {
            if (wicmp(argv[i], L"--active") == 0) mode = 1;
            else if (wicmp(argv[i], L"--done") == 0) mode = 2;
            else if (wicmp(argv[i], L"--tag") == 0 && i + 1 < argc) { tag = argv[++i]; if (tag[0] == L'#') tag++; }
        }
        tl_load(&g.tl); int done = 0, shown = 0;
        for (int i = 0; i < g.tl.count; i++) if (g.tl.items[i].done) done++;
        for (int i = 0; i < g.tl.count; i++) {
            const Task *t = &g.tl.items[i];
            if ((mode == 1 && t->done) || (mode == 2 && !t->done)) continue;
            if (tag) { int m = 0; for (int k = 0; k < t->ntags; k++) if (wicmp(t->tags[k], tag) == 0) m = 1; if (!m) continue; }
            WCHAR o[384]; o[0] = 0; wcat_i(o, 384, i + 1); wcat(o, 384, t->done ? L" [x]" : L" [ ]");
            if (t->priority == 1) wcat(o, 384, L" !1"); else if (t->priority == 2) wcat(o, 384, L" !2");
            wcat(o, 384, L" "); wcat(o, 384, t->title);
            if (t->due[0]) { wcat(o, 384, L"  @"); wcat(o, 384, t->due); }
            for (int k = 0; k < t->ntags; k++) { wcat(o, 384, L"  #"); wcat(o, 384, t->tags[k]); }
            wcat(o, 384, L"\n"); out_w(o); shown++;
        }
        if (!shown) out_w(g.tl.count == 0 ? L"No tasks yet.\n" : L"No matching tasks.\n");
        else { WCHAR s[96]; wcpy(s, 96, L"\n"); wcat_i(s, 96, g.tl.count - done); wcat(s, 96, L" pending \u00B7 "); wcat_i(s, 96, done); wcat(s, 96, L" done \u00B7 "); wcat_i(s, 96, g.tl.count); wcat(s, 96, L" total\n"); out_w(s); }
        tl_free(&g.tl); return 0;
    }
    if (wicmp(cmd, L"done") == 0 || wicmp(cmd, L"undo") == 0 || wicmp(cmd, L"rm") == 0) {
        int ok = 0, idx = (a + 1 < argc) ? parse_int(argv[a + 1], &ok) : 0; tl_load(&g.tl);
        if (!ok || idx < 1 || idx > g.tl.count) { err_w(L"Error: task index out of range.\n"); tl_free(&g.tl); return 1; }
        WCHAR o[288];
        if (wicmp(cmd, L"rm") == 0) {
            wcpy(o, 288, L"Removed #"); wcat_i(o, 288, idx); wcat(o, 288, L": "); wcat(o, 288, g.tl.items[idx - 1].title); wcat(o, 288, L"\n");
            for (int i = idx - 1; i + 1 < g.tl.count; i++) g.tl.items[i] = g.tl.items[i + 1];
            g.tl.count--;
        } else {
            BOOL d = (wicmp(cmd, L"done") == 0); g.tl.items[idx - 1].done = (uint8_t)d;
            wcpy(o, 288, d ? L"Completed #" : L"Reopened #"); wcat_i(o, 288, idx); wcat(o, 288, L": "); wcat(o, 288, g.tl.items[idx - 1].title); wcat(o, 288, L"\n");
        }
        tl_save(&g.tl); notify_gui(); out_w(o); tl_free(&g.tl); return 0;
    }
    if (wicmp(cmd, L"clear") == 0) {
        tl_load(&g.tl); int k = 0; for (int i = 0; i < g.tl.count; i++) if (!g.tl.items[i].done) g.tl.items[k++] = g.tl.items[i];
        int rem = g.tl.count - k; g.tl.count = k; if (rem > 0) { tl_save(&g.tl); notify_gui(); }
        WCHAR o[64]; wcpy(o, 64, L"Cleared "); wcat_i(o, 64, rem); wcat(o, 64, L" completed task(s).\n");
        out_w(o); tl_free(&g.tl); return 0;
    }
    err_w(L"Error: unknown command. Run `jotpill --help`.\n"); return 2;
}
#endif

#ifdef JOTPILL_GUI_SUBSYSTEM
void WinMainCRTStartup(void) { ExitProcess((UINT)run_gui()); }
#else
void mainCRTStartup(void) {
    int argc = 0;
    LPWSTR *argv = CommandLineToArgvW(GetCommandLineW(), &argc);
    int rc = run_cli(argc, argv);
    if (argv) LocalFree(argv);
    ExitProcess((UINT)rc);
}
#endif
