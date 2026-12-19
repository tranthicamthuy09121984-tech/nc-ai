#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NguyezPet - thú cưng trên màn hình desktop (Python + tkinter, không cần cài thêm gì).

  nc -pet            gọi pet ra màn hình (chạy nền, terminal vẫn dùng tiếp được)
  nc -pet --friend   gọi thêm một người bạn
  nc -pet --bye      cho tất cả về nhà
  nc -pet --fg       chạy ngay trong terminal (để xem lỗi)

Rê chuột lại gần pet -> bên dưới hiện 3 nút: Chơi / Về / Thêm.
Bấm Chơi -> chọn 1 trong 5 trò: Code, Bịt mắt bắt dê, Đuổi bắt, Đoán đố, Đoán từ.
Kéo pet = có bàn tay nhấc lên, thả chuột = bàn tay thả ra.
Bấm Về = mây vây quanh pet rồi cả mây lẫn pet mờ dần và biến mất.

Câu đố cho trò "Đoán đố": file questions.json cùng thư mục (tạo bằng trang chon_cau_hoi.html),
hoặc sửa danh sách DEFAULT_QUESTIONS bên dưới. Câu hỏi trò "Code": sửa CODE_QUESTIONS.
Từ cho trò "Đoán từ": sửa danh sách WORDS.
"""
import json
import math
import os
import queue
import random
import re
import socket
import subprocess
import sys
import threading
import time
import traceback
import unicodedata
from builtins import *  # Linter fallback: các hàm built-in Python

try:
    import tkinter as tk
except ImportError:  # Linux tối giản
    print("Thiếu tkinter. Windows/macOS: cài Python từ python.org. Ubuntu/Debian: sudo apt install python3-tk")
    sys.exit(1)

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 47653                                   # cổng nội bộ để `nc -pet --friend` nói chuyện với pet đang chạy
LOG = os.path.join(os.path.expanduser("~"), ".nguyezpet.log")
TRANS = "#010203"                              # màu này sẽ trong suốt
W, H = 200, 200                                # cửa sổ của mỗi pet
SPR_X, SPR_Y, SPR = 50, 56, 100                # vị trí và cỡ hình pet trong cửa sổ
BTN = [("play", "Chơi", "#f2739f"), ("bye", "Về", "#598cf2"), ("add", "Thêm", "#33b39e")]
BTN_W, BTN_H, BTN_GAP, BTN_Y = 56, 24, 6, 164
FONT = "Segoe UI"
LEAVE_FRAMES = 56                              # ~1,8 giây: mây vây quanh (45% đầu) rồi mờ dần (55% sau)
CLOUD_PART = 0.45

USAGE = """NguyezPet - thú cưng trên desktop
  nc -pet            gọi pet ra màn hình
  nc -pet --friend   gọi thêm một người bạn
  nc -pet --bye      cho tất cả về nhà
  nc -pet --fg       chạy ngay trong terminal (xem lỗi)
Rê chuột lại gần pet để hiện 3 nút: Chơi / Về / Thêm."""

# Danh sách trò chơi trong menu "Chơi": (khoá, tên, mô tả, màu nút)
MODES = [
    ("code", "Code", "Đố kiến thức lập trình", "#598cf2"),
    ("goat", "Bịt mắt bắt dê", "Nghe tiếng dê kêu rồi đi bắt nó", "#f2739f"),
    ("chase", "Đuổi bắt", "Pet chạy trốn, chạm chuột để bắt", "#f2a339"),
    ("riddle", "Đoán đố", "Giải các câu đố vui, câu đố mẹo", "#33b39e"),
    ("word", "Đoán từ", "Đoán từ bí ẩn từng chữ cái", "#a070e0"),
]

# ---------------------------------------------------------------- câu hỏi trò chơi
# Mỗi câu: "q" = câu hỏi, "a" = các đáp án chấp nhận được (không cần gõ dấu), "hint" = gợi ý (có thể bỏ).
# Trò "Đoán đố" (file questions.json sẽ thay thế bộ này nếu có)
DEFAULT_QUESTIONS = [
    {"q": "Cái gì đập không vỡ, xé không rách?", "a": ["mặt nước", "nước", "giọt nước"], "hint": "Bạn hay nhìn thấy nó ở ao, hồ"},
    {"q": "Cái gì của bạn nhưng người khác dùng nhiều hơn bạn?", "a": ["tên", "cái tên", "tên của bạn"]},
    {"q": "Tháng nào có 28 ngày?", "a": ["tất cả", "tất cả các tháng", "tháng nào cũng có"]},
    {"q": "Cái gì luôn đến nhưng không bao giờ tới?", "a": ["ngày mai", "mai"]},
    {"q": "Cái gì có cổ mà không có đầu?", "a": ["cái áo", "áo", "cái chai", "chai"]},
    {"q": "Cái gì có 4 chân nhưng không biết đi?", "a": ["cái bàn", "bàn", "cái ghế", "ghế", "cái giường", "giường"]},
    {"q": "Cái gì bạn nghe được nhưng không thấy, không sờ được?", "a": ["âm thanh", "tiếng", "giọng nói", "tiếng động"]},
    {"q": "Cái gì bạn càng lấy đi thì nó càng lớn?", "a": ["cái hố", "hố"]},
    {"q": "7 x 8 = ?", "a": ["56"]},
    {"q": "Hành tinh lớn nhất trong Hệ Mặt Trời là gì?", "a": ["sao mộc", "mộc tinh", "jupiter"]},
    {"q": "Hoàn thành câu: Có công mài sắt, có ngày nên ...", "a": ["kim"]},
]

# Trò "Code"
CODE_QUESTIONS = [
    {"q": "Ngôn ngữ nào dùng để tạo kiểu (màu sắc, bố cục) cho trang web?", "a": ["css", "là css"]},
    {"q": "Trong Python, hàm nào dùng để in ra màn hình?", "a": ["print", "print()"]},
    {"q": "Trong Python, hàm nào lấy độ dài của một danh sách?", "a": ["len", "len()"]},
    {"q": "Trong Python, print(2 ** 3) in ra số mấy?", "a": ["8"], "hint": "** là phép luỹ thừa"},
    {"q": "Trong Python, kết quả của 10 // 3 là bao nhiêu?", "a": ["3"], "hint": "// là chia lấy phần nguyên"},
    {"q": "Từ khoá nào dùng để khai báo một hàm trong Python?", "a": ["def"]},
    {"q": "Từ khoá nào dùng để lặp khi điều kiện còn đúng (Python)?", "a": ["while"]},
    {"q": "Thẻ HTML nào tạo liên kết (link)?", "a": ["a", "<a>", "thẻ a"], "hint": "Chỉ có 1 chữ cái"},
    {"q": "HTML là viết tắt của HyperText Markup ... ?", "a": ["language"]},
    {"q": "Trong JavaScript, từ khoá nào khai báo biến không gán lại được?", "a": ["const"]},
    {"q": "Lệnh git nào dùng để tải một kho mã nguồn về máy?", "a": ["git clone", "clone"]},
    {"q": "Trong Python, kiểu dữ liệu của số 3.14 là gì?", "a": ["float"]},
    {"q": "Ký hiệu nào bắt đầu chú thích một dòng trong Python?", "a": ["#", "dấu #", "dấu thăng"]},
    {"q": "Trong Python, 'ab' * 3 cho kết quả gì?", "a": ["ababab"]},
]

# Trò "Đoán từ": (từ, manh mối)
WORDS = [
    ("con mèo", "Con vật hay bắt chuột, kêu meo meo"),
    ("bàn phím", "Thiết bị có nhiều phím để gõ chữ"),
    ("python", "Tên ngôn ngữ lập trình có biểu tượng con rắn"),
    ("dưa hấu", "Quả to, vỏ xanh, ruột đỏ, ăn mùa hè rất mát"),
    ("cầu vồng", "Dải bảy màu xuất hiện sau cơn mưa"),
    ("máy tính", "Thiết bị dùng để học, làm việc và chơi game"),
    ("con dê", "Con vật có râu, kêu be he"),
    ("mặt trăng", "Vệ tinh tự nhiên của Trái Đất"),
    ("hoa hướng dương", "Loài hoa luôn quay về phía mặt trời"),
    ("trường học", "Nơi có thầy cô và bạn bè"),
    ("chuột máy tính", "Dùng tay di chuyển để trỏ trên màn hình"),
    ("lập trình", "Việc viết code để ra lệnh cho máy tính"),
]

PRAISE = ["Giỏi quá!", "Chuẩn luôn!", "Đúng rồi, siêu thật!", "Bạn thông minh ghê!"]
PET_LINES = ["Gõ nc -pet là có mình!", "Kéo mình đi chơi nè!", "Bấm Chơi để chọn trò nhé!",
             "</> hello world!", "Hôm nay bạn code chưa?", "Mình đang đi dạo nè."]
FRIEND_LINES = ["Chơi cùng mình đi!", "Hôm nay vui ghê!", "Bấm Chơi để chọn trò nè!", "Mình đói rồi...", "Code xong chưa?"]
FRIENDS = [
    {"name": "Bông", "kind": "bunny", "body": "#fff0f5", "edge": "#e0a1b9", "belly": "#ffe1ec"},
    {"name": "Mít", "kind": "bear", "body": "#f4c26b", "edge": "#b9822c", "belly": "#ffe5b0"},
    {"name": "Vịt Cam", "kind": "duck", "body": "#ffd84d", "edge": "#c99a10", "belly": "#fff3b0"},
    {"name": "Ếch Xanh", "kind": "frog", "body": "#8fe388", "edge": "#4aa845", "belly": "#d8ffd3"},
    {"name": "Mèo Mun", "kind": "cat", "body": "#8f8aa8", "edge": "#4d4766", "belly": "#b8b2d1"},
]


def bmp(s):
    """Tk cũ không vẽ được ký tự ngoài BMP (emoji...) nên bỏ đi cho khỏi lỗi."""
    return "".join(ch for ch in str(s) if ord(ch) <= 0xFFFF)


def plain(s):
    s = unicodedata.normalize("NFD", str(s).lower().replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def akey(s):
    """Chuẩn hoá để so đáp án: bỏ dấu, bỏ khoảng trắng và ký tự lạ. 'C#' -> 'csharp'."""
    s = plain(s).replace("+", "plus").replace("#", "sharp")
    return re.sub(r"[^a-z0-9]", "", s)


def out(s):
    try:
        print(s)
    except UnicodeEncodeError:
        print(plain(s).encode("ascii", "ignore").decode())


def load_questions():
    path = os.path.join(HERE, "questions.json")
    try:
        with open(path, encoding="utf-8-sig") as f:
            data = json.load(f)
        items = []
        for it in data:
            q = str(it.get("q", "")).strip()
            a = it.get("a", [])
            a = [a] if isinstance(a, str) else a
            a = [str(x) for x in a if akey(x)]
            if q and a:
                items.append({"q": q, "a": a, "hint": str(it.get("hint", "")).strip()})
        if items:
            return items, path
    except FileNotFoundError:
        pass
    except Exception as e:  # file hỏng: dùng bộ câu hỏi mặc định
        print("Không đọc được questions.json:", e)
    return [dict(x) for x in DEFAULT_QUESTIONS], None


def riddle_bank():
    return load_questions()[0]


def code_bank():
    return [dict(x) for x in CODE_QUESTIONS]


def hint_for(item):
    if item.get("hint"):
        return item["hint"]
    letters = [c for c in item["a"][0] if c.isalnum()]
    return "Đáp án có %d ký tự, bắt đầu bằng '%s'" % (len(letters), letters[0].upper() if letters else "?")


class Quiz:
    """Luật chơi (không dính giao diện): 10 câu, mỗi câu được thử 2 lần."""
    TRIES = 2

    def __init__(self, bank, n=10):
        self.items = random.sample(bank, min(n, len(bank)))
        self.i, self.score, self.tries, self.hinted, self.gain = 0, 0, 0, False, 0

    @property
    def current(self):
        return self.items[self.i] if self.i < len(self.items) else None

    @property
    def done(self):
        return self.i >= len(self.items)

    def submit(self, text):
        """Trả về 'ok' (đúng), 'again' (sai, còn lượt) hoặc 'fail' (sai, hết lượt)."""
        k = akey(text)
        if k and k in {akey(x) for x in self.current["a"]}:
            self.gain = 10 if (self.tries == 0 and not self.hinted) else 5
            self.score += self.gain
            return "ok"
        self.tries += 1
        return "fail" if self.tries >= self.TRIES else "again"

    def next(self):
        self.i += 1
        self.tries, self.hinted = 0, False


# ---------------------------------------------------------------- tiện ích giao diện
def work_area(root):
    """Vùng màn hình không tính thanh taskbar (x0, y0, x1, y1)."""
    if sys.platform.startswith("win"):
        try:
            import ctypes
            from ctypes import wintypes
            r = wintypes.RECT()
            if ctypes.windll.user32.SystemParametersInfoW(48, 0, ctypes.byref(r), 0):
                return r.left, r.top, r.right, r.bottom
        except Exception:
            pass
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight() - 48


def make_transparent(win):
    """Trả về màu nền canvas. Windows: màu TRANS trong suốt và chuột xuyên qua được."""
    try:
        win.attributes("-transparentcolor", TRANS)
        return TRANS
    except tk.TclError:
        pass
    if sys.platform == "darwin":
        try:
            win.attributes("-transparent", True)
            return "systemTransparent"
        except tk.TclError:
            pass
    return TRANS  # Linux không có compositor: sẽ thấy nền tối quanh pet


def lighten(color, k=0.28):
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(int(v + (255 - v) * k) for v in (r, g, b))


def mix(c1, c2, k):
    """Pha màu c1 -> c2 theo tỉ lệ k (0..1)."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(x + (y - x) * k) for x, y in zip(a, b))


def rr(cv, x1, y1, x2, y2, r, **kw):
    """Hình chữ nhật bo góc."""
    p = [x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y1 + r, x2, y2 - r, x2, y2 - r, x2, y2,
         x2 - r, y2, x2 - r, y2, x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1]
    kw.setdefault("tags", "dyn")
    return cv.create_polygon(p, smooth=True, **kw)


# ---------------------------------------------------------------- pet
class Pet:
    def __init__(self, app, spec, x, y):
        self.app, self.spec = app, spec
        self.main = spec is None
        self.name = "NguyezPet" if self.main else spec["name"]
        self.win = tk.Toplevel(app.root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        bg = make_transparent(self.win)
        self.win.configure(bg=bg)
        self.cv = tk.Canvas(self.win, width=W, height=H, bg=bg, highlightthickness=0, bd=0)
        self.cv.pack()
        self.x, self.y = float(x), float(y)
        self.dir = random.choice((-1, 1))
        self.state, self.timer, self.phase, self.moving = "idle", random.randint(20, 60), 0.0, False
        self.say_text, self.say_until = "", 0.0
        self.show_bar, self.bar_until, self.hover = False, 0.0, None
        self.dragging, self.drag_dx, self.drag_dy = False, 0.0, 0.0
        self.hand_open, self.squash, self.pop = 0, 0.0, 0.05
        self.busy, self.leaving, self.alive, self._geo = False, 0, True, None
        self.leave_t, self._alpha, self.chase = 0.0, 1.0, None
        self.cv.bind("<ButtonPress-1>", self.on_press)
        self.cv.bind("<B1-Motion>", self.on_drag)
        self.cv.bind("<ButtonRelease-1>", self.on_release)
        self.place()

    # ---- vị trí / lời thoại
    def place(self):
        g = "%dx%d+%d+%d" % (W, H, int(self.x), int(self.y))
        if g != self._geo:
            self._geo = g
            self.win.geometry(g)

    def say(self, text, secs=2.6):
        self.say_text, self.say_until = bmp(text), time.time() + secs

    def set_alpha(self, a):
        a = min(1.0, max(0.02, a))
        if abs(a - self._alpha) > 0.01:
            self._alpha = a
            try:
                self.win.attributes("-alpha", a)
            except tk.TclError:
                pass

    def leave(self):
        """Biến mất: mây vây quanh, rồi mây và pet cùng mờ dần."""
        if not self.leaving:
            if self.chase:
                self.chase.close()
            self.leaving = LEAVE_FRAMES
            self.say("Tạm biệt nha!", 1.4)

    def destroy(self):
        if not self.alive:
            return
        self.alive = False
        if self.chase:
            self.chase.close()
        try:
            self.win.destroy()
        except tk.TclError:
            pass
        self.app.removed(self)

    # ---- chuột
    def tags_at(self, x, y):
        found = set()
        for it in self.cv.find_overlapping(x, y, x, y):
            found.update(self.cv.gettags(it))
        return found

    def on_press(self, e):
        tags = self.tags_at(e.x, e.y)
        for key, _, _ in BTN:
            if "btn_" + key in tags and self.show_bar:
                self.app.button(self, key)
                return
        if "pet" in tags and not self.leaving and not self.chase:
            self.dragging = True
            self.drag_dx, self.drag_dy = e.x_root - self.x, e.y_root - self.y
            self.hand_open, self.show_bar, self.say_until = 0, False, 0.0

    def on_drag(self, e):
        if not self.dragging:
            return
        minx, miny, maxx, maxy = self.app.bounds()
        self.x = min(max(e.x_root - self.drag_dx, minx), maxx)
        self.y = min(max(e.y_root - self.drag_dy, miny), maxy)
        self.place()

    def on_release(self, e):
        if not self.dragging:
            return
        self.dragging = False
        self.hand_open, self.squash = 14, 0.3        # bàn tay xoè ra rồi bay đi
        self.state, self.timer = "idle", 40
        self.say(random.choice(["Hì hì, thả tay rồi!", "Wee!", "Đáp xuống nè!"]), 1.6)

    # ---- mỗi khung hình
    def update(self, now):
        if not self.alive:
            return
        px, py = self.win.winfo_pointerxy()
        lx, ly = px - self.x, py - self.y
        chasing = self.chase is not None and not self.leaving
        near = SPR_X - 40 <= lx <= SPR_X + SPR + 40 and SPR_Y - 40 <= ly <= H + 10
        if self.dragging or self.leaving or chasing:
            self.show_bar = False
        elif near:
            self.show_bar, self.bar_until = True, now + 0.8
        elif now > self.bar_until:
            self.show_bar = False
        self.hover = None
        if self.show_bar:
            x0 = (W - (3 * BTN_W + 2 * BTN_GAP)) // 2
            for i, (key, _, _) in enumerate(BTN):
                bx = x0 + i * (BTN_W + BTN_GAP)
                if bx <= lx <= bx + BTN_W and BTN_Y <= ly <= BTN_Y + BTN_H:
                    self.hover = key

        self.squash = max(0.0, self.squash - 0.03)
        if self.hand_open > 0:
            self.hand_open -= 1
        if self.leaving:
            self.leaving -= 1
            t = 1.0 - self.leaving / float(LEAVE_FRAMES)
            fade = max(0.0, (t - CLOUD_PART) / (1.0 - CLOUD_PART))
            self.leave_t = t
            self.pop = 1.0 - 0.45 * fade            # pet nhỏ dần + mờ dần cùng với mây
            self.set_alpha(1.0 - fade)
            if self.leaving <= 0:
                self.destroy()
                return
        elif self.pop < 1.0:
            self.pop = min(1.0, self.pop + 0.1)

        paused = self.show_bar or self.dragging or self.busy or self.leaving or chasing
        self.moving = self.state == "walk" and not paused
        if chasing:
            self.moving = self.chase.step(now, px, py)
        if not paused:
            self.timer -= 1
            if self.state == "walk":
                minx, miny, maxx, maxy = self.app.bounds()
                self.x += self.dir * 1.8
                self.phase += 0.4
                if self.x < minx:
                    self.x, self.dir = minx, 1
                elif self.x > maxx:
                    self.x, self.dir = maxx, -1
            if self.timer <= 0:
                if self.state == "walk":
                    self.state, self.timer = "idle", random.randint(45, 140)
                else:
                    self.state = "walk" if random.random() < 0.7 else "idle"
                    if self.state == "walk":
                        self.dir = random.choice((-1, 1))
                    self.timer = random.randint(70, 220)
            if random.random() < 0.0035:
                self.say(random.choice(PET_LINES if self.main else FRIEND_LINES))
        self.place()
        self.draw(now)

    # ---- vẽ
    def draw(self, now):
        cv = self.cv
        cv.delete("dyn")
        pop = max(self.pop, 0.05)
        sway = math.sin(now * 6) * 3 if self.dragging else 0
        hop = abs(math.sin(self.phase)) * 4 if self.moving else 0
        sx, sy = pop * (1 + 0.4 * self.squash), pop * (1 - 0.45 * self.squash)
        fx = self.dir
        cx = SPR_X + SPR / 2 + sway
        by = SPR_Y + SPR - hop + (6 if self.dragging else 0)
        tg = ("dyn", "pet")

        def P(x, y):
            return cx + fx * sx * (x - 50), by - sy * (100 - y)

        def pts(*xy):
            r = []
            for i in range(0, len(xy), 2):
                r.extend(P(xy[i], xy[i + 1]))
            return r

        def oval(x1, y1, x2, y2, **k):
            a, b = P(x1, y1), P(x2, y2)
            return cv.create_oval(a[0], a[1], b[0], b[1], tags=tg, **k)

        def rrect(x1, y1, x2, y2, r, **k):
            p = [x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y1 + r, x2, y2 - r, x2, y2 - r,
                 x2, y2, x2 - r, y2, x2 - r, y2, x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r,
                 x1, y1 + r, x1, y1]
            return cv.create_polygon(pts(*p), smooth=True, tags=tg, **k)

        def poly(*xy, **k):
            return cv.create_polygon(pts(*xy), tags=tg, **k)

        def line(*xy, **k):
            return cv.create_line(pts(*xy), tags=tg, **k)

        blink = (now * 1000) % 3800 > 3650
        ll = 4 * max(0.0, math.sin(self.phase)) if self.moving else 0
        lr = 4 * max(0.0, -math.sin(self.phase)) if self.moving else 0
        if self.main:
            line(50, 16, 56, 5, 63, 8, smooth=True, width=3, fill="#2b2f4a")
            oval(58, 3, 69, 14, fill="#ffd54a", outline="#c99a10", width=2)
            oval(23, 83 - ll, 49, 97 - ll, fill="#2fb98a", outline="#1f8f6c", width=2)
            oval(51, 83 - lr, 77, 97 - lr, fill="#2fb98a", outline="#1f8f6c", width=2)
            oval(2, 46, 17, 68, fill="#34c595", outline="#1f8f6c", width=2)
            oval(83, 46, 98, 68, fill="#34c595", outline="#1f8f6c", width=2)
            rrect(14, 14, 86, 86, 30, fill="#5fe0b0", outline="#1f8f6c", width=2)
            oval(22, 18, 44, 30, fill="#9cf7d2", outline="")
            rrect(23, 26, 77, 64, 15, fill="#10182b", outline="#38ffb5", width=1)
            y1, y2, rad = (42, 44, 1) if blink else (36, 49, 3)
            rrect(35, y1, 44, y2, rad, fill="#7dffd1", outline="")
            rrect(56, y1, 65, y2, rad, fill="#7dffd1", outline="")
            oval(27, 52, 37, 58, fill="#ff8fb1", outline="")
            oval(63, 52, 73, 58, fill="#ff8fb1", outline="")
            line(44, 55, 50, 61, 56, 55, smooth=True, width=3, fill="#7dffd1")
            tx, ty = P(50, 77)
            cv.create_text(tx, ty, text="</>", font=("Consolas", max(6, int(8 * pop)), "bold"), fill="#176f53", tags=tg)
        else:
            s, k = self.spec, self.spec["kind"]
            kw = {"fill": s["body"], "outline": s["edge"], "width": 2}
            if k == "bunny":
                oval(26, 0, 42, 42, **kw)
                oval(58, 0, 74, 42, **kw)
                oval(31, 6, 37, 32, fill="#ffb6c8", outline="")
                oval(63, 6, 69, 32, fill="#ffb6c8", outline="")
                oval(3, 66, 20, 83, fill="#ffffff", outline=s["edge"], width=2)
            elif k == "bear":
                oval(13, 23, 35, 45, **kw)
                oval(65, 23, 87, 45, **kw)
                oval(19, 29, 29, 39, fill="#e9a35a", outline="")
                oval(71, 29, 81, 39, fill="#e9a35a", outline="")
            elif k == "cat":
                poly(19, 42, 24, 10, 47, 29, **kw)
                poly(81, 42, 76, 10, 53, 29, **kw)
                poly(24, 36, 26, 19, 38, 30, fill="#ffb6c8", outline="")
                poly(76, 36, 74, 19, 62, 30, fill="#ffb6c8", outline="")
                line(15, 82, 2, 74, 6, 56, smooth=True, width=7, fill=s["edge"])
                line(15, 82, 2, 74, 6, 56, smooth=True, width=4, fill=s["body"])
            elif k == "frog":
                oval(19, 20, 43, 44, **kw)
                oval(57, 20, 81, 44, **kw)
            elif k == "duck":
                poly(16, 70, 4, 66, 6, 54, 20, 64, **kw)
            oval(25, 86 - ll, 47, 98 - ll, **kw)
            oval(53, 86 - lr, 75, 98 - lr, **kw)
            oval(13, 28, 87, 92, **kw)
            oval(30, 64, 70, 90, fill=s["belly"], outline="")
            oval(24, 63, 34, 69, fill="#ff9db8", outline="")
            oval(66, 63, 76, 69, fill="#ff9db8", outline="")
            if k == "frog":
                oval(23, 24, 39, 40, fill="white", outline="")
                oval(61, 24, 77, 40, fill="white", outline="")
                oval(29, 28, 37, 38, fill="#231a33", outline="")
                oval(63, 28, 71, 38, fill="#231a33", outline="")
                line(36, 66, 50, 77, 64, 66, smooth=True, width=2, fill="#2f6a2b")
            else:
                y1, y2 = (55, 58) if blink else (51, 61)
                oval(33, y1, 43, y2, fill="#231a33", outline="")
                oval(57, y1, 67, y2, fill="#231a33", outline="")
                if k == "duck":
                    oval(37, 60, 63, 74, fill="#ff9a2e", outline="#c76a00", width=2)
                    line(45, 30, 49, 14, 55, 28, smooth=True, width=3, fill=s["edge"])
                else:
                    line(45, 68, 50, 73, 55, 68, smooth=True, width=2, fill="#3a2a44")
                if k == "cat":
                    line(22, 64, 8, 61, width=2, fill="#e8e4f5")
                    line(78, 64, 92, 61, width=2, fill="#e8e4f5")

        top = by - sy * SPR
        if self.leaving:
            self.draw_clouds(now)
        if self.say_text and now < self.say_until and not self.dragging:
            self.draw_bubble(top)
        if self.dragging or self.hand_open > 0:
            self.draw_hand(cx, top + 8)
        if self.show_bar and not self.leaving:
            self.draw_bar()

    def draw_clouds(self, now):
        """Những cụm mây nở ra vây quanh pet; sau đó thu nhỏ dần (cùng lúc cả cửa sổ mờ đi)."""
        t = self.leave_t
        grow = min(1.0, t / CLOUD_PART)
        grow = 1 - (1 - grow) ** 2                      # nở nhanh rồi chậm lại
        fade = max(0.0, (t - CLOUD_PART) / (1.0 - CLOUD_PART))
        cx, cy = W / 2, SPR_Y + SPR / 2 + 2
        bumps = []
        for n, rad, size, spin in ((10, 56, 17, 0.9), (7, 36, 13, -1.3)):
            for i in range(n):
                a = 2 * math.pi * i / n + spin * now
                r = rad * (0.2 + 0.8 * grow)
                s = (size + 5 * math.sin(i * 2.3)) * grow * (1 - 0.45 * fade)
                if s < 1:
                    continue
                x, y = cx + math.cos(a) * r, cy + math.sin(a) * r * 0.9
                for ox, oy, k in ((0, 0, 1.0), (-0.75, 0.25, 0.7), (0.75, 0.25, 0.7), (0, -0.55, 0.75)):
                    bumps.append((x + ox * s, y + oy * s, s * k))
        for x, y, r in bumps:                           # lượt 1: viền
            self.cv.create_oval(x - r - 2, y - r - 2, x + r + 2, y + r + 2, fill="#c9d6f2", outline="", tags="dyn")
        for x, y, r in bumps:                           # lượt 2: ruột trắng
            self.cv.create_oval(x - r, y - r, x + r, y + r, fill="#ffffff", outline="", tags="dyn")

    def draw_bubble(self, top):
        cv = self.cv
        t = cv.create_text(W / 2, max(30, top - 12), text=self.say_text, width=170, anchor="s",
                           font=(FONT, 9, "bold"), fill="#1d1740", tags="dyn")
        b = cv.bbox(t)
        if not b:
            return
        box = rr(cv, b[0] - 9, b[1] - 5, b[2] + 9, b[3] + 5, 10, fill="white", outline="")
        tail = cv.create_polygon(W / 2 - 6, b[3] + 5, W / 2 + 6, b[3] + 5, W / 2, b[3] + 12,
                                 fill="white", outline="", tags="dyn")
        cv.tag_lower(tail, t)
        cv.tag_lower(box, t)

    def draw_hand(self, cx, top):
        """Bàn tay nhấc pet: nắm lại khi đang kéo, xoè ra rồi bay lên khi thả."""
        cv = self.cv
        opened = self.hand_open > 0 and not self.dragging
        t = top - ((14 - self.hand_open) * 3 if opened else 0)
        edge = "#8d9bbd"
        rr(cv, cx - 17, t - 40, cx + 17, t - 22, 7, fill="#9aa8d6", outline=edge, width=2)
        for i in range(4):
            bx = cx - 15 + i * 10
            tx = bx + ((i - 1.5) * 7 if opened else 0)
            ty = t + (22 if opened else 16)
            cv.create_line(bx, t - 4, tx, ty, width=11, fill=edge, capstyle="round", tags="dyn")
            cv.create_line(bx, t - 4, tx, ty, width=7, fill="white", capstyle="round", tags="dyn")
        rr(cv, cx - 21, t - 28, cx + 21, t, 14, fill="white", outline=edge, width=2)
        cv.create_oval(cx - 31, t - 22, cx - 18, t - 4, fill="white", outline=edge, width=2, tags="dyn")

    def draw_bar(self):
        cv = self.cv
        x0 = (W - (3 * BTN_W + 2 * BTN_GAP)) // 2
        for i, (key, label, color) in enumerate(BTN):
            x = x0 + i * (BTN_W + BTN_GAP)
            hot = self.hover == key
            tg = ("dyn", "btn_" + key)
            rr(cv, x, BTN_Y, x + BTN_W, BTN_Y + BTN_H, 9, fill=lighten(color) if hot else color,
               outline="white" if hot else "", width=2, tags=tg)
            cv.create_text(x + BTN_W / 2, BTN_Y + BTN_H / 2, text=label, fill="white",
                           font=(FONT, 9, "bold"), tags=tg)


# ---------------------------------------------------------------- trò Đuổi bắt (chạy ngay trên desktop)
class Chase:
    """Pet chạy trốn con trỏ chuột trên cả màn hình. Chạm chuột vào pet trong 25 giây là thắng."""
    DURATION, GRACE = 25.0, 1.0

    def __init__(self, app, pet):
        self.app, self.pet = app, pet
        self.t0, self.cool, self.last = time.time(), 0.0, None
        pet.chase = self
        pet.state, pet.timer = "idle", 60
        pet.say("Đuổi bắt nhé! Chạm chuột vào mình đi!", 2.2)

    def lift(self):
        pass

    def close(self):
        if self.pet.chase is self:
            self.pet.chase = None
        if self.app.game is self:
            self.app.game = None

    def finish(self, won, left):
        pet = self.pet
        self.close()
        pet.state, pet.timer, pet.squash = "idle", 60, 0.3
        if won:
            pet.say("Bắt được mình rồi! Giỏi quá, còn %d giây!" % max(0, int(left)), 3.5)
            self.app.cheer("Hoan hô!", pet)
        else:
            pet.say("Hết giờ! Mình thắng nha, hì hì!", 3.5)

    def teleport(self, now, px, py):
        pet = self.pet
        minx, miny, maxx, maxy = self.app.bounds()
        x = y = 0.0
        for _ in range(12):
            x, y = random.uniform(minx, maxx), random.uniform(miny, maxy)
            if math.hypot(x + SPR_X + SPR / 2 - px, y + SPR_Y + SPR / 2 - py) > 380:
                break
        pet.x, pet.y, pet.squash = x, y, 0.4
        self.cool = now + 1.5
        pet.say(random.choice(["Hì hì, né!", "Không bắt được đâu!", "Tút tút!"]), 1.0)

    def step(self, now, px, py):
        """Gọi mỗi khung hình. Trả về True nếu pet đang chạy."""
        pet = self.pet
        cx, cy = pet.x + SPR_X + SPR / 2, pet.y + SPR_Y + SPR / 2
        dx, dy = cx - px, cy - py
        d = math.hypot(dx, dy) or 1.0
        el = now - self.t0
        left = self.DURATION - el
        if el > self.GRACE and d < 38:
            self.finish(True, left)
            return False
        if left <= 0:
            self.finish(False, 0)
            return False
        sec = int(left) + 1
        if el > 2.4 and sec != self.last:
            self.last = sec
            pet.say("Còn %d giây" % sec, 1.2)
        if d >= 260:
            return False
        sp = 3.0 + (260 - d) / 260.0 * 8.0               # càng gần chạy càng nhanh
        ux, uy = dx / d, dy / d
        minx, miny, maxx, maxy = self.app.bounds()
        nx, ny = pet.x + ux * sp, pet.y + uy * sp
        cornered = nx < minx or nx > maxx or ny < miny or ny > maxy
        pet.x, pet.y = min(max(nx, minx), maxx), min(max(ny, miny), maxy)
        pet.phase += 0.6
        if abs(ux) > 0.25:
            pet.dir = 1 if ux > 0 else -1
        if cornered and d < 130 and now >= self.cool:    # bị dồn vào góc: dịch chuyển đi chỗ khác
            self.teleport(now, px, py)
        return True


# ---------------------------------------------------------------- cửa sổ trò chơi
class GameWin(tk.Toplevel):
    """Khung chung cho các cửa sổ: menu, đố vui, đoán từ, bắt dê."""
    BG, FG, GOLD, MUTED = "#1a1546", "#f4f4ff", "#ffd54a", "#a9a3d8"
    GREEN, RED = "#5fe39a", "#ff7a8a"

    def __init__(self, app, pet, title):
        super().__init__(app.root)
        self.app, self.pet = app, pet
        self.alive, self.locked, self.finished = True, False, False
        pet.busy = True
        self.title(title)
        self.configure(bg=self.BG, padx=20, pady=16)
        self.attributes("-topmost", True)
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.close())

    def button(self, parent, text, cmd, color):
        b = tk.Button(parent, text=text, command=cmd, bg=color, fg="white", activebackground=lighten(color),
                      activeforeground="white", relief="flat", bd=0, padx=12, pady=6, cursor="hand2",
                      font=(FONT, 10, "bold"))
        b.pack(side="left", padx=(0, 8))
        return b

    def place_near(self, focus=None):
        self.update_idletasks()
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        px, py = self.pet.x + SPR_X, self.pet.y + SPR_Y
        x = px - w - 24 if px > sw / 2 else px + SPR + 24
        y = py + SPR - h
        self.geometry("+%d+%d" % (max(0, min(x, sw - w)), max(0, min(y, sh - h - 60))))
        (focus or self).focus_force()

    def flash(self, text, color):
        self.msg.config(text=bmp(text), fg=color)

    def advance(self, ms):
        self.locked = True
        self.after(ms, self._next)

    def _next(self):
        if not self.alive:
            return
        self.locked = False
        self.next_round()

    def next_round(self):
        pass

    def close(self):
        if not self.alive:
            return
        self.alive = False
        self.pet.busy = False
        if self.app.game is self:
            self.app.game = None
        self.destroy()


class Menu(GameWin):
    """Bảng chọn trò chơi hiện ra khi bấm nút Chơi."""

    def __init__(self, app, pet):
        super().__init__(app, pet, "Chọn trò chơi")
        tk.Label(self, text="Bạn muốn chơi trò nào?", bg=self.BG, fg=self.GOLD,
                 font=(FONT, 13, "bold")).pack(anchor="w")
        tk.Label(self, text="Bấm vào một trò để bắt đầu cùng " + pet.name, bg=self.BG, fg=self.MUTED,
                 font=(FONT, 10)).pack(anchor="w", pady=(2, 10))
        for key, name, desc, color in MODES:
            row = tk.Frame(self, bg=self.BG)
            row.pack(fill="x", pady=3)
            tk.Button(row, text=name, command=lambda k=key: self.pick(k), bg=color, fg="white",
                      activebackground=lighten(color), activeforeground="white", relief="flat", bd=0,
                      width=16, pady=7, cursor="hand2", font=(FONT, 11, "bold")).pack(side="left")
            tk.Label(row, text=desc, bg=self.BG, fg=self.FG, font=(FONT, 10), anchor="w").pack(side="left", padx=(12, 0))
        row = tk.Frame(self, bg=self.BG)
        row.pack(fill="x", pady=(12, 0))
        self.button(row, "Đóng", self.close, "#6b6794")
        self.place_near()

    def pick(self, mode):
        app, pet = self.app, self.pet
        self.close()
        app.start(mode, pet)


class Game(GameWin):
    """Đố vui gõ đáp án: dùng cho trò Code và Đoán đố."""

    def __init__(self, app, pet, name, loader):
        super().__init__(app, pet, "%s cùng %s" % (name, pet.name))
        self.name, self.loader = name, loader
        self.quiz = Quiz(loader())

        self.head = tk.Label(self, bg=self.BG, fg=self.GOLD, font=(FONT, 10, "bold"))
        self.head.pack(anchor="w")
        self.qlbl = tk.Label(self, bg=self.BG, fg=self.FG, font=(FONT, 14, "bold"), wraplength=380, justify="left")
        self.qlbl.pack(anchor="w", pady=(10, 4))
        self.hlbl = tk.Label(self, bg=self.BG, fg=self.MUTED, font=(FONT, 10, "italic"), wraplength=380, justify="left")
        self.hlbl.pack(anchor="w")
        self.entry = tk.Entry(self, font=(FONT, 13), bg="#0f0c29", fg="white", insertbackground="white",
                              relief="flat", width=34)
        self.entry.pack(fill="x", ipady=6, pady=(8, 6))
        self.entry.bind("<Return>", lambda e: self.submit())
        self.msg = tk.Label(self, bg=self.BG, fg=self.FG, font=(FONT, 11, "bold"), wraplength=380, justify="left")
        self.msg.pack(anchor="w", pady=(0, 8))
        row = tk.Frame(self, bg=self.BG)
        row.pack(fill="x")
        self.b_ok = self.button(row, "Trả lời", self.submit, "#f2739f")
        self.b_hint = self.button(row, "Gợi ý", self.hint, "#598cf2")
        self.b_skip = self.button(row, "Bỏ qua", self.skip, "#33b39e")
        self.button(row, "Đóng", self.close, "#6b6794")
        self.show()
        self.place_near(self.entry)

    def show(self):
        q = self.quiz
        if q.done:
            self.finish()
            return
        self.head.config(text="%s    -    Câu %d/%d    -    Điểm: %d" % (self.name, q.i + 1, len(q.items), q.score))
        self.qlbl.config(text=bmp(q.current["q"]))
        self.hlbl.config(text="")
        self.msg.config(text="")
        self.entry.delete(0, "end")
        self.entry.focus_set()

    def submit(self):
        if self.finished or self.locked or not self.alive:
            return
        text = self.entry.get().strip()
        if not text:
            return
        r, item = self.quiz.submit(text), self.quiz.current
        if r == "ok":
            self.flash("Đúng rồi! +%d điểm" % self.quiz.gain, self.GREEN)
            self.pet.say(random.choice(PRAISE), 2)
            self.app.cheer("Hoan hô!", self.pet)
            self.advance(1100)
        elif r == "again":
            self.flash("Chưa đúng, thử lại nhé (còn 1 lần)", self.RED)
            self.entry.select_range(0, "end")
            self.pet.say("Gần rồi, cố lên!", 1.8)
        else:
            self.flash("Tiếc quá! Đáp án: " + item["a"][0], self.RED)
            self.pet.say("Tiếc quá!", 2)
            self.advance(2200)

    def hint(self):
        if self.finished or self.locked or not self.alive:
            return
        self.quiz.hinted = True
        self.hlbl.config(text=bmp("Gợi ý: " + hint_for(self.quiz.current)))

    def skip(self):
        if self.finished or self.locked or not self.alive:
            return
        self.flash("Bỏ qua! Đáp án: " + self.quiz.current["a"][0], self.MUTED)
        self.advance(1700)

    def next_round(self):
        self.quiz.next()
        self.show()

    def finish(self):
        s, n = self.quiz.score, len(self.quiz.items) * 10
        self.finished = True
        if s >= n * 0.8:
            verdict = "Siêu đỉnh! Bạn là cao thủ rồi!"
        elif s >= n * 0.5:
            verdict = "Khá lắm! Chơi lại để phá kỷ lục nhé."
        else:
            verdict = "Cố lên, lần sau sẽ giỏi hơn!"
        self.head.config(text="Kết thúc!")
        self.qlbl.config(text="Bạn được %d / %d điểm.\n%s" % (s, n, verdict))
        self.hlbl.config(text="")
        self.msg.config(text="")
        self.entry.pack_forget()
        self.b_ok.config(text="Chơi lại", command=self.restart)
        self.b_hint.config(state="disabled")
        self.b_skip.config(state="disabled")
        self.pet.say(verdict, 3.5)

    def restart(self):
        self.quiz = Quiz(self.loader())
        self.finished = False
        self.entry.pack(fill="x", ipady=6, pady=(8, 6), before=self.msg)
        self.b_ok.config(text="Trả lời", command=self.submit)
        self.b_hint.config(state="normal")
        self.b_skip.config(state="normal")
        self.show()


class WordGame(GameWin):
    """Đoán từ (kiểu treo cổ): đoán từng chữ cái hoặc cả từ, tối đa 6 lần sai mỗi từ."""
    ROUNDS, MAX_WRONG = 5, 6

    def __init__(self, app, pet):
        super().__init__(app, pet, "Đoán từ cùng " + pet.name)
        self.items = random.sample(WORDS, min(self.ROUNDS, len(WORDS)))
        self.i, self.score = 0, 0
        self.word, self.letters, self.found, self.wrong, self.misses, self.hints = "", set(), set(), [], 0, 0

        self.head = tk.Label(self, bg=self.BG, fg=self.GOLD, font=(FONT, 10, "bold"))
        self.head.pack(anchor="w")
        self.clbl = tk.Label(self, bg=self.BG, fg=self.FG, font=(FONT, 12, "bold"), wraplength=400, justify="left")
        self.clbl.pack(anchor="w", pady=(10, 6))
        self.wlbl = tk.Label(self, bg=self.BG, fg=self.GREEN, font=("Consolas", 22, "bold"), wraplength=420,
                             justify="left")
        self.wlbl.pack(anchor="w", pady=(0, 4))
        self.ilbl = tk.Label(self, bg=self.BG, fg=self.MUTED, font=(FONT, 10), wraplength=400, justify="left")
        self.ilbl.pack(anchor="w")
        self.entry = tk.Entry(self, font=(FONT, 13), bg="#0f0c29", fg="white", insertbackground="white",
                              relief="flat", width=34)
        self.entry.pack(fill="x", ipady=6, pady=(8, 6))
        self.entry.bind("<Return>", lambda e: self.submit())
        self.msg = tk.Label(self, bg=self.BG, fg=self.FG, font=(FONT, 11, "bold"), wraplength=400, justify="left")
        self.msg.pack(anchor="w", pady=(0, 8))
        row = tk.Frame(self, bg=self.BG)
        row.pack(fill="x")
        self.b_ok = self.button(row, "Đoán", self.submit, "#f2739f")
        self.b_hint = self.button(row, "Mở 1 chữ", self.hint, "#598cf2")
        self.b_skip = self.button(row, "Bỏ qua", self.skip, "#33b39e")
        self.button(row, "Đóng", self.close, "#6b6794")
        self.new_round()
        self.place_near(self.entry)
        self.pet.say("Đoán từ mình nghĩ nhé!", 2)

    def new_round(self):
        if self.i >= len(self.items):
            self.finish()
            return
        self.word, clue = self.items[self.i]
        self.letters = {plain(c) for c in self.word if c != " "}
        self.found, self.wrong, self.misses, self.hints = set(), [], 0, 0
        self.clbl.config(text=bmp("Manh mối: " + clue))
        self.msg.config(text="")
        self.entry.delete(0, "end")
        self.entry.focus_set()
        self.refresh()

    def shown(self):
        tokens = []
        for ch in self.word:
            if ch == " ":
                tokens.append(" ")
            elif plain(ch) in self.found:
                tokens.append(ch.upper())
            else:
                tokens.append("_")
        return " ".join(tokens)

    def refresh(self):
        self.head.config(text="Đoán từ    -    Từ %d/%d    -    Điểm: %d" % (self.i + 1, len(self.items), self.score))
        self.wlbl.config(text=bmp(self.shown()))
        wrong = ", ".join(w.upper() for w in self.wrong) or "chưa có"
        self.ilbl.config(text="Chữ sai: %s    -    Còn %d lượt sai" % (wrong, self.MAX_WRONG - self.misses))

    def solved(self):
        return self.letters <= self.found

    def win(self):
        gain = max(2, 10 - 2 * self.misses - 3 * self.hints)
        self.score += gain
        self.found |= self.letters
        self.refresh()
        self.flash("Đúng rồi! Từ là: %s  (+%d điểm)" % (self.word.upper(), gain), self.GREEN)
        self.pet.say(random.choice(PRAISE), 2)
        self.app.cheer("Hoan hô!", self.pet)
        self.advance(1700)

    def lose(self, text, color, ms):
        self.found |= self.letters
        self.refresh()
        self.flash(text % self.word.upper(), color)
        self.advance(ms)

    def submit(self):
        if self.finished or self.locked or not self.alive:
            return
        text = self.entry.get().strip()
        self.entry.delete(0, "end")
        if not text:
            return
        g = plain(text)
        if len(g) == 1:                                   # đoán một chữ cái
            if not g.isalpha():
                self.flash("Hãy nhập một chữ cái hoặc cả từ nhé!", self.MUTED)
                return
            if g in self.found or g in self.wrong:
                self.flash("Chữ này đoán rồi nhé!", self.MUTED)
                return
            if g in self.letters:
                self.found.add(g)
                if self.solved():
                    self.win()
                    return
                self.refresh()
                self.flash("Có chữ %s!" % g.upper(), self.GREEN)
                self.pet.say("Trúng rồi!", 1.2)
                return
            self.wrong.append(g)
        else:                                             # đoán cả từ
            if akey(text) == akey(self.word):
                self.found |= self.letters
                self.win()
                return
            self.flash("Chưa đúng từ đó!", self.RED)
        self.misses += 1
        self.refresh()
        if self.misses >= self.MAX_WRONG:
            self.pet.say("Tiếc quá!", 2)
            self.lose("Hết lượt! Từ đó là: %s", self.RED, 2300)
        else:
            self.pet.say("Chưa đúng, thử lại!", 1.5)
            if len(g) == 1:
                self.flash("Không có chữ %s" % g.upper(), self.RED)

    def hint(self):
        if self.finished or self.locked or not self.alive:
            return
        rest = list(self.letters - self.found)
        if not rest:
            return
        self.found.add(random.choice(rest))
        self.hints += 1
        if self.solved():
            self.win()
        else:
            self.refresh()
            self.flash("Mình mở giúp bạn 1 chữ (-3 điểm)", self.MUTED)

    def skip(self):
        if self.finished or self.locked or not self.alive:
            return
        self.lose("Bỏ qua! Từ là: %s", self.MUTED, 1800)

    def next_round(self):
        self.i += 1
        self.new_round()

    def finish(self):
        s, n = self.score, len(self.items) * 10
        self.finished = True
        if s >= n * 0.8:
            verdict = "Siêu đỉnh! Vốn từ của bạn thật phong phú!"
        elif s >= n * 0.5:
            verdict = "Khá lắm! Chơi lại để phá kỷ lục nhé."
        else:
            verdict = "Cố lên, lần sau sẽ giỏi hơn!"
        self.head.config(text="Kết thúc!")
        self.clbl.config(text="Bạn được %d / %d điểm.\n%s" % (s, n, verdict))
        self.wlbl.config(text="")
        self.ilbl.config(text="")
        self.msg.config(text="")
        self.entry.pack_forget()
        self.b_ok.config(text="Chơi lại", command=self.restart)
        self.b_hint.config(state="disabled")
        self.b_skip.config(state="disabled")
        self.pet.say(verdict, 3.5)

    def restart(self):
        self.items = random.sample(WORDS, min(self.ROUNDS, len(WORDS)))
        self.i, self.score, self.finished = 0, 0, False
        self.entry.pack(fill="x", ipady=6, pady=(8, 6), before=self.msg)
        self.b_ok.config(text="Đoán", command=self.submit)
        self.b_hint.config(state="normal")
        self.b_skip.config(state="normal")
        self.new_round()


class GoatGame(GameWin):
    """Bịt mắt bắt dê: bạn bị bịt mắt (chỉ thấy vùng nhỏ quanh mình), rê chuột để đi
    và nghe tiếng dê kêu 'Be he' để biết nó ở đâu. Bắt được dê trong 40 giây là thắng."""
    AW, AH, TIME, CATCH = 480, 300, 40.0, 24
    ARENA_BG, SIGHT = "#0f0c29", 48

    def __init__(self, app, pet):
        super().__init__(app, pet, "Bịt mắt bắt dê")
        self.head = tk.Label(self, bg=self.BG, fg=self.GOLD, font=(FONT, 10, "bold"))
        self.head.pack(anchor="w")
        tk.Label(self, text="Bạn đang bị bịt mắt! Rê chuột để đi, nghe tiếng dê kêu rồi chạy tới bắt nó nhé.",
                 bg=self.BG, fg=self.MUTED, font=(FONT, 10), wraplength=self.AW, justify="left"
                 ).pack(anchor="w", pady=(4, 8))
        self.cv = tk.Canvas(self, width=self.AW, height=self.AH, bg=self.ARENA_BG, highlightthickness=2,
                            highlightbackground="#3a3380")
        self.cv.pack()
        self.msg = tk.Label(self, bg=self.BG, fg=self.FG, font=(FONT, 11, "bold"), wraplength=self.AW, justify="left")
        self.msg.pack(anchor="w", pady=(8, 6))
        row = tk.Frame(self, bg=self.BG)
        row.pack(fill="x")
        self.b_ok = self.button(row, "Chơi lại", self.start_round, "#f2739f")
        self.button(row, "Đóng", self.close, "#6b6794")
        self.state, self.bleat = "play", None
        self.start_round()
        self.place_near()
        self.tick()

    def start_round(self):
        self.px, self.py = self.AW * 0.2, self.AH * 0.5
        self.gx, self.gy = self.AW * 0.8, random.uniform(40, self.AH - 40)
        self.ang = random.uniform(0, 2 * math.pi)
        self.t0 = time.time()
        self.state, self.bleat = "play", None
        self.next_bleat = self.t0 + 0.6
        self.msg.config(text="")
        self.b_ok.config(state="disabled")
        self.pet.say("Mình là con dê, bắt mình đi!", 2.2)

    def end(self, won, left):
        self.state = "win" if won else "lose"
        self.b_ok.config(state="normal")
        if won:
            self.flash("Bắt được dê rồi! Còn %d giây. Giỏi quá!" % max(0, int(left)), self.GREEN)
            self.pet.say("Bạn bắt được mình rồi!", 3)
            self.app.cheer("Hoan hô!", self.pet)
        else:
            self.flash("Hết giờ! Con dê trốn mất rồi, thử lại nhé.", self.RED)
            self.pet.say("Be he he! Mình thắng!", 3)

    def tick(self):
        if not self.alive:
            return
        try:
            self.step()
            self.draw()
            self.after(33, self.tick)
        except tk.TclError:
            pass

    def step(self):
        now = time.time()
        if self.state != "play":
            return
        # bạn: đi về phía con trỏ chuột
        mx = self.cv.winfo_pointerx() - self.cv.winfo_rootx()
        my = self.cv.winfo_pointery() - self.cv.winfo_rooty()
        dx, dy = mx - self.px, my - self.py
        d = math.hypot(dx, dy)
        if d > 4:
            sp = min(3.4, d * 0.2)
            self.px += dx / d * sp
            self.py += dy / d * sp
        self.px = min(max(self.px, 12), self.AW - 12)
        self.py = min(max(self.py, 12), self.AH - 12)
        # dê: đi lang thang, gặp người ở gần thì né
        gdx, gdy = self.gx - self.px, self.gy - self.py
        gd = math.hypot(gdx, gdy)
        if gd < 90:
            self.ang = math.atan2(gdy, gdx) + random.uniform(-0.6, 0.6)
            sp = 2.6
        else:
            if random.random() < 0.03:
                self.ang += random.uniform(-1.0, 1.0)
            sp = 1.4
        self.gx += math.cos(self.ang) * sp
        self.gy += math.sin(self.ang) * sp
        if self.gx < 14 or self.gx > self.AW - 14:
            self.ang = math.pi - self.ang
        if self.gy < 14 or self.gy > self.AH - 14:
            self.ang = -self.ang
        self.gx = min(max(self.gx, 14), self.AW - 14)
        self.gy = min(max(self.gy, 14), self.AH - 14)
        # tiếng dê kêu
        if now >= self.next_bleat:
            self.bleat = (self.gx, self.gy, now)
            self.next_bleat = now + random.uniform(1.0, 1.8)
        left = self.TIME - (now - self.t0)
        self.head.config(text="Bịt mắt bắt dê    -    Còn %d giây" % max(0, int(left) + 1))
        if gd < self.CATCH:
            self.end(True, left)
        elif left <= 0:
            self.end(False, 0)

    def draw(self):
        cv, now = self.cv, time.time()
        cv.delete("all")
        for gx in range(40, self.AW, 80):
            for gy in range(40, self.AH, 80):
                cv.create_oval(gx - 1, gy - 1, gx + 1, gy + 1, fill="#2a2470", outline="")
        px, py = self.px, self.py
        cv.create_oval(px - self.SIGHT, py - self.SIGHT, px + self.SIGHT, py + self.SIGHT, fill="#1c1757", outline="")
        cv.create_oval(px - 34, py - 34, px + 34, py + 34, fill="#272070", outline="")
        if self.state != "play" or math.hypot(self.gx - px, self.gy - py) < self.SIGHT - 2:
            self.draw_goat()
        if self.bleat:
            bx, by, bt = self.bleat
            k = (now - bt) / 0.9
            if k < 1:
                col = mix("#ffd54a", self.ARENA_BG, k)
                r = 12 + 50 * k
                cv.create_oval(bx - r, by - r, bx + r, by + r, outline=col, width=3)
                cv.create_text(bx, max(14, by - 26 - 12 * k), text="Be he~", fill=col, font=(FONT, 12, "bold"))
        # bạn: mặt tròn bị bịt mắt
        cv.create_oval(px - 13, py - 13, px + 13, py + 13, fill="#ffd7b0", outline="#c99a6a", width=2)
        cv.create_rectangle(px - 13, py - 5, px + 13, py + 3, fill="#2b2f4a", outline="")
        cv.create_line(px - 5, py + 8, px, py + 10, px + 5, py + 8, smooth=True, fill="#8a5a3a", width=2)

    def draw_goat(self):
        cv, x, y = self.cv, self.gx, self.gy
        f = 1 if math.cos(self.ang) >= 0 else -1
        cv.create_line(x - 7 * f, y + 7, x - 7 * f, y + 15, fill="#9d9786", width=3)
        cv.create_line(x + 6 * f, y + 7, x + 6 * f, y + 15, fill="#9d9786", width=3)
        cv.create_oval(x - 14, y - 8, x + 14, y + 9, fill="#f4f0e6", outline="#9d9786", width=2)
        hx = x + 14 * f
        cv.create_oval(hx - 7, y - 15, hx + 7, y - 1, fill="#f4f0e6", outline="#9d9786", width=2)
        cv.create_line(hx - 2 * f, y - 14, hx - 4 * f, y - 22, fill="#c99a10", width=2)
        cv.create_line(hx + 3 * f, y - 14, hx + 5 * f, y - 22, fill="#c99a10", width=2)
        cv.create_line(hx + 4 * f, y - 2, hx + 4 * f, y + 4, fill="#9d9786", width=2)
        cv.create_oval(hx + 1 * f - 1.5, y - 10, hx + 1 * f + 1.5, y - 7, fill="#231a33", outline="")


# ---------------------------------------------------------------- ứng dụng
class App:
    def __init__(self, cmds):
        self.root = tk.Tk()
        self.root.withdraw()
        self.cmds, self.pets, self.game = cmds, [], None
        self.area = work_area(self.root)
        minx, miny, maxx, maxy = self.bounds()
        main = Pet(self, None, maxx - 60, maxy)
        self.pets.append(main)
        main.say("Xin chào! Mình là NguyezPet!", 3.5)
        self.root.after(33, self.tick)

    def bounds(self):
        x0, y0, x1, y1 = self.area
        return x0 - SPR_X + 4, y0 - SPR_Y, x1 - SPR_X - SPR - 4, y1 - H + 4

    def tick(self):
        try:
            self.poll()
            now = time.time()
            for p in list(self.pets):
                try:
                    p.update(now)
                except Exception:
                    traceback.print_exc()
        except Exception:
            traceback.print_exc()
        try:
            self.root.after(33, self.tick)
        except tk.TclError:
            pass

    def poll(self):
        while True:
            try:
                c = self.cmds.get_nowait()
            except queue.Empty:
                return
            if c == "friend":
                self.add_friend()
            elif c == "bye" and self.pets:
                self.bye(self.pets[0])
            elif c == "show" and self.pets:
                self.pets[0].say("Mình đây! Rê chuột lại gần để hiện nút nhé!", 3)

    def button(self, pet, key):
        if key == "play":
            self.play(pet)
        elif key == "add":
            self.add_friend(pet)
        elif key == "bye":
            self.bye(pet)

    def play(self, pet):
        """Bấm Chơi: hiện bảng chọn 1 trong 5 trò."""
        if self.game is not None:
            self.game.lift()
            return
        pet.say("Chọn trò chơi nhé!", 2.2)
        self.game = Menu(self, pet)

    def start(self, mode, pet):
        if mode == "chase":
            self.game = Chase(self, pet)
        elif mode == "goat":
            self.game = GoatGame(self, pet)
        elif mode == "word":
            self.game = WordGame(self, pet)
        elif mode == "code":
            self.game = Game(self, pet, "Code", code_bank)
        else:
            self.game = Game(self, pet, "Đoán đố", riddle_bank)

    def add_friend(self, host=None):
        host = host or (self.pets[0] if self.pets else None)
        if host is None:
            return None
        used = {p.name for p in self.pets}
        free = [f for f in FRIENDS if f["name"] not in used]
        if not free:
            host.say("Đủ bạn rồi, đông quá!", 2.2)
            return None
        minx, miny, maxx, maxy = self.bounds()
        x = min(max(host.x + random.choice((-1, 1)) * random.randint(110, 170), minx), maxx)
        p = Pet(self, random.choice(free), x, host.y)
        self.pets.append(p)
        p.say("Chào " + host.name + "!", 2.4)
        host.say("Nhân đôi! Có bạn mới nè!", 2.4)
        return p

    def cheer(self, text, exclude=None):
        others = [p for p in self.pets if p is not exclude and not p.leaving]
        if others:
            random.choice(others).say(text, 1.8)

    def bye(self, pet):
        if pet.main:
            if self.game is not None:
                self.game.close()
            for p in list(self.pets):
                p.leave()
            self.root.after(3500, self.quit)           # phòng hờ; thường tự thoát khi pet cuối biến mất
        else:
            pet.leave()

    def removed(self, pet):
        if pet in self.pets:
            self.pets.remove(pet)
        if not self.pets:
            self.quit()

    def quit(self):
        try:
            self.root.destroy()
        except tk.TclError:
            pass


# ---------------------------------------------------------------- dòng lệnh: nc -pet
def send(cmd, timeout=0.7):
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=timeout) as s:
            s.sendall((cmd + "\n").encode())
            return s.recv(16).decode().strip() == "ok"
    except OSError:
        return False


def serve(q):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        srv.bind(("127.0.0.1", PORT))
    except OSError:
        srv.close()
        return False
    srv.listen(4)

    def loop():
        while True:
            try:
                conn, _ = srv.accept()
                with conn:
                    conn.settimeout(1)
                    data = conn.recv(64).decode(errors="ignore").strip()
                    if data and data != "ping":
                        q.put(data)
                    conn.sendall(b"ok\n")
            except OSError:
                pass

    threading.Thread(target=loop, daemon=True).start()
    return True


def run_app():
    q = queue.Queue()
    if not serve(q):
        out("NguyezPet đã chạy rồi (hoặc cổng %d đang bị chương trình khác dùng)." % PORT)
        return 1
    try:
        App(q).root.mainloop()
    except Exception:
        traceback.print_exc()
        return 2
    return 0


def launch_bg():
    exe, flags, kw = sys.executable, 0, {}
    if os.name == "nt":
        pw = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.path.exists(pw):
            exe = pw
        flags = 0x00000008 | 0x00000200            # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    subprocess.Popen([exe, os.path.abspath(__file__), "--run"], stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags, **kw)


def main(argv):
    args = [a.lower() for a in argv[1:]]
    if "--run" in args:                              # tiến trình nền: ghi lỗi vào file log
        try:
            sys.stdout = sys.stderr = open(LOG, "a", encoding="utf-8", buffering=1)
        except OSError:
            pass
        return run_app()
    if not args or args[0] in ("-h", "--help", "help"):
        out(USAGE)
        return 0
    if args[0] not in ("-pet", "pet", "--pet"):
        out("nc: lệnh không hợp lệ: %s\n%s" % (argv[1], USAGE))
        return 1
    sub = args[1] if len(args) > 1 else ""
    if sub in ("--friend", "-f"):
        if send("friend"):
            out("✔ Đã gọi thêm một người bạn!")
            return 0
        out("NguyezPet chưa chạy. Gõ: nc -pet")
        return 1
    if sub in ("--bye", "-b"):
        if send("bye"):
            out("✔ NguyezPet đã về nhà. Hẹn gặp lại!")
            return 0
        out("Chưa có NguyezPet nào đang chạy.")
        return 1
    if sub == "--fg":
        out("NguyezPet đang chạy ở terminal này. Bấm Ctrl+C để dừng.")
        try:
            return run_app()
        except KeyboardInterrupt:
            return 0
    if sub:
        out("nc: tuỳ chọn không hợp lệ: " + sub)
        return 1
    if send("ping"):
        send("show")
        out("NguyezPet đang chạy rồi! Rê chuột lại gần pet để hiện nút.")
        return 0
    launch_bg()
    for _ in range(35):
        time.sleep(0.15)
        if send("ping"):
            out("✔ NguyezPet đã xuất hiện trên màn hình! Rê chuột lại gần để hiện 3 nút.")
            return 0
    out("Không khởi động được. Xem lỗi trong file: %s\nHoặc thử: nc -pet --fg" % LOG)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))