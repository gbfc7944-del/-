# -*- coding: utf-8 -*-
"""NEXORA island v3.6.0"""
import os, sys, json, time, math, socket, threading, subprocess, webbrowser, ctypes, urllib.request, re
import tkinter as tk
from PIL import Image, ImageDraw, ImageTk, ImageGrab

APP_NAME = "NEXORA"
VERSION = "3.6.0"
UPDATE_URL = "https://raw.githubusercontent.com/gbfc7944-del/-/main/nexora_v3_2.pyw"
HOME = os.path.expanduser("~")
CFG_PATH = os.path.join(HOME, ".nexora_island.json")
DESKTOP = os.path.join(HOME, "Desktop")
SHOT_DIR = os.path.join(DESKTOP, "Скриншоты NEXORA")
DOWNLOADS = os.path.join(HOME, "Downloads")

def load_cfg():
    try:
        with open(CFG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

CFG = load_cfg()
def save_cfg():
    try:
        with open(CFG_PATH, "w", encoding="utf-8") as f:
            json.dump(CFG, f, ensure_ascii=False)
    except Exception:
        pass

try:
    _sock = socket.socket()
    _sock.bind(("127.0.0.1", 47777))
except OSError:
    sys.exit(0)

def ver_tuple(s):
    try:
        return tuple(int(x) for x in s.split(".")[:3])
    except Exception:
        return (0, 0, 0)

VK_VOL_UP, VK_VOL_DOWN, VK_PREV, VK_NEXT, VK_PLAY = 0xAF, 0xAE, 0xB1, 0xB2, 0xB3
VK_LWIN, VK_SHIFT, VK_CTRL, VK_G, VK_S, VK_L = 0x5B, 0x10, 0x11, 0x47, 0x53, 0x4C

def key_press(vk, times=1):
    try:
        u32 = ctypes.windll.user32
        for _ in range(times):
            u32.keybd_event(vk, 0, 0, 0)
            u32.keybd_event(vk, 0, 2, 0)
            time.sleep(0.01)
    except Exception:
        pass

def win_combo(*vks):
    try:
        u32 = ctypes.windll.user32
        u32.keybd_event(VK_LWIN, 0, 0, 0)
        for vk in vks:
            u32.keybd_event(vk, 0, 0, 0)
        for vk in reversed(vks):
            u32.keybd_event(vk, 0, 2, 0)
        u32.keybd_event(VK_LWIN, 0, 2, 0)
    except Exception:
        pass

def set_volume_by_keys(new_val):
    old = int(CFG.get("volume", 16))
    delta = new_val - old
    steps = abs(delta) // 2
    key_press(VK_VOL_UP if delta > 0 else VK_VOL_DOWN, steps)
    CFG["volume"] = new_val
    save_cfg()

def set_brightness(val):
    try:
        subprocess.run(["powershell", "-c",
            "(Get-CimInstance -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,%d)" % int(val)],
            capture_output=True, timeout=8)
    except Exception:
        pass

def wifi_state():
    try:
        out = subprocess.run(["netsh", "interface", "show", "interface"], capture_output=True, text=True, timeout=6).stdout
        for line in out.splitlines():
            if "Wi-Fi" in line or "Беспроводная сеть" in line:
                return "подключен" if ("Connect" in line or "Подключен" in line or "Enabled" in line) else "отключен"
    except Exception:
        pass
    return None

def toggle_wifi(on):
    try:
        subprocess.run(["netsh", "interface", "set", "interface", "name=Wi-Fi",
                        "admin=enable" if on else "admin=disable"], capture_output=True, timeout=6)
    except Exception:
        pass

def set_dark_theme(on):
    try:
        key = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        subprocess.run(["reg", "add", key, "/v", "AppsUseLightTheme", "/t", "REG_DWORD",
                        "/d", "0" if on else "1", "/f"], capture_output=True, timeout=6)
        u32 = ctypes.windll.user32
        buf = ctypes.create_unicode_buffer("ImmersiveColorPredicate")
        res = ctypes.c_ulong()
        u32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, buf, 0x0002, 1000, ctypes.byref(res))
    except Exception:
        pass

def get_weather():
    try:
        req = urllib.request.Request("https://wttr.in/Краснодар?format=%t|%C",
                                     headers={"User-Agent": "curl/8"})
        s = urllib.request.urlopen(req, timeout=6).read().decode("utf-8", "ignore").strip()
        parts = s.split("|")
        if len(parts) >= 1:
            temp = parts[0].strip().replace("+", "")
            desc = parts[1].strip() if len(parts) > 1 else ""
            return temp, desc
    except Exception:
        pass
    return None

def check_update():
    try:
        req = urllib.request.Request(UPDATE_URL, headers={"User-Agent": "Mozilla/5.0"})
        s = urllib.request.urlopen(req, timeout=8).read().decode("utf-8", "ignore")
    except Exception:
        return None
    m = re.search(r'VERSION\s*=\s*["\']([0-9.]+)["\']', s)
    if not m:
        return None
    if ver_tuple(m.group(1)) > ver_tuple(VERSION):
        return s
    return None

def install_update(code_text):
    me = os.path.abspath(sys.argv[0])
    try:
        tmp = os.path.join(DOWNLOADS, "nexora_update.pyw")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(code_text)
        data = open(tmp, "rb").read()
        open(me, "wb").write(data)
        subprocess.Popen([sys.executable, me])
        os._exit(0)
    except Exception:
        try: os.startfile(tmp)
        except Exception: pass
        os._exit(0)

def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def lighten(rgb, k=0.65):
    return tuple(int(c + (255 - c) * k) for c in rgb)

def make_glow(color, size=44):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size // 2
    rgb = hex_rgb(color)
    for i in range(10, 0, -1):
        r = max(2, int(size * 0.48 * i / 10))
        a = 12 + (10 - i) * 7
        d.ellipse([c - r, c - r, c + r, c + r], fill=rgb + (a,))
    d.ellipse([c - 6, c - 7, c + 6, c + 8], fill=(255, 255, 255, 240))
    d.ellipse([c - 4, c - 5, c + 4, c + 6], fill=lighten(rgb, 0.55) + (255,))
    d.ellipse([c - 2, c - 3, c + 2, c + 3], fill=(255, 255, 255, 255))
    return im

def make_cat():
    w, h = 92, 104
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    grey = (156, 148, 140)
    dark = (108, 100, 94)
    light = (212, 204, 196)
    pink = (232, 152, 158)
    d.ellipse([58, 66, 90, 96], outline=dark, width=6)  # tail
    d.rounded_rectangle([24, 56, 68, 100], radius=16, fill=grey)  # body
    for y in (66, 80, 94):
        d.rounded_rectangle([24, y - 4, 68, y], radius=4, fill=dark)
    d.ellipse([16, 10, 76, 64], fill=light)  # head
    d.polygon([(22, 26), (28, 4), (40, 18)], fill=light)
    d.polygon([(52, 18), (64, 4), (70, 26)], fill=light)
    d.polygon([(26, 24), (29, 10), (37, 19)], fill=pink)
    d.polygon([(55, 19), (63, 10), (66, 24)], fill=pink)
    for ex in (33, 55):
        d.ellipse([ex, 32, ex + 10, 44], fill=(74, 128, 88))
        d.ellipse([ex + 3, 33, ex + 5, 43], fill=(30, 30, 34))
        d.ellipse([ex + 7, 34, ex + 9, 36], fill=(255, 255, 255, 220))
    d.polygon([(42, 46), (50, 46), (46, 51)], fill=pink)
    d.arc([38, 48, 47, 57], start=20, end=120, fill=(90, 80, 76), width=2)
    d.arc([45, 48, 54, 57], start=60, end=160, fill=(90, 80, 76), width=2)
    for sx, dirs in ((14, 1), (78, -1)):
        for dy in (-6, 0, 6):
            d.line([(sx, 42 + dy), (sx + 14 * dirs, 40 + dy)], fill=(230, 226, 222, 200), width=2)
    for cheek in ((26, 46), (62, 46)):
        d.ellipse([cheek[0], cheek[1], cheek[0] + 6, cheek[1] + 4], fill=(240, 160, 160, 120))
    d.ellipse([30, 52, 42, 62], fill=light)  # paws
    d.ellipse([50, 52, 62, 62], fill=light)
    return im

def render_panel(W, H):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    grad = Image.new("RGB", (W, H))
    gd = ImageDraw.Draw(grad)
    top, bot = (48, 39, 58), (22, 18, 27)
    for y in range(H):
        t = y / H
        col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        gd.line([(0, y), (W, y)], fill=col)
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, W - 1, H - 1], radius=28, fill=255)
    img.paste(grad, (0, 0), mask)
    rope = (208, 188, 158)
    d = ImageDraw.Draw(img)
    bulbs = []
    palette = ["#ff5a5a", "#ffd23f", "#7bd75b", "#5aa7ff", "#ff7bd5", "#ffb257", "#63e0e0", "#c17bff"]
    x = 30; i = 0
    while x < W - 30:
        y = 14 + 6 * math.sin(math.pi * x / 90)
        d.line([(x, int(y)), (x, int(y) + 10)], fill=rope, width=2)
        bulbs.append((x, int(y) + 16, palette[i % len(palette)]))
        i += 1; x += 44
    x = 10; j = 3
    while x < H - 20:
        bulbs.append((14, x, palette[j % len(palette)])); x += 48; j += 1
        bulbs.append((W - 14, x, palette[(j + 3) % len(palette)])); x += 48; j += 1
    x = 36; k = 5
    pts = []
    while x < W - 36:
        pts.append((x, H - 26 + int(7 * math.sin(math.pi * x / 80))))
        x += 8
    d.line(pts, fill=rope, width=3, joint="curve")
    for p in pts[::6]:
        bulbs.append((p[0], p[1] + 14, palette[k % len(palette)]))
        k += 1
    for (bx, by, col) in bulbs:
        g = GLOW_CACHE.setdefault(col, make_glow(col))
        img.alpha_composite(g, (bx - g.width // 2, by - g.height // 2))
    cat = make_cat()
    img.alpha_composite(cat, (W - 210, H - 92))
    return img

GLOW_CACHE = {}

PANEL_W, PANEL_H = 880, 600
C_BG = "#221c28"; C_CARD = "#312838"; C_GREEN = "#28432f"; C_TEXT = "#f2eef5"; C_DIM = "#b6adc2"

class Island:
    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.toggles = {}
        self.vk_events = {}
        self.after_ids = []
        self.login()

    def later(self, ms, fn):
        aid = self.root.after(ms, fn)
        self.after_ids.append(aid)
        return aid

    def login(self):
        self.win = tk.Toplevel(self.root)
        self.win.title(APP_NAME)
        self.win.configure(bg=C_BG)
        self.win.geometry("320x220+%d+%d" % (self.root.winfo_screenwidth() // 2 - 160, self.root.winfo_screenheight() // 2 - 110))
        self.win.resizable(False, False)
        self.win.attributes("-topmost", True)
        pwd = str(CFG.get("password", "nexora"))
        tk.Label(self.win, text=APP_NAME, bg=C_BG, fg="#c17bff",
                 font=("Segoe UI", 22, "bold")).pack(pady=(28, 4))
        tk.Label(self.win, text="Введите пароль острова", bg=C_BG, fg=C_DIM,
                 font=("Segoe UI", 10)).pack()
        self.ent = tk.Entry(self.win, show="•", font=("Segoe UI", 13), justify="center",
                            bg=C_CARD, fg=C_TEXT, insertbackground=C_TEXT, relief="flat")
        self.ent.pack(pady=14, ipady=5, ipadx=8)
        self.msg = tk.Label(self.win, text="", bg=C_BG, fg="#ff7b7b", font=("Segoe UI", 9))
        self.msg.pack()
        def check(_e=None):
            if self.ent.get() == pwd:
                self.win.destroy()
                self.build()
            else:
                self.msg.config(text="Неверный пароль")
        tk.Button(self.win, text="Войти", command=check, bg="#5b4a7a", fg="white",
                  font=("Segoe UI", 10, "bold"), relief="flat", cursor="hand2").pack(ipadx=20)
        self.ent.bind("<Return>", check)
        self.ent.focus_set()

    def build(self):
        r = self.root
        r.overrideredirect(True)
        r.attributes("-topmost", True)
        try:
            r.attributes("-transparentcolor", "#010101")
        except Exception:
            pass
        sw = r.winfo_screenwidth()
        x, y = (sw - PANEL_W) // 2, 8
        if "pos_x" in CFG:
            x, y = CFG["pos_x"], CFG["pos_y"]
        r.geometry("%dx%d+%d+%d" % (PANEL_W, PANEL_H, x, y))
        r.configure(bg="#010101")
        self.canvas = tk.Canvas(r, width=PANEL_W, height=PANEL_H, bg="#010101", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.bg_img = ImageTk.PhotoImage(render_panel(PANEL_W, PANEL_H))
        self.canvas.create_image(0, 0, image=self.bg_img, anchor="nw")
        self.canvas.tag_bind("drag", "<ButtonPress-1>", self.drag_start)
        self.canvas.tag_bind("drag", "<B1-Motion>", self.drag_move)
        self.canvas.create_rectangle(0, 0, PANEL_W, 46, tags="drag", fill="", outline="")
        self.build_topbar()
        self.build_greeting()
        self.build_manage_card()
        self.build_right_cards()
        self.build_tools()
        self.build_footer()
        self.clock_tick()
        self.buffer_tick()
        self.weather_tick()
        threading.Thread(target=self.update_worker, daemon=True).start()
        r.mainloop()

    # ---------- layout helpers ----------
    def frame_at(self, x, y, w, h, bg):
        f = tk.Frame(self.root, bg=bg)
        self.canvas.create_window(x, y, window=f, width=w, height=h, anchor="nw")
        return f

    def circle_btn(self, parent, r, bg, glyph, cmd, fg="white", size=16):
        c = tk.Canvas(parent, width=r * 2, height=r * 2, bg=parent["bg"], highlightthickness=0, cursor="hand2")
        c.create_oval(2, 2, r * 2 - 2, r * 2 - 2, fill=bg, outline="")
        c.create_text(r, r, text=glyph, fill=fg, font=("Segoe UI", size, "bold"))
        if cmd:
            c.bind("<Button-1>", lambda e: cmd())
        return c

    def build_topbar(self):
        f = self.frame_at(20, 8, PANEL_W - 40, 34, C_BG)
        self.circle_btn(f, 16, "#f5f2f7", "⌂", lambda: None, fg="#312838", size=13).pack(side="left", padx=(4, 6))
        for glyph, cmd in (("♪", None), ("☀", lambda: self.set_toggle("dark", not self.toggles["dark"]["on"])),
                           ("▤", None), ("🖥", None), ("▦", None), ("☺", None)):
            b = self.circle_btn(f, 15, "#3a3044", glyph, cmd, size=12)
            b.pack(side="left", padx=3)
        self.circle_btn(f, 15, "#3a3044", "⚙", lambda: self.settings(), size=12).pack(side="left", padx=3)
        tk.Label(f, text="Главная", bg=C_BG, fg=C_TEXT, font=("Segoe UI", 13, "bold")).pack(side="left", padx=16)
        self.time_lbl = tk.Label(f, text="", bg=C_BG, fg=C_TEXT, font=("Segoe UI", 13, "bold"))
        self.time_lbl.pack(side="right", padx=14)
        self.time_lbl.bind("<Enter>", lambda e: self.show_clock_popup())
        self.time_lbl.bind("<Leave>", lambda e: self.schedule_clock_hide())

    def build_greeting(self):
        f = self.frame_at(26, 50, PANEL_W - 52, 36, C_BG)
        self.hello_lbl = tk.Label(f, text="Привет!", bg=C_BG, fg=C_TEXT, font=("Segoe UI", 19, "bold"))
        self.hello_lbl.pack(side="left")
        self.date_lbl = tk.Label(f, text="", bg=C_BG, fg=C_DIM, font=("Segoe UI", 11))
        self.date_lbl.pack(side="left", padx=10)
        tk.Label(f, text="✎ Настроить", bg=C_BG, fg=C_TEXT, font=("Segoe UI", 10),
                 cursor="hand2").pack(side="right", padx=6)
        f.winfo_children()[-1].bind("<Button-1>", lambda e: self.settings())

    def build_manage_card(self):
        f = self.frame_at(26, 96, 470, 380, C_CARD)
        tk.Label(f, text="УПРАВЛЕНИЕ", bg=C_CARD, fg=C_DIM,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=16, pady=(10, 4))
        row1 = tk.Frame(f, bg=C_CARD); row1.pack(pady=4)
        row2 = tk.Frame(f, bg=C_CARD); row2.pack(pady=4)
        self.add_toggle(row1, "Wi-Fi", "wifi", "#2f7bff")
        self.add_toggle(row1, "Bluetooth", "bt", "#8f8f9f")
        self.add_toggle(row1, "VPN", "vpn", "#38c56f")
        self.add_toggle(row1, "Тёмная тема", "dark", "#2f6bff")
        self.add_toggle(row2, "Не беспокоить", "dnd", "#8f8f9f")
        self.add_toggle(row2, "Микрофон", "mic", "#8f8f9f")
        self.add_toggle(row2, "Питание", "power", "#8f8f9f", cmd=self.power_menu)
        self.add_toggle(row2, "Ожидание", "wait", "#8f8f9f", cmd=self.waiting_mode)
        sf = tk.Frame(f, bg=C_CARD); sf.pack(pady=(14, 2), padx=12, fill="x")
        tk.Label(sf, text="🔊", bg=C_CARD, fg=C_TEXT, font=("Segoe UI", 11)).pack(side="left")
        self.vol = tk.Scale(sf, from_=0, to=100, orient="horizontal", showvalue=False,
                            bg=C_CARD, fg=C_TEXT, troughcolor="#221b2b", highlightthickness=0,
                            command=self.on_volume, length=200)
        self.vol.set(int(CFG.get("volume", 16)))
        self.vol.pack(side="left", padx=6)
        self.vol_pct = tk.Label(sf, text="%d%%" % self.vol.get(), bg=C_CARD, fg=C_DIM, font=("Segoe UI", 9))
        self.vol_pct.pack(side="left")
        bf = tk.Frame(f, bg=C_CARD); bf.pack(pady=(2, 10), padx=12, fill="x")
        tk.Label(bf, text="☀", bg=C_CARD, fg=C_TEXT, font=("Segoe UI", 11)).pack(side="left")
        self.bri = tk.Scale(bf, from_=0, to=100, orient="horizontal", showvalue=False,
                            bg=C_CARD, fg=C_TEXT, troughcolor="#221b2b", highlightthickness=0,
                            command=self.on_brightness, length=330)
        self.bri.set(100)
        self.bri.pack(side="left", padx=6)
        tk.Label(bf, text="100%", bg=C_CARD, fg=C_DIM, font=("Segoe UI", 9)).pack(side="left")

    def add_toggle(self, parent, title, key, color, cmd=None):
        cell = tk.Frame(parent, bg=C_CARD, width=112, height=104)
        cell.pack_propagate(False)
        cell.pack(side="left", padx=5)
        on = bool(CFG.get("tg_" + key, key in ("vpn", "dark")))
        if key == "wifi":
            st = wifi_state()
            on = st == "подключен"
        data = {"on": on, "color": color, "cmd": cmd}
        cv = tk.Canvas(cell, width=54, height=54, bg=C_CARD, highlightthickness=0, cursor="hand2")
        cv.pack(pady=(2, 0))
        ring = cv.create_oval(4, 4, 50, 50, fill=color if on else "#453c50", outline="")
        icon = cv.create_text(27, 27, text=TOGGLE_ICONS.get(key, "○"), fill="white", font=("Segoe UI", 15, "bold"))
        lb = tk.Label(cell, text=title, bg=C_CARD, fg=C_TEXT, font=("Segoe UI", 10))
        lb.pack()
        status = tk.Label(cell, text="", bg=C_CARD, fg=C_DIM, font=("Segoe UI", 8))
        status.pack()
        data.update(cv=cv, ring=ring, icon=icon, status=status, title=title)
        cv.bind("<Button-1>", lambda e: self.click_toggle(key))
        self.toggles[key] = data
        self.refresh_toggle(key)

    TOGGLE_ICONS = {"wifi": "≋", "bt": "ᛒ", "vpn": "✔", "dark": "☀", "dnd": "☾",
                    "mic": "🎙", "power": "⏻", "wait": "🖥"}

    def click_toggle(self, key):
        d = self.toggles[key]
        if d["cmd"]:
            d["cmd"]()
            return
        if key == "wifi":
            d["on"] = not d["on"]
            toggle_wifi(d["on"])
            self.later(1500, lambda: self.refresh_toggle("wifi"))
        elif key == "dark":
            d["on"] = not d["on"]
            set_dark_theme(d["on"])
        else:
            d["on"] = not d["on"]
        CFG["tg_" + key] = d["on"]
        save_cfg()
        self.refresh_toggle(key)

    def refresh_toggle(self, key):
        d = self.toggles.get(key)
        if not d:
            return
        color = d["color"] if d["on"] else "#453c50"
        d["cv"].itemconfig(d["ring"], fill=color)
        texts = {"wifi": ("Netcrazy-6333" if d["on"] else "Нет"),
                 "bt": "Нет", "vpn": ("Включён" if d["on"] else "Выключен"),
                 "dark": ("Вкл" if d["on"] else "Выкл"),
                 "dnd": ("Вкл" if d["on"] else "Выкл"),
                 "mic": ("Нет" if not d["on"] else "Вкл"),
                 "power": "Сон, выкл, тайм…", "wait": "Экран-часы"}
        d["status"].config(text=texts.get(key, ""))

    def on_volume(self, val):
        self.vol_pct.config(text="%s%%" % val)
        set_volume_by_keys(int(val))

    def on_brightness(self, val):
        threading.Thread(target=set_brightness, args=(int(val),), daemon=True).start()

    def power_menu(self):
        m = tk.Menu(self.root, tearoff=0, bg=C_CARD, fg=C_TEXT)
        def act(kind):
            if kind == "sleep":
                subprocess.Popen("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
            elif kind and self.confirm("Подтвердите", "Точно %s?" % kind):
                subprocess.Popen(["shutdown", "/r" if kind == "перезагрузка" else "/s", "/t", "1"])
        m.add_command(label="Сон", command=lambda: act("sleep"))
        m.add_command(label="Перезагрузка", command=lambda: act("перезагрузка"))
        m.add_command(label="Завершение работы", command=lambda: act("завершение работы"))
        m.tk_popup(*self.root.winfo_pointerxy())

    def confirm(self, title, text):
        w = tk.Toplevel(self.root, bg=C_BG)
        w.title(title); w.geometry("280x140"); w.resizable(False, False)
        w.attributes("-topmost", True)
        tk.Label(w, text=text, bg=C_BG, fg=C_TEXT, font=("Segoe UI", 11), wraplength=250).pack(pady=20)
        res = {"ok": False}
        def ok(): res["ok"] = True; w.destroy()
        def no(): w.destroy()
        bf = tk.Frame(w, bg=C_BG); bf.pack()
        tk.Button(bf, text="Да", command=ok, bg="#5b4a7a", fg="white", relief="flat").pack(side="left", padx=8, ipadx=10)
        tk.Button(bf, text="Нет", command=no, bg="#3a3044", fg=C_TEXT, relief="flat").pack(side="left", padx=8, ipadx=10)
        w.grab_set()
        self.root.wait_window(w)
        return res["ok"]

    def build_right_cards(self):
        f = self.frame_at(508, 96, PANEL_W - 534, 190, C_CARD)
        tk.Label(f, text="СЕЙЧАС ИГРАЕТ", bg=C_CARD, fg=C_DIM,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=14, pady=(10, 2))
        mid = tk.Frame(f, bg=C_CARD); mid.pack(fill="x", padx=14)
        self.circle_btn(mid, 20, "#453c50", "♪", None).pack(side="left", pady=8)
        info = tk.Frame(mid, bg=C_CARD); info.pack(side="left", padx=12)
        tk.Label(info, text="Ничего не играет", bg=C_CARD, fg=C_TEXT,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w")
        tk.Label(info, text="Включите музыку в любом плее…", bg=C_CARD, fg=C_DIM,
                 font=("Segoe UI", 9)).pack(anchor="w")
        ctr = tk.Frame(f, bg=C_CARD); ctr.pack(pady=6)
        for glyph, cmd in (("⏮", lambda: key_press(VK_PREV)), ("▶", lambda: webbrowser.open("https://music.yandex.ru")),
                           ("⏭", lambda: key_press(VK_NEXT))):
            self.circle_btn(ctr, 17, "#453c50", glyph, cmd, size=12).pack(side="left", padx=10)
        wf = self.frame_at(508, 296, PANEL_W - 534, 90, C_CARD)
        tk.Label(wf, text="🌙", bg=C_CARD, fg=C_TEXT, font=("Segoe UI", 20)).pack(side="left", padx=16)
        wbox = tk.Frame(wf, bg=C_CARD); wbox.pack(side="left")
        self.temp_lbl = tk.Label(wbox, text="—", bg=C_CARD, fg=C_TEXT, font=("Segoe UI", 17, "bold"))
        self.temp_lbl.pack(anchor="w")
        self.wdesc_lbl = tk.Label(wbox, text="Ясно · Краснодар", bg=C_CARD, fg=C_DIM, font=("Segoe UI", 9))
        self.wdesc_lbl.pack(anchor="w")

    def build_tools(self):
        f = self.frame_at(26, 396, PANEL_W - 52, 120, C_GREEN)
        tk.Label(f, text="ИНСТРУМЕНТЫ", bg=C_GREEN, fg="#cfe6d2",
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=14, pady=(8, 2))
        row = tk.Frame(f, bg=C_GREEN); row.pack()
        tools = [("Область", "🖼", self.tool_area), ("Весь экран", "🖥", self.tool_fullshot),
                 ("Текст", "📝", self.tool_text), ("Запись", "🔴", self.tool_record),
                 ("Телефон", "📱", self.tool_phone), ("Пипетка", "🎨", self.tool_picker),
                 ("Субтитры", "💬", self.tool_captions), ("Чистый текст", "🧹", self.tool_plain),
                 ("Поиск", "🔍", self.tool_search)]
        for title, glyph, cmd in tools:
            cell = tk.Frame(row, bg=C_GREEN, width=88)
            cell.pack(side="left", padx=2)
            self.circle_btn(cell, 20, TOOL_COLORS.get(title, "#3a3044"), glyph, cmd, size=13).pack()
            tk.Label(cell, text=title, bg=C_GREEN, fg="#dfe8df", font=("Segoe UI", 8)).pack()

    def build_footer(self):
        f = self.frame_at(26, 526, PANEL_W - 52, 58, C_CARD)
        tk.Label(f, text="БУФЕР", bg=C_CARD, fg=C_DIM, font=("Segoe UI", 9, "bold")).pack(side="left", padx=14)
        self.buf_lbl = tk.Label(f, text="—", bg="#221b2b", fg="#7ee2a8", font=("Consolas", 10),
                                width=14, anchor="w", padx=8)
        self.buf_lbl.pack(side="left", padx=8, pady=10, ipady=3)
        links = [("Я", "#fc3f1d", "https://ya.ru"), ("К", "#ff6600", "https://kinopoisk.ru"),
                 ("▶", "#ff0000", "https://youtube.com"), ("R", "#e60013", "https://roblox.com"),
                 ("M", "#7ac143", "https://minecraft.net"), ("+", "#453c50", None)]
        for glyph, color, url in links:
            self.circle_btn(f, 15, color, glyph,
                            (lambda u: (lambda: webbrowser.open(u)))(url) if url else self.add_link).pack(side="right", padx=4)

    # ---------- actions ----------
    def tool_area(self):
        win_combo(VK_SHIFT, VK_S)
    def tool_fullshot(self):
        try:
            os.makedirs(SHOT_DIR, exist_ok=True)
            name = time.strftime("снимок_%Y-%m-%d_%H-%M-%S.png")
            ImageGrab.grab().save(os.path.join(SHOT_DIR, name))
            self.flash("Скриншот сохранён: " + name)
        except Exception:
            self.flash("Не удалось сделать скриншот")
    def tool_text(self):
        subprocess.Popen(["notepad.exe"])
    def tool_record(self):
        win_combo(VK_G)
    def tool_phone(self):
        try:
            os.startfile("ms-phone:")
        except Exception:
            self.flash("Приложение «Связь с телефоном» не найдено")
    def tool_picker(self):
        try:
            u32 = ctypes.windll.user32
            class PT(ctypes.Structure):
                _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
            p = PT(); u32.GetCursorPos(ctypes.byref(p))
            col = ImageGrab.grab().getpixel((p.x, p.y))
            hexc = "#%02x%02x%02x" % col[:3]
            w = tk.Toplevel(self.root, bg=C_BG); w.geometry("220x120"); w.resizable(False, False)
            w.attributes("-topmost", True)
            tk.Label(w, text="Цвет под курсором", bg=C_BG, fg=C_TEXT, font=("Segoe UI", 10)).pack(pady=8)
            sw = tk.Canvas(w, width=120, height=30, bg=hexc, highlightthickness=0); sw.pack()
            tk.Label(w, text=hexc, bg=C_BG, fg="#7ee2a8", font=("Consolas", 11)).pack(pady=6)
            self.root.clipboard_clear(); self.root.clipboard_append(hexc)
        except Exception:
            self.flash("Пипетка не сработала")
    def tool_captions(self):
        win_combo(VK_CTRL, VK_L)
    def tool_plain(self):
        try:
            text = self.root.clipboard_get()
        except Exception:
            text = ""
        clean = "\n".join(line.strip() for line in text.splitlines())
        self.root.clipboard_clear(); self.root.clipboard_append(clean)
        self.flash("Текст очищен от форматирования")
    def tool_search(self):
        webbrowser.open("https://yandex.ru/search/?text=")

    def add_link(self):
        self.flash("Скажи мне адрес сайта — и я добавлю кнопку")

    def waiting_mode(self):
        w = tk.Toplevel(self.root, bg="black")
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        w.geometry("%dx%d+0+0" % (self.root.winfo_screenwidth(), self.root.winfo_screenheight()))
        lbl = tk.Label(w, text="", bg="black", fg="white", font=("Segoe UI", 160, "bold"))
        lbl.pack(expand=True)
        def tick():
            if not w.winfo_exists():
                return
            lbl.config(text=time.strftime("%H:%M"))
            aid = w.after(1000, tick)
            self.after_ids.append(aid)
        tick()
        for seq in ("<Button-1>", "<Key>", "<Escape>", "<Motion>"):
            w.bind(seq, lambda e: w.destroy())

    def flash(self, text):
        w = tk.Toplevel(self.root, bg=C_CARD)
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        px = self.root.winfo_x() + 40
        py = self.root.winfo_y() + PANEL_H - 80
        w.geometry("+%d+%d" % (px, py))
        tk.Label(w, text=text, bg=C_CARD, fg=C_TEXT, font=("Segoe UI", 10), padx=14, pady=8).pack()
        w.after(2600, w.destroy)

    # ---------- clock popup ----------
    def show_clock_popup(self):
        try:
            if getattr(self, "_clock_pop", None) and self._clock_pop.winfo_exists():
                return
        except Exception:
            pass
        self.root.after_cancel(self._clock_hide_id) if getattr(self, "_clock_hide_id", None) else None
        self._clock_hide_id = None
        w = tk.Toplevel(self.root, bg="#241d31")
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        px = self.root.winfo_x() + PANEL_W - 230
        py = self.root.winfo_y() + 44
        w.geometry("+%d+%d" % (px, py))
        big = tk.Label(w, text="", bg="#241d31", fg="#ffffff", font=("Segoe UI", 46, "bold"))
        big.pack(padx=26, pady=(16, 0))
        sub = tk.Label(w, text="", bg="#241d31", fg="#b9a8d8", font=("Segoe UI", 11))
        sub.pack(padx=26, pady=(0, 16))
        self._clock_pop = w
        self._clock_big = big
        self._clock_sub = sub
        def tick():
            if not w.winfo_exists():
                return
            now = time.localtime()
            wd = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"][now.tm_wday]
            big.config(text=time.strftime("%H:%M", now))
            sub.config(text="%s, %d %s · секунда %02d" % (wd, now.tm_mday, MONTHS[now.tm_mon - 1], now.tm_sec))
            aid = w.after(1000, tick)
            self.after_ids.append(aid)
        tick()

    def schedule_clock_hide(self):
        if getattr(self, "_clock_hide_id", None):
            return
        def do_hide():
            self._clock_hide_id = None
            try:
                pop = getattr(self, "_clock_pop", None)
                if pop and pop.winfo_exists():
                    if self.time_lbl.winfo_containing(pop.winfo_pointerx(), pop.winfo_pointery()) is self.time_lbl:
                        return  # курсор вернулся на часы
                    pop.destroy()
            except Exception:
                pass
        self._clock_hide_id = self.root.after(450, do_hide)

    # ---------- ticks ----------
    def clock_tick(self):
        now = time.localtime()
        self.time_lbl.config(text=time.strftime("%H:%M", now))
        wd = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"][now.tm_wday]
        h = now.tm_hour
        part = "Доброй ночи" if h < 6 else "Доброе утро" if h < 12 else "Добрый день" if h < 18 else "Добрый вечер"
        if not getattr(self, "_greet_done", False):
            self.hello_lbl.config(text="Привет!")
            self.date_lbl.config(text="%s · %s, %d %s" % (part, wd, now.tm_mday, MONTHS[now.tm_mon - 1]))
            self._greet_done = True
        self.later(30000, self.clock_tick)

    def buffer_tick(self):
        try:
            text = self.root.clipboard_get().strip().replace("\n", " ")
        except Exception:
            text = ""
        self.buf_lbl.config(text=(text[:26] + "…") if len(text) > 27 else (text or "—"))
        self.later(2000, self.buffer_tick)

    def weather_tick(self):
        def work():
            res = get_weather()
            self.root.after(0, lambda: self.apply_weather(res))
        threading.Thread(target=work, daemon=True).start()
        self.later(600000, self.weather_tick)

    def apply_weather(self, res):
        if res:
            self.temp_lbl.config(text=res[0])
            if res[1]:
                self.wdesc_lbl.config(text="%s · Краснодар" % res[1])

    def update_worker(self):
        while True:
            data = check_update()
            if data:
                self.root.after(0, lambda: self.offer_update(data))
            time.sleep(300)

    def offer_update(self, data):
        if getattr(self, "_update_shown", False) or not self.root.winfo_exists():
            return
        self._update_shown = True
        w = tk.Toplevel(self.root, bg=C_BG)
        w.title("Обновление острова")
        w.geometry("320x160"); w.resizable(False, False)
        w.attributes("-topmost", True)
        tk.Label(w, text="🌟 Доступна новая версия острова!", bg=C_BG, fg=C_TEXT,
                 font=("Segoe UI", 11, "bold")).pack(pady=16)
        def install():
            w.destroy()
            install_update(data)
        def later():
            w.destroy()
            self._update_shown = False
        bf = tk.Frame(w, bg=C_BG); bf.pack()
        tk.Button(bf, text="Установить", command=install, bg="#38c56f", fg="white",
                  font=("Segoe UI", 10, "bold"), relief="flat").pack(side="left", padx=8, ipadx=12)
        tk.Button(bf, text="Позже", command=later, bg="#3a3044", fg=C_TEXT, relief="flat").pack(side="left", padx=8, ipadx=12)

    def settings(self):
        w = tk.Toplevel(self.root, bg=C_BG)
        w.title("Настройки NEXORA")
        w.geometry("340x330"); w.resizable(False, False)
        w.attributes("-topmost", True)
        tk.Label(w, text="Настройки острова", bg=C_BG, fg=C_TEXT, font=("Segoe UI", 14, "bold")).pack(pady=10)
        pw = tk.Frame(w, bg=C_BG); pw.pack(fill="x", padx=20)
        tk.Label(pw, text="Новый пароль:", bg=C_BG, fg=C_DIM, font=("Segoe UI", 10)).pack(anchor="w")
        e1 = tk.Entry(pw, show="•", bg=C_CARD, fg=C_TEXT, insertbackground=C_TEXT, relief="flat")
        e1.pack(fill="x", pady=4, ipady=3)
        tk.Label(pw, text="Повторите:", bg=C_BG, fg=C_DIM, font=("Segoe UI", 10)).pack(anchor="w")
        e2 = tk.Entry(pw, show="•", bg=C_CARD, fg=C_TEXT, insertbackground=C_TEXT, relief="flat")
        e2.pack(fill="x", pady=4, ipady=3)
        info = tk.Label(w, text="", bg=C_BG, fg="#7ee2a8", font=("Segoe UI", 9)); info.pack()
        def chpwd():
            if e1.get() and e1.get() == e2.get():
                CFG["password"] = e1.get(); save_cfg()
                info.config(text="Пароль изменён ✔", fg="#7ee2a8")
            else:
                info.config(text="Пароли не совпадают", fg="#ff7b7b")
        tk.Button(w, text="Сменить пароль", command=chpwd, bg="#5b4a7a", fg="white",
                  relief="flat", font=("Segoe UI", 10)).pack(pady=8, ipadx=10)
        def reset_pos():
            CFG.pop("pos_x", None); CFG.pop("pos_y", None); save_cfg()
            sw = self.root.winfo_screenwidth()
            self.root.geometry("+%d+8" % ((sw - PANEL_W) // 2))
            info.config(text="Позиция сброшена", fg="#7ee2a8")
        tk.Button(w, text="Вернуть остров наверх по центру", command=reset_pos, bg="#3a3044",
                  fg=C_TEXT, relief="flat", font=("Segoe UI", 10)).pack(ipadx=8)
        def manual_check():
            info.config(text="Проверяю обновления…", fg=C_DIM)
            def work():
                data = check_update()
                self.root.after(0, lambda: info.config(
                    text="Обновление найдено!" if data else "Установлена последняя версия",
                    fg="#7ee2a8"))
                if data:
                    self.root.after(0, lambda: self.offer_update(data))
            threading.Thread(target=work, daemon=True).start()
        tk.Button(w, text="Проверить обновления", command=manual_check, bg="#3a3044",
                  fg=C_TEXT, relief="flat", font=("Segoe UI", 10)).pack(pady=8, ipadx=8)
        tk.Label(w, text="Версия %s" % VERSION, bg=C_BG, fg=C_DIM, font=("Segoe UI", 9)).pack(side="bottom", pady=10)
        tk.Button(w, text="Выход из острова", command=self.quit_all, bg="#7a3a3a", fg="white",
                  relief="flat", font=("Segoe UI", 10)).pack(side="bottom", pady=4, ipadx=8)

    def quit_all(self):
        self.root.destroy()
        os._exit(0)

    # ---------- drag ----------
    def drag_start(self, e):
        self._dx, self._dy = e.x, e.y
    def drag_move(self, e):
        nx = self.root.winfo_x() + e.x - self._dx
        ny = self.root.winfo_y() + e.y - self._dy
        if self._dy <= 46:
            self.root.geometry("+%d+%d" % (nx, ny))
            CFG["pos_x"], CFG["pos_y"] = nx, ny
            save_cfg()

MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня",
          "июля", "августа", "сентября", "октября", "ноября", "декабря"]

TOOL_COLORS = {"Область": "#2f7bff", "Весь экран": "#7a5cff", "Текст": "#b58f2a",
               "Запись": "#c04f3a", "Телефон": "#2f9e4f", "Пипетка": "#a04f6e",
               "Субтитры": "#b0a02f", "Чистый текст": "#2f9ea0", "Поиск": "#6a6a7a"}

if __name__ == "__main__":
    Island()
