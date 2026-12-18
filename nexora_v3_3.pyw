# -*- coding: utf-8 -*-
# NEXORA Island v3.3 — плавающая панель + онлайн-обновление с GitHub
import tkinter as tk
from tkinter import messagebox
import subprocess, threading, re, os, sys, time, datetime, json, shutil, ctypes, urllib.request

VER = "3.3"
APP = "nexora"
GITHUB_RAW = "https://raw.githubusercontent.com/gbfc7944-del/-/main/nexora_v3_2.pyw"

def desktop():
    return os.path.join(os.path.expanduser("~"), "Desktop")

def downloads():
    return os.path.join(os.path.expanduser("~"), "Downloads")

CFG_PATH = os.path.join(desktop(), "nexora_config.json")

def load_cfg():
    try:
        with open(CFG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def save_cfg(cfg):
    try:
        with open(CFG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False)
    except Exception:
        pass

CFG = load_cfg()
if not CFG:
    CFG = {"password": "nexora", "volume": 16, "installed": VER}
    save_cfg(CFG)

def single_instance():
    k32 = ctypes.windll.kernel32
    k32.CreateMutexW(None, False, "NEXORA_ISLAND_MUTEX_V3")
    if k32.GetLastError() == 183:
        r = tk.Tk(); r.withdraw()
        messagebox.showinfo("NEXORA", "Остров уже запущен - он где-то на экране")
        r.destroy(); sys.exit(0)

single_instance()

WD = ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"]
MON = ["января","февраля","марта","апреля","мая","июня","июля","августа","сентября","октября","ноября","декабря"]
def ru_date(dt):
    return "%s, %d %s" % (WD[dt.weekday()], dt.day, MON[dt.month - 1])
def day_part(h):
    if 5 <= h < 12: return "Доброе утро"
    if 12 <= h < 18: return "Добрый день"
    if 18 <= h < 24: return "Добрый вечер"
    return "Доброй ночи"

def run_async(cmd, cb=None, timeout=25):
    def work():
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                               creationflags=0x08000000)
            res = (p.stdout or "") + (p.stderr or "")
        except Exception:
            res = ""
        if cb and panel is not None:
            panel.after(0, lambda: cb(res))
    threading.Thread(target=work, daemon=True).start()

def wifi_ssid():
    try:
        p = subprocess.run(["netsh", "wlan", "show", "interfaces"],
                           capture_output=True, text=True, timeout=15, creationflags=0x08000000)
        m = re.search(r"\n\s+SSID\s*:\s*(\S.+)", p.stdout)
        return m.group(1).strip() if m else None
    except Exception:
        return None

def reg_get(path, name):
    try:
        p = subprocess.run(["reg", "query", path, "/v", name],
                           capture_output=True, text=True, timeout=10, creationflags=0x08000000)
        m = re.search(r"REG_(DWORD|SZ)\s+(0x[0-9a-fA-F]+|\S+)", p.stdout)
        return m.group(2) if m else None
    except Exception:
        return None

def reg_set(path, name, typ, val):
    run_async(["reg", "add", path, "/v", name, "/t", typ, "/d", val, "/f"], timeout=10)

PERS = r"HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Themes\Personalize"
DND_KEY = r"HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Notifications\Settings"
MIC_KEY = r"HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone"

def theme_is_dark():
    v = reg_get(PERS, "AppsUseLightTheme")
    return (v == "0x0") if v else True

def set_theme(dark):
    reg_set(PERS, "AppsUseLightTheme", "REG_DWORD", "0" if dark else "1")

def dnd_on():
    v = reg_get(DND_KEY, "NOC_GLOBAL_SETTING_TOASTS_ENABLED")
    return v == "0x0"

def set_dnd(on):
    reg_set(DND_KEY, "NOC_GLOBAL_SETTING_TOASTS_ENABLED", "REG_DWORD", "0" if on else "1")

def mic_blocked():
    v = reg_get(MIC_KEY, "Value")
    return (v is not None and v.lower().endswith("deny"))

def set_mic(block):
    reg_set(MIC_KEY, "Value", "REG_SZ", "Deny" if block else "Allow")

winmm = ctypes.windll.winmm
def set_volume(p):
    v = int(max(0, min(100, p)) / 100.0 * 0xFFFF)
    winmm.waveOutSetVolume(0xFFFFFFFF, v | (v << 16))

def set_brightness(p):
    def work():
        try:
            subprocess.run(["powershell", "-NoProfile", "-Command",
                            "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods)"
                            ".WmiSetBrightness(1,%d)" % int(p)],
                           capture_output=True, timeout=15, creationflags=0x08000000)
        except Exception:
            pass
    threading.Thread(target=work, daemon=True).start()

def bt_work(on, cb):
    def work():
        verb = "Enable" if on else "Disable"
        cmd = ("Get-PnpDevice -Class Bluetooth | Where-Object {$_.Status -eq 'OK'} | "
               + verb + "-PnpDevice -Confirm:$false")
        try:
            p = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                               capture_output=True, text=True, timeout=30, creationflags=0x08000000)
            err = (p.stderr or "").strip()
        except Exception:
            err = "fail"
        if panel is not None:
            panel.after(0, lambda: cb(not err))
    threading.Thread(target=work, daemon=True).start()

def bt_status():
    def work():
        try:
            p = subprocess.run(["powershell", "-NoProfile", "-Command",
                                "(Get-PnpDevice -Class Bluetooth | Where-Object {$_.Status -eq 'OK'}).Count"],
                               capture_output=True, text=True, timeout=20, creationflags=0x08000000)
            n = (p.stdout or "").strip()
        except Exception:
            n = ""
        if panel is not None:
            panel.after(0, lambda: set_tile("bt", "Вкл" if (n and n not in ("0", "")) else "Нет"))
    threading.Thread(target=work, daemon=True).start()

def fetch_weather(cb):
    def work():
        try:
            req = urllib.request.Request("https://wttr.in/Краснодар?format=%t|%C",
                                         headers={"User-Agent": "curl"})
            with urllib.request.urlopen(req, timeout=12) as r:
                data = r.read().decode("utf-8", "ignore")
            parts = data.split("|")
            t = parts[0].strip() if parts else ""
            c = parts[1].strip() if len(parts) > 1 else ""
            res = (t, c)
        except Exception:
            res = None
        if panel is not None:
            panel.after(0, lambda: cb(res))
    threading.Thread(target=work, daemon=True).start()

def screenshot():
    def work():
        try:
            from PIL import ImageGrab
            folder = os.path.join(desktop(), "Скриншоты NEXORA")
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, "snip_%s.png" % datetime.datetime.now().strftime("%H%M%S"))
            ImageGrab.grab().save(path)
            panel.after(0, lambda: flash_msg("Скриншот сохранён в «Скриншоты NEXORA»"))
        except Exception:
            panel.after(0, lambda: flash_msg("Нужен модуль Pillow для скриншотов"))
    threading.Thread(target=work, daemon=True).start()

def check_updates():
    try:
        best = None
        for fn in os.listdir(downloads()):
            m = re.match(r"nexora_v(\d+)_(\d+)\.pyw", fn, re.I)
            if m:
                vt = (int(m.group(1)), int(m.group(2)))
                if best is None or vt > best[0]:
                    best = (vt, fn)
        installed = tuple(int(x) for x in CFG.get("installed", VER).split("."))
        if best and best[0] > installed and best[1] != os.path.basename(os.path.abspath(__file__)):
            offer_update(best[1])
    except Exception:
        pass

def offer_update(fname):
    win = tk.Toplevel(); win.overrideredirect(True); win.configure(bg="#101014")
    sw = panel.winfo_screenwidth(); sh = panel.winfo_screenheight()
    win.geometry("+%d+%d" % (sw // 2 - 220, sh // 2 - 120))
    tk.Label(win, text="Обновить остров?", bg="#101014", fg="white",
             font=("Segoe UI", 15, "bold")).pack(padx=24, pady=(20, 6))
    tk.Label(win, text="Найден файл " + fname + "\nв папке «Загрузки».",
             bg="#101014", fg="#9aa0b0", font=("Segoe UI", 11), justify="center").pack(padx=24, pady=4)
    row = tk.Frame(win, bg="#101014"); row.pack(pady=16)
    def install():
        src = os.path.join(downloads(), fname)
        dst = os.path.abspath(__file__)
        try:
            shutil.copy(src, dst)
            mm = re.search(r"nexora_v(\d+)_(\d+)", fname)
            CFG["installed"] = "%s.%s" % (mm.group(1), mm.group(2))
            save_cfg(CFG)
            try: os.remove(src)
            except Exception: pass
            subprocess.Popen([sys.executable, dst])
            root.destroy(); sys.exit(0)
        except Exception as e:
            messagebox.showerror("NEXORA", "Не получилось: " + str(e))
    tk.Button(row, text="Установить", command=install, bg="#2f6fed", fg="white",
              font=("Segoe UI", 12, "bold"), relief="flat", padx=14, pady=6, cursor="hand2").pack(side="left", padx=6)
    def later():
        win.destroy(); root.deiconify(); root.lift(); root.focus_force()
    tk.Button(row, text="Позже", command=later, bg="#26262e", fg="white",
              font=("Segoe UI", 12), relief="flat", padx=14, pady=6, cursor="hand2").pack(side="left", padx=6)
    root.withdraw()


def check_updates_online():
    try:
        req = urllib.request.Request(GITHUB_RAW, headers={"User-Agent": "NEXORA-island"})
        with urllib.request.urlopen(req, timeout=12) as r:
            data = r.read().decode("utf-8", "ignore")
        m = re.search(r'VER\s*=\s*"(\d+)\.(\d+)"', data)
        if not m:
            return
        remote = (int(m.group(1)), int(m.group(2)))
        installed = tuple(int(x) for x in str(CFG.get("installed", VER)).split("."))
        if remote > installed:
            fname = "nexora_v%d_%d.pyw" % remote
            path = os.path.join(downloads(), fname)
            with open(path, "w", encoding="utf-8") as f:
                f.write(data)
            panel.after(0, lambda: offer_update(fname))
    except Exception:
        pass

def online_loop():
    threading.Thread(target=check_updates_online, daemon=True).start()
    panel.after(300000, online_loop)

def ask_password(on_ok):
    w = tk.Tk(); w.title("NEXORA"); w.configure(bg="#141018"); w.overrideredirect(True)
    sw = w.winfo_screenwidth(); sh = w.winfo_screenheight()
    w.geometry("%dx%d+%d+%d" % (360, 260, sw // 2 - 180, sh // 2 - 130))
    tk.Label(w, text="NEXORA", bg="#141018", fg="white", font=("Segoe UI", 22, "bold")).pack(pady=(36, 4))
    tk.Label(w, text="Введите пароль", bg="#141018", fg="#8f95a5", font=("Segoe UI", 11)).pack()
    e = tk.Entry(w, show="*", font=("Segoe UI", 16), bg="#1e1a24", fg="white",
                 insertbackground="white", relief="flat", justify="center")
    e.pack(pady=14, ipady=8, ipadx=20)
    lbl = tk.Label(w, text="", bg="#141018", font=("Segoe UI", 10))
    lbl.pack()
    def try_(_ev=None):
        if e.get() == CFG.get("password", "nexora"):
            w.destroy(); on_ok()
        else:
            lbl.config(text="Неверный пароль", fg="#ff6b6b")
    tk.Button(w, text="Войти", command=try_, bg="#2f6fed", fg="white", relief="flat",
              font=("Segoe UI", 12, "bold"), padx=22, pady=6, cursor="hand2").pack(pady=8)
    e.bind("<Return>", try_); e.focus_force()
    w.mainloop()

root = None
panel = None
tiles = {}
sliders = {}

GAR = ["#ff4d4f", "#ffd83d", "#3ddc84", "#4d9fff", "#ff6ec7", "#8a5cff", "#ff9f43", "#00e5ff"]

C_PANEL = "#2b1c1e"
C_CARD  = "#3a2528"
C_GREEN = "#1d4a36"
C_ACC   = "#2f6fed"

def flash_msg(txt):
    if panel is not None:
        messagebox.showinfo("NEXORA", txt)
        root.lift(); root.focus_force()

def set_tile(key, status, on_color=None):
    entry = tiles[key]
    entry[1].config(text=status)
    if on_color is not None:
        entry[3] = on_color
    entry[0].itemconfig(entry[2], fill=entry[3])

def on_tile(key):
    if key == "wifi":
        set_tile("wifi", "переключаю...", "#5a5a66")
        def work():
            ssid = wifi_ssid()
            if ssid:
                CFG["wifi_ssid"] = ssid; save_cfg(CFG)
                run_async(["netsh", "wlan", "disconnect"], timeout=15)
                panel.after(0, lambda: set_tile("wifi", "Нет", "#5a5a66"))
            else:
                target = CFG.get("wifi_ssid")
                if target:
                    def cb(res):
                        s = wifi_ssid()
                        set_tile("wifi", s or "Ошибка", C_ACC if s else "#5a5a66")
                    run_async(["netsh", "wlan", "connect", "name=" + target], cb, timeout=20)
                else:
                    panel.after(0, lambda: set_tile("wifi", "Нет сети в памяти", "#5a5a66"))
        threading.Thread(target=work, daemon=True).start()

    elif key == "bt":
        cur_on = tiles["bt"][3] != "#5a5a66"
        set_tile("bt", "переключаю...", "#5a5a66")
        def done(ok):
            if ok:
                set_tile("bt", "Вкл" if (not cur_on) else "Нет", C_ACC if not cur_on else "#5a5a66")
                bt_status()
            else:
                set_tile("bt", "нужен админ", "#5a5a66")
        bt_work(not cur_on, done)

    elif key == "vpn":
        run_async(["cmd", "/c", "start", "", "ms-settings:network-vpn"])

    elif key == "theme":
        dark = not theme_is_dark()
        set_tile("theme", "переключаю...", "#5a5a66")
        def work():
            set_theme(dark)
            panel.after(800, lambda: set_tile("theme", "Вкл" if dark else "Выкл", C_ACC if dark else "#5a5a66"))
        threading.Thread(target=work, daemon=True).start()

    elif key == "dnd":
        on = not dnd_on()
        set_tile("dnd", "переключаю...", "#5a5a66")
        def work():
            set_dnd(on)
            panel.after(600, lambda: set_tile("dnd", "Вкл" if on else "Выкл", C_ACC if on else "#5a5a66"))
        threading.Thread(target=work, daemon=True).start()

    elif key == "mic":
        block = not mic_blocked()
        set_tile("mic", "переключаю...", "#5a5a66")
        def work():
            set_mic(block)
            panel.after(600, lambda: set_tile("mic", "Заблок." if block else "Разреш.", C_ACC if block else "#5a5a66"))
        threading.Thread(target=work, daemon=True).start()

    elif key == "power":
        pm = tk.Toplevel(root); pm.overrideredirect(True); pm.configure(bg="#1c1214")
        pm.geometry("+%d+%d" % (root.winfo_x() + 300, root.winfo_y() + 420))
        def act(kind):
            pm.destroy()
            if messagebox.askyesno("NEXORA", "Точно выполнить: " + kind + "?"):
                if kind == "Сон":
                    subprocess.Popen("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
                elif kind == "Перезагрузка":
                    subprocess.Popen(["shutdown", "/r", "/t", "0"])
                else:
                    subprocess.Popen(["shutdown", "/s", "/t", "0"])
        for k in ["Сон", "Перезагрузка", "Выключение"]:
            tk.Button(pm, text=k, command=lambda k=k: act(k), bg="#2a1c20", fg="white",
                      relief="flat", font=("Segoe UI", 11), padx=18, pady=4, cursor="hand2").pack(padx=12, pady=4)
        pm.bind("<Escape>", lambda e: pm.destroy())
        pm.focus_force()

    elif key == "wait":
        waiting_mode()

def waiting_mode():
    w = tk.Toplevel(root); w.overrideredirect(True); w.configure(bg="#050508")
    w.geometry("%dx%d+0+0" % (root.winfo_screenwidth(), root.winfo_screenheight()))
    w.attributes("-topmost", True)
    big = tk.Label(w, text="", bg="#050508", fg="#e8e8f0", font=("Consolas", 130, "bold"))
    big.place(relx=0.5, rely=0.5, anchor="center")
    sub = tk.Label(w, text="", bg="#050508", fg="#6a7186", font=("Segoe UI", 18))
    sub.place(relx=0.5, rely=0.66, anchor="center")
    def tick():
        if not w.winfo_exists():
            return
        now = datetime.datetime.now()
        big.config(text=now.strftime("%H:%M"))
        sub.config(text=ru_date(now).capitalize())
        w.after(1000, tick)
    tick()
    def back(e=None):
        w.destroy(); root.deiconify(); root.lift(); root.focus_force()
    w.bind("<Button-1>", back); w.bind("<Escape>", back)
    w.focus_force()

def open_settings():
    s = tk.Toplevel(root); s.overrideredirect(True); s.configure(bg="#1c1214")
    sw = root.winfo_screenwidth(); sh = root.winfo_screenheight()
    s.geometry("%dx%d+%d+%d" % (380, 300, sw // 2 - 190, sh // 2 - 150))
    tk.Label(s, text="Настройки NEXORA", bg="#1c1214", fg="white",
             font=("Segoe UI", 15, "bold")).pack(pady=(20, 8))
    e = tk.Entry(s, show="*", font=("Segoe UI", 12), bg="#2a1c20", fg="white",
                 insertbackground="white", relief="flat", justify="center")
    e.pack(pady=6, ipady=6, ipadx=12)
    def savepw():
        if len(e.get()) >= 4:
            CFG["password"] = e.get(); save_cfg(CFG)
            messagebox.showinfo("NEXORA", "Пароль обновлён")
        s.destroy(); root.lift(); root.focus_force()
    tk.Label(s, text="Новый пароль (4+ символов):", bg="#1c1214", fg="#c9bfc2",
             font=("Segoe UI", 10)).pack()
    tk.Button(s, text="Сохранить", command=savepw, bg=C_ACC, fg="white", relief="flat",
              font=("Segoe UI", 11, "bold"), padx=14, pady=5, cursor="hand2").pack(pady=8)
    def close_s(e=None):
        s.destroy(); root.lift(); root.focus_force()
    s.bind("<Escape>", close_s)
    s.focus_force()

def show_clipboard():
    try:
        txt = root.clipboard_get()
    except Exception:
        txt = ""
    flash_msg("В буфере: " + (txt[:80] if txt else "пусто"))

def build_panel():
    global root, panel
    root = tk.Tk()
    root.title("NEXORA Island")
    root.overrideredirect(True)
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    PW = min(1060, int(sw * 0.74)); PH = min(760, int(sh * 0.80))
    x, y = int(sw * 0.055), max(10, int(sh * 0.02))
    root.geometry("%dx%d+%d+%d" % (PW, PH, x, y))
    root.configure(bg="#010101")
    root.attributes("-topmost", True)
    try: root.attributes("-transparentcolor", "#010101")
    except Exception: pass

    cv = tk.Canvas(root, width=PW, height=PH, bg="#010101", highlightthickness=0)
    cv.pack()
    panel = cv

    G = 16
    r = 26
    pts = [(G+r, G), (PW-G-r, G), (PW-G, G+r), (PW-G, PH-G-r), (PW-G-r, PH-G),
           (G+r, PH-G), (G, PH-G-r), (G, G+r)]
    cv.create_polygon(pts, smooth=True, fill=C_PANEL, outline="#4a2f33", width=2)

    step = 30
    gi = [0]
    def dot(cx, cy):
        c = GAR[gi[0] % len(GAR)]
        cv.create_oval(cx-4, cy-4, cx+4, cy+4, fill=c, outline=c)
        gi[0] += 1
    for cx in range(G+14, PW-G-8, step):
        dot(cx, G+2); dot(PW - cx, PH-G-2)
    for cy in range(G+34, PH-G-14, step):
        dot(G+2, cy); dot(PW-G-2, PH - cy + 14)
    cv.create_text(PW - G - 46, PH - G - 4, text="\U0001F431", font=("Segoe UI Emoji", 20))
    cv.create_text(PW - G - 46, PH - G + 14, text="nyaa", font=("Segoe UI", 8), fill="#c9bfc2")

    inner = tk.Frame(cv, bg=C_PANEL)
    cv.create_window(G + 18, G + 14, window=inner, anchor="nw",
                     width=PW - 2 * G - 36, height=PH - 2 * G - 28)

    top = tk.Frame(inner, bg=C_PANEL)
    top.pack(fill="x", padx=10, pady=(2, 6))

    def start_drag(e):
        root.dx, root.dy = e.x, e.y
    def do_drag(e):
        root.geometry("+%d+%d" % (root.winfo_x() + e.x - root.dx, root.winfo_y() + e.y - root.dy))
    top.bind("<Button-1>", start_drag); top.bind("<B1-Motion>", do_drag)

    tk.Label(top, text="\u2302", bg="white", fg="#5b3a3f", font=("Segoe UI", 13, "bold"),
             width=2, cursor="hand2").pack(side="left", ipadx=4, ipady=3)
    for ic, act in [("\U0001F3B5", lambda: os.startfile("https://music.yandex.ru")),
                    ("\u2600", lambda: flash_msg("Яркость - ползунок ниже")),
                    ("\U0001F4CB", lambda: show_clipboard()),
                    ("\U0001F5A5", lambda: run_async(["cmd", "/c", "start", "", "ms-settings:display"])),
                    ("\u25A6", lambda: run_async(["cmd", "/c", "start", "", "ms-settings:appsfeatures"])),
                    ("\U0001F465", lambda: flash_msg("Раздел Люди в разработке")),
                    ("\u2699", lambda: open_settings())]:
        b = tk.Label(top, text=ic, bg=C_PANEL, fg="#e8dfe2", font=("Segoe UI", 11, "bold"), cursor="hand2")
        b.pack(side="left", padx=6, ipadx=4)
        b.bind("<Button-1>", lambda e, a=act: a())

    tk.Label(top, text="Главная", bg=C_PANEL, fg="white", font=("Segoe UI", 14, "bold")).pack(side="left", padx=10)

    clock_lbl = tk.Label(top, text="18:49", bg=C_PANEL, fg="white", font=("Segoe UI", 12, "bold"))
    clock_lbl.pack(side="right", padx=(0, 8))
    xbtn = tk.Label(top, text="X", bg=C_PANEL, fg="#c9bfc2", font=("Segoe UI", 12, "bold"), cursor="hand2")
    xbtn.pack(side="right", padx=8)
    tk.Label(top, text="^", bg=C_PANEL, fg="#c9bfc2", font=("Segoe UI", 11)).pack(side="right", padx=4)

    def close_panel(_e=None):
        root.destroy(); sys.exit(0)
    xbtn.bind("<Button-1>", close_panel)

    gr = tk.Frame(inner, bg=C_PANEL); gr.pack(fill="x", padx=10, pady=(2, 8))
    now = datetime.datetime.now()
    greet = tk.Label(gr, text="Привет!", bg=C_PANEL, fg="white", font=("Segoe UI", 20, "bold"))
    greet.pack(side="left")
    tk.Label(gr, text=" " + day_part(now.hour) + " - " + ru_date(now), bg=C_PANEL,
             fg="#c9bfc2", font=("Segoe UI", 12)).pack(side="left", padx=4)
    ns = tk.Label(gr, text="Настроить", bg=C_PANEL, fg="white", font=("Segoe UI", 11), cursor="hand2")
    ns.pack(side="right"); ns.bind("<Button-1>", lambda e: open_settings())

    mid = tk.Frame(inner, bg=C_PANEL); mid.pack(fill="both", expand=True, padx=10)
    mid.columnconfigure(0, weight=3); mid.columnconfigure(1, weight=2)
    mid.rowconfigure(0, weight=1)

    left = tk.Frame(mid, bg=C_CARD); left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
    tk.Label(left, text="УПРАВЛЕНИЕ", bg=C_CARD, fg="#cbb9bd",
             font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=16, pady=(10, 2))

    gridf = tk.Frame(left, bg=C_CARD); gridf.pack(padx=10, pady=4)
    tile_defs = [
        ("wifi", "Wi-Fi", "\U0001F4F6", C_ACC, "..."),
        ("bt", "Bluetooth", "\U0001F518", "#5a5a66", "..."),
        ("vpn", "VPN", "\U0001F6E1", "#3ddc84", "Включён"),
        ("theme", "Тёмная тема", "\U0001F317", C_ACC, "..."),
        ("dnd", "Не беспокоить", "\U0001F319", "#5a5a66", "..."),
        ("mic", "Микрофон", "\U0001F3A4", "#5a5a66", "..."),
        ("power", "Питание", "\u23FB", "#5a5a66", "Сон, выкл, тайм"),
        ("wait", "Ожидание", "\U0001F5A5", "#5a5a66", "Экран-часы"),
    ]
    for idx, (key, name, ic, col, st) in enumerate(tile_defs):
        rr, cc = divmod(idx, 4)
        cell = tk.Frame(gridf, bg=C_CARD)
        cell.grid(row=rr, column=cc, padx=14, pady=6)
        c = tk.Canvas(cell, width=64, height=64, bg=C_CARD, highlightthickness=0, cursor="hand2")
        c.pack()
        circ = c.create_oval(4, 4, 60, 60, fill=col, outline="")
        c.create_text(32, 32, text=ic, font=("Segoe UI", 18, "bold"), fill="white")
        nm = tk.Label(cell, text=name, bg=C_CARD, fg="white", font=("Segoe UI", 11, "bold"))
        nm.pack()
        stl = tk.Label(cell, text=st, bg=C_CARD, fg="#a99aa0", font=("Segoe UI", 9))
        stl.pack()
        tiles[key] = [c, stl, circ, col, ic]
        c.bind("<Button-1>", lambda e, k=key: on_tile(k))

    srow = tk.Frame(left, bg=C_CARD); srow.pack(fill="x", padx=14, pady=(2, 2))
    tk.Label(srow, text="\U0001F50A", bg=C_CARD, font=("Segoe UI Emoji", 11)).pack(side="left")
    vol = tk.Scale(srow, from_=0, to=100, orient="horizontal", showvalue=False,
                   bg=C_CARD, fg="white", troughcolor="#5b3a3f", highlightthickness=0,
                   activebackground="#9fc3ff", length=200)
    vol.set(int(CFG.get("volume", 16))); vol.pack(side="left", padx=6)
    vol_lbl = tk.Label(srow, text=str(CFG.get("volume", 16)) + "%", bg=C_CARD, fg="#c9bfc2",
                       font=("Segoe UI", 10)); vol_lbl.pack(side="left")
    dev = tk.Label(srow, text="Наушники (High D... v", bg=C_CARD, fg="white",
                   font=("Segoe UI", 10), cursor="hand2")
    dev.pack(side="right")
    dev.bind("<Button-1>", lambda e: run_async(["cmd", "/c", "start", "", "mmsys.cpl"]))

    def vol_changed(_e=None):
        v = int(vol.get()); vol_lbl.config(text=str(v) + "%"); CFG["volume"] = v; save_cfg(CFG)
        set_volume(v)
    vol.bind("<ButtonRelease-1>", vol_changed)

    brow = tk.Frame(left, bg=C_CARD); brow.pack(fill="x", padx=14, pady=(2, 10))
    tk.Label(brow, text="\u2600", bg=C_CARD, font=("Segoe UI Emoji", 11)).pack(side="left")
    bri = tk.Scale(brow, from_=0, to=100, orient="horizontal", showvalue=False,
                   bg=C_CARD, fg="white", troughcolor="#5b3a3f", highlightthickness=0,
                   activebackground="#9fc3ff", length=280)
    bri.set(100); bri.pack(side="left", padx=6)
    bri_lbl = tk.Label(brow, text="100%", bg=C_CARD, fg="#c9bfc2", font=("Segoe UI", 10))
    bri_lbl.pack(side="left")
    def bri_changed(_e=None):
        v = int(bri.get()); bri_lbl.config(text=str(v) + "%"); set_brightness(v)
    bri.bind("<ButtonRelease-1>", bri_changed)
    sliders["vol"], sliders["bri"] = vol, bri

    right = tk.Frame(mid, bg=C_PANEL); right.grid(row=0, column=1, sticky="nsew")

    mcard = tk.Frame(right, bg=C_CARD); mcard.pack(fill="x")
    tk.Label(mcard, text="СЕЙЧАС ИГРАЕТ", bg=C_CARD, fg="#cbb9bd",
             font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=16, pady=(10, 2))
    mr = tk.Frame(mcard, bg=C_CARD); mr.pack(fill="x", padx=16)
    mr.columnconfigure(1, weight=1)
    tk.Label(mr, text="\U0001F3B5", bg="#57424a", font=("Segoe UI Emoji", 16)).grid(row=0, column=0, rowspan=2, padx=(0, 10), ipadx=10, ipady=10)
    tk.Label(mr, text="Ничего не играет", bg=C_CARD, fg="white",
             font=("Segoe UI", 12, "bold")).grid(row=0, column=1, sticky="w")
    tk.Label(mr, text="Включите музыку в любом плеере", bg=C_CARD, fg="#a99aa0",
             font=("Segoe UI", 10)).grid(row=1, column=1, sticky="w")
    prow = tk.Frame(mcard, bg=C_CARD); prow.pack(pady=8)
    def music_open():
        os.startfile("https://music.yandex.ru")
    for sym, act in [("\u23EE", None), ("\u25B6", music_open), ("\u23E9", None)]:
        b = tk.Label(prow, text=sym, bg=C_CARD, fg="white", font=("Segoe UI", 14), cursor="hand2")
        b.pack(side="left", padx=16, ipadx=4)
        if act: b.bind("<Button-1>", lambda e, a=act: a())

    wcard = tk.Frame(right, bg=C_CARD); wcard.pack(fill="x", pady=(8, 0))
    wr = tk.Frame(wcard, bg=C_CARD); wr.pack(fill="x", padx=16, pady=12)
    tk.Label(wr, text="\U0001F319", bg=C_CARD, font=("Segoe UI Emoji", 20)).pack(side="left", padx=(0, 10))
    wc = tk.Frame(wr, bg=C_CARD); wc.pack(side="left")
    temp_lbl = tk.Label(wc, text="...", bg=C_CARD, fg="white", font=("Segoe UI", 20, "bold"))
    temp_lbl.pack(anchor="w")
    cond_lbl = tk.Label(wc, text="Ясно - Краснодар", bg=C_CARD, fg="#a99aa0", font=("Segoe UI", 10))
    cond_lbl.pack(anchor="w")

    def weather_cb(res):
        if res and res[0]:
            temp_lbl.config(text=res[0])
            cond_lbl.config(text=(res[1] or "Ясно") + " - Краснодар")
    fetch_weather(weather_cb)

    tools = tk.Frame(inner, bg=C_GREEN); tools.pack(fill="x", padx=10, pady=(8, 4))
    tk.Label(tools, text="ИНСТРУМЕНТЫ", bg=C_GREEN, fg="#cfe6da",
             font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=16, pady=(8, 0))
    trow = tk.Frame(tools, bg=C_GREEN); trow.pack(pady=6)
    tool_defs = [
        ("Область", "\u2702", "#4d9fff", lambda: run_async(["cmd", "/c", "start", "", "ms-screenclip:"])),
        ("Весь экран", "\u2195", "#5a5cff", screenshot),
        ("Текст", "AA", "#ffd83d", lambda: subprocess.Popen(["notepad.exe"])),
        ("Запись", "\U0001F4F7", "#ff6b6b", lambda: run_async(["cmd", "/c", "start", "", "ms-screenclip:"])),
        ("Телефон", "\U0001F4F1", "#3ddc84", lambda: run_async(["cmd", "/c", "start", "", "ms-phone:"])),
        ("Пипетка", "\U0001F3A8", "#ff4d4f", lambda: flash_msg("Пипетка в разработке")),
        ("Субтитры", "\U0001F4AC", "#e6d43d", lambda: flash_msg("Субтитры в разработке")),
        ("Чистый текст", "\U0001F4C4", "#4dd8c8", lambda: subprocess.Popen(["notepad.exe"])),
        ("Поиск", "\U0001F50D", "#4d9fff", lambda: os.startfile("https://yandex.ru")),
    ]
    for name, ic, col, act in tool_defs:
        cell = tk.Frame(trow, bg=C_GREEN); cell.pack(side="left", padx=11)
        c = tk.Canvas(cell, width=56, height=56, bg=C_GREEN, highlightthickness=0, cursor="hand2")
        c.create_oval(4, 4, 52, 52, fill=col, outline="")
        c.create_text(28, 28, text=ic, font=("Segoe UI", 14, "bold"), fill="white")
        c.pack()
        c.bind("<Button-1>", lambda e, a=act: a())
        tk.Label(cell, text=name, bg=C_GREEN, fg="white", font=("Segoe UI", 10)).pack()

    bottom = tk.Frame(inner, bg=C_PANEL); bottom.pack(fill="x", padx=10, pady=(2, 2))
    bcard = tk.Frame(bottom, bg=C_CARD); bcard.pack(side="left", fill="x", expand=True, ipady=4, padx=(0, 8))
    browf = tk.Frame(bcard, bg=C_CARD); browf.pack(fill="x", padx=14, pady=4)
    tk.Label(browf, text="БУФЕР", bg=C_CARD, fg="#cbb9bd", font=("Segoe UI", 10, "bold")).pack(side="left")
    clip_lbl = tk.Label(browf, text="Пока пусто", bg=C_CARD, fg="white", font=("Segoe UI", 10))
    clip_lbl.pack(side="left", padx=12)
    allbtn = tk.Label(browf, text="Все >", bg=C_CARD, fg="#c9bfc2", font=("Segoe UI", 10), cursor="hand2")
    allbtn.pack(side="right")
    allbtn.bind("<Button-1>", lambda e: show_clipboard())

    quick = tk.Frame(bottom, bg=C_CARD); quick.pack(side="right", ipady=4)
    quick_items = ["\U0001F338", "#ffb300", "https://ya.ru",
                   "K", "#e0242a", "https://hd.kinopoisk.ru",
                   "\u25B6", "#ff0000", "https://youtube.com",
                   "R", "#ff2d63", "https://roblox.com",
                   "M", "#2b5b2b", "https://minecraft.net",
                   "+", "#3a3a44", None]
    for sym, col, url in quick_items:
        c = tk.Canvas(quick, width=36, height=36, bg=C_CARD, highlightthickness=0, cursor="hand2")
        c.create_oval(2, 2, 34, 34, fill=col, outline="")
        c.create_text(18, 18, text=sym, font=("Segoe UI", 11, "bold"), fill="white")
        c.pack(side="left", padx=4)
        if url:
            c.bind("<Button-1>", lambda e, u=url: os.startfile(u))

    def tick():
        clock_lbl.config(text=datetime.datetime.now().strftime("%H:%M"))
        root.after(1000, tick)
    tick()

    def refresh_clip():
        try:
            txt = root.clipboard_get()
            if txt:
                clip_lbl.config(text=txt[:40] + ("..." if len(txt) > 40 else ""))
        except Exception:
            pass
        root.after(2000, refresh_clip)
    refresh_clip()

    def refresh_statuses():
        def work():
            s = wifi_ssid()
            td = theme_is_dark(); dnd = dnd_on(); mb = mic_blocked()
            def upd():
                set_tile("wifi", s or "Нет", C_ACC if s else "#5a5a66")
                set_tile("theme", "Вкл" if td else "Выкл", C_ACC if td else "#5a5a66")
                set_tile("dnd", "Вкл" if dnd else "Выкл", C_ACC if dnd else "#5a5a66")
                set_tile("mic", "Заблок." if mb else "Разреш.", C_ACC if mb else "#5a5a66")
            panel.after(0, upd)
        threading.Thread(target=work, daemon=True).start()
        root.after(15000, refresh_statuses)
    root.after(600, refresh_statuses)
    bt_status()
    threading.Thread(target=check_updates, daemon=True).start()
    threading.Thread(target=check_updates_online, daemon=True).start()
    panel.after(300000, online_loop)
    root.bind("<Escape>", close_panel)

def main():
    build_panel()
    root.withdraw()
    def go():
        root.deiconify(); root.lift(); root.focus_force()
    ask_password(go)
    if root.winfo_exists():
        root.mainloop()

main()
