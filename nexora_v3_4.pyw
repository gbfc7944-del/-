# -*- coding: utf-8 -*-
"""NEXORA v3.4 — остров-панель с котиком и гирляндами."""
import os, sys, json, re, time, socket, shutil, threading, subprocess
import datetime, webbrowser, urllib.request
import tkinter as tk
from tkinter import messagebox, simpledialog, colorchooser

APP = "NEXORA"
VERSION = "3.4"
RAW_URL = "https://raw.githubusercontent.com/gbfc7944-del/-/main/nexora_v3_2.pyw"
HOME = os.path.expanduser("~")
DESK = os.path.join(HOME, "Desktop")
DL = os.path.join(HOME, "Downloads")
SHOTS = os.path.join(DESK, "Скриншоты NEXORA")
CFG_DIR = os.path.join(os.environ.get("APPDATA", HOME), "NEXORA")
CFG_FILE = os.path.join(CFG_DIR, "config.json")

MONTHS = ["января","февраля","марта","апреля","мая","июня","июля","августа","сентября","октября","ноября","декабря"]
WEEKDAYS = ["понедельник","вторник","среда","четверг","пятница","суббота","воскресенье"]
GAR = ["#ff4444","#ffaa00","#44dd44","#3399ff","#ff66cc","#9966ff","#00ccbb","#ff8833"]
BG = "#1b1322"; PANEL = "#2a2036"; CARD = "#332842"; GREEN = "#2c4a38"
FG = "#ffffff"; DIM = "#b8aec6"

_lock_sock = None
def acquire_lock():
    global _lock_sock
    try:
        _lock_sock = socket.socket()
        _lock_sock.bind(("127.0.0.1", 47803))
        _lock_sock.listen(1)
        return True
    except OSError:
        return False

def load_cfg():
    try:
        with open(CFG_FILE, "r", encoding="utf-8") as f: return json.load(f)
    except Exception: return {}

def save_cfg(c):
    try:
        os.makedirs(CFG_DIR, exist_ok=True)
        with open(CFG_FILE, "w", encoding="utf-8") as f:
            json.dump(c, f, ensure_ascii=False, indent=2)
    except Exception: pass

def part_of_day():
    h = datetime.datetime.now().hour
    if 5 <= h < 12: return "Доброе утро"
    if 12 <= h < 18: return "Добрый день"
    if 18 <= h < 23: return "Добрый вечер"
    return "Доброй ночи"

def date_str():
    n = datetime.datetime.now()
    return "%s, %d %s" % (WEEKDAYS[n.weekday()], n.day, MONTHS[n.month-1])

def try_start(target):
    try:
        os.startfile(target)  # noqa
        return
    except Exception: pass
    try:
        subprocess.Popen(["cmd", "/c", "start", "", target],
                         creationflags=subprocess.CREATE_NO_WINDOW)
    except Exception: pass

def fetch_weather():
    try:
        req = urllib.request.Request(
            "https://wttr.in/%D0%9A%D1%80%D0%B0%D1%81%D0%BD%D0%BE%D0%B4%D0%B0%D1%80?format=%c|%t",
            headers={"User-Agent": "curl/8"})
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.read().decode("utf-8", "ignore").strip()
    except Exception:
        return None

def fetch_remote_code():
    try:
        req = urllib.request.Request(RAW_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.read().decode("utf-8", "ignore")
    except Exception:
        return None

def remote_version(text):
    m = re.search(r'VERSION\s*=\s*"([\d.]+)"', text or "")
    if not m: return None
    try: return tuple(int(x) for x in m.group(1).split("."))
    except Exception: return None

def cur_version():
    try: return tuple(int(x) for x in VERSION.split("."))
    except Exception: return (0, 0)

# ---------------- tooltips ----------------
class Tip:
    def __init__(self, widget, text):
        self.w = widget; self.t = text; self.tw = None
        widget.bind("<Enter>", self.show); widget.bind("<Leave>", self.hide)
    def show(self, e=None):
        if self.tw: return
        self.tw = tk.Toplevel()
        self.tw.wm_overrideredirect(True)
        try: self.tw.attributes("-topmost", True)
        except Exception: pass
        x = self.w.winfo_rootx() + 12; y = self.w.winfo_rooty() + self.w.winfo_height() + 6
        self.tw.wm_geometry("+%d+%d" % (x, y))
        tk.Label(self.tw, text=self.t, bg="#000000", fg="#ffffff",
                 font=("Segoe UI", 9), padx=8, pady=3).pack()
    def hide(self, e=None):
        if self.tw:
            self.tw.destroy(); self.tw = None

# ---------------- password ----------------
def ask_password():
    ok = [False]
    win = tk.Tk()
    win.title(APP)
    win.geometry("360x180+600+300")
    win.configure(bg=BG)
    win.attributes("-topmost", True)
    try: win.attributes("-type", "")
    except Exception: pass
    tk.Label(win, text="Остров NEXORA", bg=BG, fg=FG,
             font=("Segoe UI", 16, "bold")).pack(pady=(24, 4))
    tk.Label(win, text="Введи пароль, чтобы войти", bg=BG, fg=DIM,
             font=("Segoe UI", 10)).pack()
    entry = tk.Entry(win, show="\u2022", font=("Segoe UI", 13), justify="center",
                     bg=PANEL, fg=FG, insertbackground=FG, relief="flat", width=22)
    entry.pack(pady=10); entry.focus()
    msg = tk.Label(win, text="", bg=BG, fg="#ff6b6b", font=("Segoe UI", 9))
    msg.pack()
    def check(e=None):
        if entry.get() == load_cfg().get("password", "nexora"):
            ok[0] = True; win.destroy()
        else:
            msg.config(text="Неверный пароль")
            entry.delete(0, tk.END)
    btn = tk.Button(win, text="Войти", command=check, bg="#5a4d8a", fg=FG,
                    relief="flat", font=("Segoe UI", 10, "bold"), padx=14)
    btn.pack(pady=2)
    win.bind("<Return>", check)
    win.mainloop()
    return ok[0]

# ---------------- main app ----------------
class Nexora:
    def __init__(self):
        self.cfg = load_cfg()
        self.sw = 0; self.sh = 0
        self.W, self.H = 920, 640
        self.panel_h = self.H - 45
        self.state = {"wifi": True, "bt": False, "vpn": True, "dark": False,
                      "dnd": False, "mic": False}
        self.links = self.cfg.get("links", [
            ["Я", "https://ya.ru", "#fc3f1d"],
            ["КП", "https://www.kinopoisk.ru", "#ff6600"],
            ["Y", "https://www.youtube.com", "#ff0000"],
            ["R", "https://www.roblox.com", "#e2231a"],
            ["H", "https://www.minecraft.net", "#3d8526"]])
        self.root = tk.Tk()
        self.root.title(APP)
        self.sw = self.root.winfo_screenwidth()
        self.sh = self.root.winfo_screenheight()
        x = (self.sw - self.W) // 2
        y = 12
        self.root.geometry("%dx%d+%d+%d" % (self.W, self.H, x, y))
        self.root.overrideredirect(True)
        try:
            self.root.attributes("-topmost", True)
            self.root.attributes("-transparentcolor", "#010101")
        except Exception: pass
        self.root.configure(bg="#010101")
        self.cv = tk.Canvas(self.root, width=self.W, height=self.H,
                            bg="#010101", highlightthickness=0)
        self.cv.pack(fill="both", expand=True)
        self.draw_shell()
        self.build_ui()
        self.drag = None
        self.cv.bind("<Button-1>", self.on_press)
        self.cv.bind("<B1-Motion>", self.on_move)
        self.root.bind("<Escape>", lambda e: self.standby() if not self.standby_on else None)
        self.standby_on = False
        self.ticker()
        self.poll_buffer()
        threading.Thread(target=self.weather_loop, daemon=True).start()
        threading.Thread(target=self.update_loop, daemon=True).start()

    # ----- shell: rounded panel + garlands + cat -----
    def draw_shell(self):
        self.cv.delete("all")
        w, h, ph = self.W, self.H, self.panel_h
        r = 28
        self.cv.create_round = None
        pts = []
        for i in range(r + 1):
            a = 3.14159265 / 2 * (1 - i / r)
            pts.append((r - r * (1 - __import__("math").cos(a)), r - r * __import__("math").sin(a)))
        # rounded rectangle polygon
        import math
        def rr(x0, y0, x1, y1, rad):
            p = []
            steps = 14
            for i in range(steps + 1):
                a = math.pi / 2 * (1 - i / steps)
                p.append((x1 - rad + rad * math.cos(math.pi - a), y0 + rad - rad * math.sin(a - math.pi)))
            for i in range(steps + 1):
                a = math.pi / 2 * (1 - i / steps)
                p.append((x1 - rad + rad * math.cos(a), y1 - rad + rad * math.sin(a)))
            for i in range(steps + 1):
                a = math.pi / 2 * (1 - i / steps)
                p.append((x0 + rad - rad * math.cos(a), y1 - rad + rad * math.sin(a)))
            for i in range(steps + 1):
                a = math.pi / 2 * (1 - i / steps)
                p.append((x0 + rad - rad * math.cos(math.pi - a), y0 + rad - rad * math.sin(a - math.pi)))
            return p
        self.cv.create_polygon(rr(0, 0, w, ph, r), fill=BG, outline="")
        self.cv.create_polygon(rr(1, 1, w - 1, ph - 1, r), fill=PANEL, outline="")
        # garland along the panel border
        step = 34; ci = 0
        for xg in range(r, w - r + 1, step):
            self.cv.create_oval(xg - 4, 2, xg + 4, 10, fill=GAR[ci % len(GAR)], outline="")
            ci += 1
        for yg in range(30, ph - r, step):
            self.cv.create_oval(2 - 4, yg, 10, yg + 8, fill=GAR[ci % len(GAR)], outline="")
            self.cv.create_oval(w - 10, yg, w - 2, yg + 8, fill=GAR[(ci + 3) % len(GAR)], outline="")
            ci += 1
        for xg in range(w - r, r - 1, -step):
            self.cv.create_oval(xg - 4, ph - 12, xg + 4, ph - 4, fill=GAR[ci % len(GAR)], outline="")
            ci += 1
        # garland line under panel + cat
        gy = ph + 6
        self.cv.create_line(30, gy - 6, w - 30, gy - 6, fill="#444444", width=2)
        cx = w - 150
        for xg in range(40, w - 40, 26):
            yy = gy - 6 + 3 * __import__("math").sin(xg / 40.0)
            if abs(xg - cx) < 40: continue
            self.cv.create_oval(xg - 3, yy - 4, xg + 3, yy + 2,
                                fill=GAR[(xg // 26) % len(GAR)], outline="")
        self.draw_cat(cx, gy)

    def draw_cat(self, cx, gy):
        # cat hangs on the garland: paws on the line, head above, body dangling
        body = "#3d4450"; face = "#8f97a8"
        # little garland around the cat's head
        import math
        for i in range(12):
            a = math.pi * (i / 11.0)
            px = cx + 34 * math.cos(a + math.pi)
            py = gy - 14 + 30 * math.sin(a)
            self.cv.create_oval(px - 2.5, py - 2.5, px + 2.5, py + 2.5,
                                fill=GAR[i % len(GAR)], outline="")
        # paws on the line
        self.cv.create_oval(cx - 20, gy - 10, cx - 10, gy + 1, fill=body, outline="")
        self.cv.create_oval(cx + 10, gy - 10, cx + 20, gy + 1, fill=body, outline="")
        # dangling body
        self.cv.create_oval(cx - 15, gy - 2, cx + 15, gy + 52, fill=body, outline="")
        for i in range(3):
            self.cv.create_line(cx - 12, gy + 12 + i * 12, cx + 12, gy + 12 + i * 12,
                                fill="#2b3038", width=2)
        # tail
        self.cv.create_line(cx + 16, gy + 20, cx + 34, gy + 34, cx + 30, gy + 46,
                            fill=body, width=4, smooth=True)
        # head above the garland
        self.cv.create_oval(cx - 16, gy - 30, cx + 16, gy - 2, fill=body, outline="")
        self.cv.create_polygon(cx - 15, gy - 28, cx - 6, gy - 30, cx - 12, gy - 40,
                               fill=body, outline="")
        self.cv.create_polygon(cx + 15, gy - 28, cx + 6, gy - 30, cx + 12, gy - 40,
                               fill=body, outline="")
        self.cv.create_oval(cx - 9, gy - 22, cx - 4, gy - 17, fill=face, outline="")
        self.cv.create_oval(cx + 4, gy - 22, cx + 9, gy - 17, fill=face, outline="")
        self.cv.create_polygon(cx - 2, gy - 16, cx + 2, gy - 16, cx, gy - 13, fill="#ff88aa", outline="")
        self.cv.create_line(cx - 16, gy - 15, cx - 26, gy - 13, fill=face, width=1)
        self.cv.create_line(cx - 16, gy - 12, cx - 26, gy - 10, fill=face, width=1)
        self.cv.create_line(cx + 16, gy - 15, cx + 26, gy - 13, fill=face, width=1)
        self.cv.create_line(cx + 16, gy - 12, cx + 26, gy - 10, fill=face, width=1)

    # ----- UI -----
    def card(self, x, y, w, h, color):
        f = tk.Frame(self.root, bg=color, bd=0)
        f.place(x=x, y=y, width=w, height=h)
        return f

    def hover(self, widget, normal, hot):
        widget.bind("<Enter>", lambda e: widget.config(bg=hot))
        widget.bind("<Leave>", lambda e: widget.config(bg=normal))

    def build_ui(self):
        W, H = self.W, self.panel_h
        # top bar
        bar = tk.Frame(self.root, bg=PANEL)
        bar.place(x=14, y=8, width=W - 28, height=52)
        home = tk.Label(bar, text="\u2302", bg="#ffffff", fg="#1b1322",
                        font=("Segoe UI", 15, "bold"), width=3, height=1)
        home.place(x=6, y=6, width=40, height=40)
        Tip(home, "Главная")
        icons = [("\u266a", "Музыка", lambda: try_start("https://music.yandex.ru")),
                 ("\u2600", "Погода", self.refresh_weather),
                 ("\u2503", "Файлы", lambda: try_start(DESK)),
                 ("\u25a3", "Экран", lambda: try_start("ms-settings:display")),
                 ("\u229e", "Плитки", lambda: None),
                 ("\u264d", "Друзья", lambda: messagebox.showinfo("Друзья", "Пока тут только ты и я \U0001F60A")),
                 ("\u2699", "Настройки", self.open_settings)]
        xi = 58
        for sym, tip, cmd in icons:
            lb = tk.Label(bar, text=sym, bg=PANEL, fg="#d8d2e0", font=("Segoe UI", 13))
            lb.place(x=xi, y=6, width=34, height=40)
            lb.bind("<Button-1>", lambda e, c=cmd: c())
            self.hover(lb, PANEL, "#3a2f4c")
            Tip(lb, tip)
            xi += 38
            if sym in ("\u2503", "\u229e"):
                self.cv.create_line(0, 0, 0, 0)
        self.lbl_title = tk.Label(bar, text="Главная", bg=PANEL, fg=FG,
                                  font=("Segoe UI", 13, "bold"))
        self.lbl_title.place(x=xi + 8, y=12)
        self.lbl_clock = tk.Label(bar, text="", bg=PANEL, fg=FG,
                                  font=("Segoe UI", 13, "bold"))
        self.lbl_clock.place(x=W - 130, y=12)
        self.lbl_emo = tk.Label(bar, text="\U0001F385", bg=PANEL, fg=FG, font=("Segoe UI", 13))
        self.lbl_emo.place(x=W - 180, y=12)
        bar.bind("<Button-1>", self.on_press)
        bar.bind("<B1-Motion>", self.on_move)
        bar.bind("<Button-3>", self.on_menu)
        # greeting
        self.lbl_hello = tk.Label(self.root, text="Привет!  " + part_of_day(),
                                  bg=PANEL, fg=FG, font=("Segoe UI", 17, "bold"))
        self.lbl_hello.place(x=26, y=74)
        tk.Label(self.root, text="\u00b7 " + date_str(), bg=PANEL, fg=DIM,
                 font=("Segoe UI", 12)).place(x=150, y=80)
        tune = tk.Label(self.root, text="\u270e Настроить", bg=PANEL, fg=DIM,
                        font=("Segoe UI", 11, "underline"))
        tune.place(x=W - 130, y=80)
        tune.bind("<Button-1>", lambda e: self.open_settings())
        self.hover(tune, PANEL, "#3a2f4c")
        # controls card
        cw, ch = 470, 300
        cc = self.card(26, 116, cw, ch, CARD)
        tk.Label(cc, text="УПРАВЛЕНИЕ", bg=CARD, fg=DIM,
                 font=("Segoe UI", 10, "bold")).place(x=16, y=10)
        tiles = [("Wi-Fi", "\u26a1", "#2979ff", "wifi", "Твой интернет"),
                 ("Bluetooth", "\u2b1f", "#555f6e", "bt", "Беспроводные устройства"),
                 ("VPN", "\u2705", "#2e7d32", "vpn", "Защита соединения"),
                 ("Тёмная тема", "\u263e", "#1565c0", "dark", "Переключает Windows"),
                 ("Не беспокоить", "\u263d", "#5c6470", "dnd", "Тихий режим"),
                 ("Микрофон", "\U0001F3A4", "#555f6e", "mic", "Микрофон компа"),
                 ("Питание", "\u23fb", "#555f6e", None, "Сон / выключение"),
                 ("Ожидание", "\u25a1", "#555f6e", None, "Экран-часы")]
        self.tile_widgets = {}
        for i, (name, sym, colr, key, tip) in enumerate(tiles):
            col, row = i % 4, i // 4
            bx, by = 20 + col * 112, 42 + row * 118
            tile = tk.Frame(cc, bg=CARD)
            tile.place(x=bx, y=by, width=100, height=112)
            ccv = tk.Canvas(tile, width=56, height=56, bg=CARD, highlightthickness=0)
            ccv.place(x=22, y=0)
            ccv.create_oval(2, 2, 54, 54, fill=colr, outline="")
            ccv.create_text(28, 28, text=sym, fill="#ffffff", font=("Segoe UI", 15))
            lb1 = tk.Label(tile, text=name, bg=CARD, fg=FG, font=("Segoe UI", 10, "bold"))
            lb1.place(x=0, y=56, width=100)
            status = tk.Label(tile, text=self.state_text(key), bg=CARD, fg=DIM,
                              font=("Segoe UI", 9))
            status.place(x=0, y=74, width=100)
            def click(e=None, k=key):
                self.toggle(k)
            for wd in (ccv, lb1, status):
                wd.bind("<Button-1>", click)
            Tip(tile, tip)
            self.tile_widgets[key] = status
        # volume slider
        tk.Label(cc, text="\U0001F509", bg=CARD, fg=FG, font=("Segoe UI", 11)).place(x=16, y=252)
        self.vol = tk.Scale(cc, from_=0, to=100, orient="horizontal", showvalue=0,
                            length=210, bg=CARD, fg=FG, troughcolor="#241c30",
                            highlightthickness=0, bd=0, activebackground="#8f7bd0")
        self.vol.set(self.cfg.get("volume", 16))
        self.vol.place(x=44, y=242)
        self.vol.config(command=self.vol_changed)
        self.lbl_vol = tk.Label(cc, text="%d%%" % self.vol.get(), bg=CARD, fg=FG,
                                font=("Segoe UI", 9))
        self.lbl_vol.place(x=258, y=252)
        dev = tk.Label(cc, text="\U0001F3A7 Наушники (High D... \u25be", bg="#241c30",
                       fg=FG, font=("Segoe UI", 9), padx=8)
        dev.place(x=290, y=246, width=165, height=26)
        dev.bind("<Button-1>", lambda e: try_start("ms-settings:sound"))
        self.hover(dev, "#241c30", "#3a2f4c")
        Tip(dev, "Устройства звука Windows")
        # brightness
        br = tk.Frame(self.root, bg=CARD)
        br.place(x=26, y=424, width=cw, height=36)
        tk.Label(br, text="\u2600", bg=CARD, fg=FG, font=("Segoe UI", 11)).place(x=8, y=2)
        self.bri = tk.Scale(br, from_=0, to=100, orient="horizontal", showvalue=0,
                            length=cw - 90, bg=CARD, fg=FG, troughcolor="#241c30",
                            highlightthickness=0, bd=0, activebackground="#8f7bd0")
        self.bri.set(self.cfg.get("brightness", 100))
        self.bri.place(x=34, y=-6)
        tk.Label(br, text="100%", bg=CARD, fg=FG, font=("Segoe UI", 9)).place(x=cw - 50, y=8)
        self.bri.config(command=self.bri_changed)
        # right column: now playing
        rx = 26 + cw + 14
        rw = W - rx - 26
        mc = self.card(rx, 116, rw, 170, CARD)
        tk.Label(mc, text="СЕЙЧАС ИГРАЕТ", bg=CARD, fg=DIM,
                 font=("Segoe UI", 10, "bold")).place(x=16, y=10)
        tk.Label(mc, text="\u266a", bg="#241c30", fg=DIM,
                 font=("Segoe UI", 16)).place(x=16, y=44, width=64, height=64)
        self.lbl_track = tk.Label(mc, text="Ничего не играет", bg=CARD, fg=FG,
                                  font=("Segoe UI", 11, "bold"), anchor="w")
        self.lbl_track.place(x=92, y=48, width=rw - 110)
        tk.Label(mc, text="Включи музыку в любом плеере", bg=CARD, fg=DIM,
                 font=("Segoe UI", 9), anchor="w").place(x=92, y=72, width=rw - 110)
        for xi2, sym, tip, cmd in [(-110, "\u23ee", "Назад", None),
                                   (-70, "\u25b6", "Играть", lambda: try_start("https://music.yandex.ru")),
                                   (-30, "\u23ed", "Вперёд", None)]:
            b = tk.Label(mc, text=sym, bg=CARD, fg=FG, font=("Segoe UI", 13))
            b.place(x=rw + xi2, y=118, width=36, height=36)
            if cmd:
                b.bind("<Button-1>", lambda e, c=cmd: c())
                self.hover(b, CARD, "#3a2f4c")
            Tip(b, tip)
        # weather card
        wc = self.card(rx, 296, rw, 164, CARD)
        tk.Label(wc, text="\u263e", bg=CARD, fg="#ffe9a8", font=("Segoe UI", 26)).place(x=16, y=44)
        self.lbl_temp = tk.Label(wc, text="...", bg=CARD, fg=FG,
                                 font=("Segoe UI", 22, "bold"))
        self.lbl_temp.place(x=80, y=30)
        self.lbl_cond = tk.Label(wc, text="Узнаём погоду…", bg=CARD, fg=DIM,
                                 font=("Segoe UI", 10))
        self.lbl_cond.place(x=80, y=78)
        # tools green card
        tools = self.card(26, 468, W - 52, 74, GREEN)
        tk.Label(tools, text="ИНСТРУМЕНТЫ", bg=GREEN, fg="#cfe8d6",
                 font=("Segoe UI", 9, "bold")).place(x=16, y=6)
        self.tools = [("Область", "\u2702", self.tool_area, "Скриншот области"),
                      ("Весь экран", "\u26f6", self.tool_full, "Скриншот всего экрана"),
                      ("Текст", "A\u20e1", lambda: try_start("notepad"), "Блокнот"),
                      ("Запись", "\u25b6", self.tool_rec, "Запись экрана"),
                      ("Телефон", "\U0001F4F1", lambda: try_start("ms-phone:"), "Связь с телефоном"),
                      ("Пипетка", "\U0001F3A8", self.tool_pick, "Цвет пикселя"),
                      ("Субтитры", "\u2263", self.tool_subs, "Живые субтитры"),
                      ("Чистый текст", "\u270e", self.tool_clean, "Очистить буфер"),
                      ("Поиск", "\U0001F50D", lambda: webbrowser.open("https://ya.ru"), "Поиск Яндекса")]
        xi3 = 24
        for name, sym, cmd, tip in self.tools:
            tc = tk.Canvas(tools, width=52, height=52, bg=GREEN, highlightthickness=0)
            tc.place(x=xi3, y=16)
            tc.create_oval(2, 2, 50, 50, fill="#3d5c48", outline="")
            tc.create_text(26, 26, text=sym, fill="#ffffff", font=("Segoe UI", 13))
            lb = tk.Label(tools, text=name, bg=GREEN, fg="#e8f4ea", font=("Segoe UI", 8))
            lb.place(x=xi3 - 10, y=52, width=72)
            for wd in (tc, lb):
                wd.bind("<Button-1>", lambda e, c=cmd: c())
            Tip(tc, tip)
            xi3 += 90
        # buffer row
        bf = self.card(26, 552, W - 52, 40, CARD)
        tk.Label(bf, text="БУФЕР", bg=CARD, fg=DIM, font=("Segoe UI", 9, "bold")).place(x=16, y=11)
        self.lbl_buf = tk.Label(bf, text="(пусто)", bg="#241c30", fg=FG,
                                font=("Segoe UI", 9), padx=10, anchor="w")
        self.lbl_buf.place(x=80, y=7, width=W - 320, height=26)
        allb = tk.Label(bf, text="Все \u276f", bg=CARD, fg=DIM, font=("Segoe UI", 9))
        allb.place(x=W - 235, y=11)
        allb.bind("<Button-1>", lambda e: self.show_buffer())
        self.hover(allb, CARD, "#3a2f4c")
        self.link_holder = self.card(W - 200, 550, 176, 44, CARD)
        self.render_links()

    def state_text(self, key):
        if key is None: return ""
        vals = {"wifi": ("Netcrave-6333", "Выкл"), "bt": ("Нет", "Есть"),
                "vpn": ("Включён", "Выключен"), "dark": ("Вкл", "Выкл"),
                "dnd": ("Вкл", "Выкл"), "mic": ("Вкл", "Нет")}
        return vals[key][0 if self.state[key] else 1]

    def toggle(self, key):
        if key is None: return
        if key == "dark":
            self.state["dark"] = not self.state["dark"]
            self.apply_dark(self.state["dark"])
        elif key == "power":
            self.power_menu()
            return
        elif key == "wait":
            self.standby()
            return
        else:
            self.state[key] = not self.state[key]
        if key in self.tile_widgets:
            self.tile_widgets[key].config(text=self.state_text(key))

    def apply_dark(self, on):
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
                0, winreg.ALL_ACCESS)
            winreg.SetValueEx(key, "AppsUseLightTheme", 0, winreg.REG_DWORD, 0 if on else 1)
            winreg.CloseKey(key)
            self.say("Тёмная тема", "Готово! Windows переключила тему.")
        except Exception:
            self.say("Тёмная тема", "Не получилось изменить тему Windows.")

    def power_menu(self):
        m = tk.Menu(self.root, tearoff=0, bg=PANEL, fg=FG)
        m.add_command(label="Сон", command=lambda: subprocess.Popen(
            ["cmd", "/c", "rundll32 powrprof.dll,SetSuspendState 0,1,0"],
            creationflags=subprocess.CREATE_NO_WINDOW))
        m.add_command(label="Перезагрузка", command=lambda: subprocess.Popen(
            ["cmd", "/c", "shutdown /r /t 5"], creationflags=subprocess.CREATE_NO_WINDOW))
        m.add_command(label="Выключить", command=lambda: subprocess.Popen(
            ["cmd", "/c", "shutdown /s /t 5"], creationflags=subprocess.CREATE_NO_WINDOW))
        m.tk_popup(self.root.winfo_pointerx(), self.root.winfo_pointery())

    def vol_changed(self, v):
        self.lbl_vol.config(text="%d%%" % self.vol.get())
        self.cfg["volume"] = int(self.vol.get()); save_cfg(self.cfg)

    def bri_changed(self, v):
        self.cfg["brightness"] = int(self.bri.get()); save_cfg(self.cfg)

    # ----- tools -----
    def tool_area(self):
        try:
            from PIL import ImageGrab
            os.makedirs(SHOTS, exist_ok=True)
            name = os.path.join(SHOTS, "снимок_%s.png" % datetime.datetime.now().strftime("%H%M%S"))
            self.root.withdraw(); self.root.after(400, lambda: None)
            ImageGrab.grab().save(name)
            self.root.deiconify()
            self.say("Скриншот", "Сохранила весь экран:\n" + name)
        except Exception:
            try_start("ms-screenclip:")

    def tool_full(self):
        self.tool_area()

    def tool_rec(self):
        self.say("Запись", "Нажми Win + G — откроется панель записи Xbox Game Bar \U0001F3AC")

    def tool_pick(self):
        rgb, hx = colorchooser.askcolor()
        if hx:
            self.root.clipboard_clear(); self.root.clipboard_append(hx)
            self.say("Пипетка", "Цвет " + hx + " скопирован в буфер")

    def tool_subs(self):
        try_start("ms-settings:easeofaccess-captions")

    def tool_clean(self):
        try:
            t = self.root.clipboard_get()
            self.root.clipboard_clear(); self.root.clipboard_append(t.strip())
            self.say("Чистый текст", "Буфер очищен от лишних пробелов и переносов")
        except Exception:
            self.say("Чистый текст", "Буфер пуст")

    def say(self, title, text):
        try:
            messagebox.showinfo(title, text, parent=self.root)
        except Exception:
            print(title, text)

    # ----- links row -----
    def render_links(self):
        for wd in self.link_holder.winfo_children():
            wd.destroy()
        x = 10
        for name, url, colr in self.links[-5:]:
            b = tk.Label(self.link_holder, text=name[:2], bg=colr, fg="#ffffff",
                         font=("Segoe UI", 11, "bold"), width=2)
            b.place(x=x, y=4, width=36, height=36)
            b.bind("<Button-1>", lambda e, u=url: webbrowser.open(u))
            Tip(b, url)
            x += 42
        plus = tk.Label(self.link_holder, text="+", bg="#3a2f4c", fg=FG,
                        font=("Segoe UI", 13, "bold"))
        plus.place(x=x, y=4, width=36, height=36)
        plus.bind("<Button-1>", lambda e: self.add_link())
        self.hover(plus, "#3a2f4c", "#4c3f63")
        Tip(plus, "Добавить ссылку")

    def add_link(self):
        url = simpledialog.askstring("Новая ссылка", "Адрес сайта (https://...):", parent=self.root)
        if url:
            if not url.startswith("http"): url = "https://" + url
            name = simpledialog.askstring("Название", "Как назвать кнопкой?", parent=self.root) or "?"
            self.links.append([name, url, "#8f7bd0"])
            self.cfg["links"] = self.links; save_cfg(self.cfg)
            self.render_links()

    # ----- buffer -----
    def poll_buffer(self):
        try:
            t = self.root.clipboard_get()
            if t != getattr(self, "_last_buf", None):
                self._last_buf = t
                self.lbl_buf.config(text=t.strip()[:60] if t.strip() else "(пусто)")
        except Exception: pass
        self.root.after(2000, self.poll_buffer)

    def show_buffer(self):
        t = ""
        try: t = self.root.clipboard_get()
        except Exception: pass
        win = tk.Toplevel(self.root)
        win.title("Буфер обмена"); win.configure(bg=BG)
        win.geometry("520x300+%d+%d" % ((self.sw - 520) // 2, (self.sh - 300) // 2))
        win.attributes("-topmost", True)
        txt = tk.Text(win, bg=PANEL, fg=FG, font=("Segoe UI", 10), relief="flat")
        txt.pack(fill="both", expand=True, padx=10, pady=10)
        txt.insert("1.0", t if t else "(пусто)")
        txt.config(state="disabled")

    # ----- weather -----
    def weather_loop(self):
        while True:
            w = fetch_weather()
            if w:
                try:
                    parts = w.split("|")
                    icon = parts[0].strip() if parts else ""
                    temp = parts[1].strip() if len(parts) > 1 else ""
                    temp = temp.replace("°C", "°").replace("+", "").strip()
                    cond = "Ясно" if "\u2600" in icon or "\U0001F31E" in icon else \
                           ("Снег" if "\u2744" in icon or "\U0001F328" in icon else \
                           ("Дождь" if "\U0001F327" in icon or "\U0001F326" in icon else "Облачно"))
                    self.root.after(0, lambda: self.set_weather(temp, cond, icon))
                except Exception: pass
            else:
                self.root.after(0, lambda: self.set_weather("-2\u00b0", "Ясно \u00b7 Краснодар", ""))
            time.sleep(1800)

    def refresh_weather(self):
        threading.Thread(target=self.weather_once, daemon=True).start()

    def weather_once(self):
        w = fetch_weather()
        if w:
            parts = w.split("|")
            temp = parts[1].strip().replace("°C", "°").replace("+", "") if len(parts) > 1 else "-2\u00b0"
            self.root.after(0, lambda: self.set_weather(temp, "Краснодар", ""))
        else:
            self.set_weather("-2\u00b0", "Ясно \u00b7 Краснодар", "")

    def set_weather(self, temp, cond, icon):
        self.lbl_temp.config(text=temp)
        self.lbl_cond.config(text="%s \u00b7 Краснодар" % cond)

    # ----- clock & greeting -----
    def ticker(self):
        n = datetime.datetime.now()
        self.lbl_clock.config(text=n.strftime("%H:%M"))
        if not getattr(self, "_last_day", None) or self._last_day != n.date():
            self._last_day = n.date()
            self.lbl_hello.config(text="Привет!  " + part_of_day())
        self.root.after(1000, self.ticker)

    # ----- window move / menu -----
    def on_press(self, e):
        self.drag = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())

    def on_move(self, e):
        if self.drag:
            self.root.geometry("+%d+%d" % (e.x_root - self.drag[0], e.y_root - self.drag[1]))

    def on_menu(self, e):
        m = tk.Menu(self.root, tearoff=0, bg=PANEL, fg=FG)
        m.add_command(label="Настройки", command=self.open_settings)
        m.add_command(label="Ожидание (часы)", command=self.standby)
        m.add_command(label="Выход", command=self.quit)
        m.tk_popup(e.x_root, e.y_root)

    # ----- standby -----
    def standby(self):
        if self.standby_on: return
        self.standby_on = True
        self.root.withdraw()
        self.sb = tk.Toplevel()
        self.sb.configure(bg="#000000")
        self.sb.attributes("-fullscreen", True)
        try: self.sb.attributes("-topmost", True)
        except Exception: pass
        self.sb.lbl = tk.Label(self.sb, text="", bg="#000000", fg="#ffffff",
                               font=("Segoe UI", 90, "bold"))
        self.sb.lbl.place(relx=0.5, rely=0.45, anchor="center")
        tk.Label(self.sb, text="Нажми любую клавишу или щёлкни мышкой",
                 bg="#000000", fg="#666666", font=("Segoe UI", 12)).place(relx=0.5, rely=0.6, anchor="center")
        self.sb.bind("<Key>", self.unstandby)
        self.sb.bind("<Button-1>", self.unstandby)
        self.sb.focus_force()
        self.sb_tick()
    def sb_tick(self):
        if not self.standby_on: return
        self.sb.lbl.config(text=datetime.datetime.now().strftime("%H:%M"))
        self.sb.after(1000, self.sb_tick)
    def unstandby(self, e=None):
        if not self.standby_on: return
        self.standby_on = False
        try: self.sb.destroy()
        except Exception: pass
        self.root.deiconify()

    def quit(self):
        try: self.root.destroy()
        except Exception: pass
        sys.exit(0)

    # ----- settings -----
    def open_settings(self):
        win = tk.Toplevel(self.root)
        win.title("Настройки острова")
        win.configure(bg=BG)
        win.geometry("420x360+%d+%d" % ((self.sw - 420) // 2, (self.sh - 360) // 2))
        win.attributes("-topmost", True)
        tk.Label(win, text="Настройки", bg=BG, fg=FG,
                 font=("Segoe UI", 16, "bold")).pack(pady=14)
        tk.Label(win, text="Новый пароль", bg=BG, fg=DIM, font=("Segoe UI", 10)).pack()
        e1 = tk.Entry(win, show="\u2022", bg=PANEL, fg=FG, justify="center", relief="flat", width=22)
        e1.pack(pady=4)
        tk.Label(win, text="Повтори пароль", bg=BG, fg=DIM, font=("Segoe UI", 10)).pack()
        e2 = tk.Entry(win, show="\u2022", bg=PANEL, fg=FG, justify="center", relief="flat", width=22)
        e2.pack(pady=4)
        auto = tk.BooleanVar(value=self.cfg.get("autostart", False))
        tk.Checkbutton(win, text="Запускать остров при включении ПК",
                       variable=auto, bg=BG, fg=FG, selectcolor=PANEL,
                       activebackground=BG, activeforeground=FG).pack(pady=8)
        info = tk.Label(win, text="Версия %s \u00b7 обновления: GitHub" % VERSION,
                        bg=BG, fg=DIM, font=("Segoe UI", 9))
        info.pack(pady=4)
        def save_all():
            if e1.get() or e2.get():
                if e1.get() != e2.get():
                    self.say("Настройки", "Пароли не совпадают!"); return
                self.cfg["password"] = e1.get(); save_cfg(self.cfg)
            self.set_autostart(auto.get())
            self.cfg["autostart"] = auto.get(); save_cfg(self.cfg)
            self.say("Настройки", "Сохранено!")
            win.destroy()
        tk.Button(win, text="Сохранить", command=save_all, bg="#5a4d8a", fg=FG,
                  relief="flat", font=("Segoe UI", 10, "bold"), padx=14).pack(pady=6)
        tk.Button(win, text="Проверить обновления сейчас",
                  command=lambda: threading.Thread(target=self.check_update, args=(True,), daemon=True).start(),
                  bg="#2e7d5b", fg=FG, relief="flat", font=("Segoe UI", 10), padx=10).pack(pady=2)
        tk.Button(win, text="Закрыть", command=win.destroy, bg=PANEL, fg=FG,
                  relief="flat", padx=14).pack(pady=2)

    def set_autostart(self, enabled):
        try:
            startup = os.path.join(os.environ["APPDATA"], "Microsoft", "Windows",
                                   "Start Menu", "Programs", "Startup")
            bat = os.path.join(startup, "NEXORA.bat")
            if enabled:
                with open(bat, "w", encoding="utf-8") as f:
                    f.write('start "" "%s"\r\n' % os.path.abspath(sys.argv[0]))
            else:
                if os.path.exists(bat): os.remove(bat)
        except Exception: pass

    # ----- updates -----
    def update_loop(self):
        time.sleep(20)
        while True:
            self.check_update(False)
            time.sleep(300)

    def check_update(self, manual):
        text = fetch_remote_code()
        rv = remote_version(text)
        if rv and rv > cur_version():
            path = os.path.join(DL, "nexora_update.pyw")
            try:
                req = urllib.request.Request(RAW_URL, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=15) as r:
                    data = r.read()
                with open(path, "wb") as f: f.write(data)
                self.root.after(0, lambda: self.offer_update(path, rv))
            except Exception:
                if manual:
                    self.root.after(0, lambda: self.say("Обновление", "Не смог скачать обновление. Проверь интернет."))
        elif manual:
            self.root.after(0, lambda: self.say("Обновление", "У тебя самая свежая версия %s \U0001F389" % VERSION))

    def offer_update(self, path, rv):
        win = tk.Toplevel(self.root)
        win.title("Обновление острова")
        win.configure(bg=BG)
        win.geometry("360x170+%d+%d" % ((self.sw - 360) // 2, 140))
        win.attributes("-topmost", True)
        tk.Label(win, text="\U0001F680 Есть обновление!", bg=BG, fg=FG,
                 font=("Segoe UI", 14, "bold")).pack(pady=(18, 4))
        tk.Label(win, text="Новая версия %s доступна на GitHub." % ".".join(map(str, rv)),
                 bg=BG, fg=DIM, font=("Segoe UI", 10)).pack()
        def do():
            win.destroy()
            dst = os.path.abspath(sys.argv[0])
            cmd = 'ping -n 3 127.0.0.1 >nul & copy /y "%s" "%s" & start "" "%s"' % (path, dst, dst)
            subprocess.Popen(["cmd", "/c", cmd], creationflags=subprocess.CREATE_NO_WINDOW)
            self.root.destroy()
            sys.exit(0)
        row = tk.Frame(win, bg=BG); row.pack(pady=14)
        tk.Button(row, text="Установить", command=do, bg="#2e7d5b", fg=FG,
                  relief="flat", font=("Segoe UI", 10, "bold"), padx=14).pack(side="left", padx=6)
        tk.Button(row, text="Позже", command=win.destroy, bg=PANEL, fg=FG,
                  relief="flat", padx=14).pack(side="left", padx=6)

# ---------------- start ----------------
def main():
    if not acquire_lock():
        r = tk.Tk(); r.withdraw()
        messagebox.showinfo(APP, "Остров уже запущен \U0001F344")
        return
    if not ask_password():
        return
    app = Nexora()
    app.root.mainloop()

if __name__ == "__main__":
    main()
