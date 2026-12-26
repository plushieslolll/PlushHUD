"""Plush HUD — Windows desktop overlay."""
import ctypes
import threading
import queue
import os
import time
import tkinter as tk
from ctypes import wintypes
from pathlib import Path
from tkinter import simpledialog
from PIL import Image, ImageTk
from pycaw.pycaw import AudioUtilities

BASE = Path(__file__).resolve().parent
HOME = Path(os.environ["LOCALAPPDATA"]) / "PlushHUD"
HOME.mkdir(exist_ok=True)
BG, PANEL, INK, DIM = "#121224", "#201e37", "#fff3fa", "#c1bad7"
PINK, MINT = "#ffabcb", "#99eadc"
user = ctypes.windll.user32
root = tk.Tk()
root.title("Plush HUD")
root.configure(bg=BG)
root.overrideredirect(True)
root.bind("<Escape>", lambda event: toggle() if 1 in registered else None)
root.attributes("-topmost", True)
root.geometry("+40+50")
root.tk_setPalette(background=BG, foreground=INK)
root.option_add("*Font", "{Segoe UI} 10")
status = tk.StringVar(value="Shift + F2   ·   Show or hide")
started = time.monotonic()
password = None
registered = {}



def label(parent, text, color=INK, size=10, bold=False):
    return tk.Label(parent, text=text, bg=parent["bg"], fg=color,
                    font=("Segoe UI", size, "bold" if bold else "normal"))


def button(parent, text, fn, accent=False):
    return tk.Button(parent, text=text, command=fn, relief="flat", bd=0,
                     cursor="hand2", padx=10, pady=6, bg=PINK if accent else "#363050",
                     fg=BG if accent else INK, activebackground=MINT, activeforeground=BG)


def move(event):
    x = max(0, min(root.winfo_screenwidth()-root.winfo_width(), event.x_root-offset[0]))
    y = max(0, min(root.winfo_screenheight()-root.winfo_height(), event.y_root-offset[1]))
    root.geometry(f"+{x}+{y}")


def toggle():
    if root.state() == "withdrawn":
        root.deiconify()
        root.lift()
        root.focus_force()
        refresh()
    else:
        root.withdraw()


def mic(change=False):
    try:
        endpoint = AudioUtilities.GetMicrophone().EndpointVolume
        if change:
            endpoint.SetMute(int(not endpoint.GetMute()), None)
        muted = endpoint.GetMute()
        microphone.config(text="Mic muted" if muted else "Mic live", fg=PINK if muted else MINT)
        if change:
            status.set("Default microphone muted" if muted else "Default microphone live")
    except Exception:
        microphone.config(text="Mic unavailable")
        if change:
            status.set("Check your default input device")


def volume(controls, value):
    try:
        for c in controls:
            c.SetMasterVolume(float(value)/100, None)
    except Exception:
        status.set("Audio session ended. Refresh the mixer.")


def mute(controls, widget):
    try:
        state = not all(c.GetMute() for c in controls)
        for c in controls:
            c.SetMute(int(state), None)
        widget.config(text="Unmute" if state else "Mute")
    except Exception:
        status.set("Refresh to reconnect audio")


def refresh():
    for child in mixer.winfo_children():
        child.destroy()
    groups = {}
    try:
        for session in AudioUtilities.GetAllSessions():
            try:
                proc = session.Process
                name = proc.name() if proc else session.DisplayName or "System sounds"
                groups.setdefault(name, []).append(session.SimpleAudioVolume)
            except Exception:
                continue
        for name, controls in sorted(groups.items()):
            row = tk.Frame(mixer, bg=PANEL)
            row.pack(fill="x", pady=3)
            label(row, name[:22], size=10, bold=True).pack(side="left")
            btn = button(row, "Unmute" if all(c.GetMute() for c in controls) else "Mute", None)
            btn.config(command=lambda cs=controls,w=btn: mute(cs,w), width=7)
            btn.pack(side="right")
            scale = tk.Scale(row, from_=0, to=100, orient="horizontal", length=190,
                             showvalue=False, sliderlength=13, width=8, bg=PANEL,
                             highlightthickness=0, troughcolor="#494260", fg=INK,
                             activebackground=PINK, bd=0)
            scale.set(round(controls[0].GetMasterVolume()*100))
            scale.config(command=lambda v,cs=controls: volume(cs,v))
            scale.pack(side="right", padx=10)
        if not groups:
            label(mixer,"Play audio in an app, then refresh.",DIM).pack()
    except Exception:
        status.set("Could not read Windows audio sessions")
    mixer.update_idletasks()
    scroll.configure(scrollregion=scroll.bbox("all"))
    mic()


def obs(action):
    global password
    import obsws_python as client
    if password is None:
        password = simpledialog.askstring("OBS Studio", "Local OBS WebSocket password",
                                          show="*", parent=root)
        if password is None:
            return
    api = None
    try:
        api = client.ReqClient(host="127.0.0.1", port=4455, password=password, timeout=3)
        if action == "record":
            if api.get_record_status().output_active:
                api.stop_record()
                status.set("Recording stopped")
            else:
                api.start_record()
                status.set("Recording started in OBS")
        elif action == "buffer":
            if api.get_replay_buffer_status().output_active:
                api.stop_replay_buffer()
                status.set("Replay buffer stopped")
            else:
                api.start_replay_buffer()
                status.set("Replay buffer running")
        elif api.get_replay_buffer_status().output_active:
            api.save_replay_buffer()
            status.set("Replay save requested in OBS")
        else:
            status.set("Start the replay buffer first")
    except Exception:
        password = None
        status.set("Check OBS, WebSocket password and output settings")
    finally:
        if api:
            api.disconnect()


def save():
    try:
        tmp = HOME / "notes.tmp"
        tmp.write_text(notes.get("1.0","end-1c"), encoding="utf-8")
        tmp.replace(HOME / "notes.txt")
        status.set("Notes saved locally")
        return True
    except OSError:
        status.set("Could not save notes")
        return False


def quit_hud():
    if save():
        stopping.set()
        worker.join(timeout=0.5)
        root.destroy()


header = tk.Frame(root,bg=BG)
header.pack(fill="x",padx=14,pady=9)
offset = [0,0]
def grab(e):
    offset[:] = [e.x_root-root.winfo_x(),e.y_root-root.winfo_y()]
brand = label(header,"✦   Plush HUD",PINK,15,True)
brand.pack(side="left",padx=4)
for w in (header,brand):
    w.bind("<ButtonPress-1>",grab)
    w.bind("<B1-Motion>",move)
button(header,"Quit",quit_hud).pack(side="right")
hide = button(header,"Hide",toggle)
hide.pack(side="right",padx=6)
clock = label(header,"",DIM)
clock.pack(side="right",padx=10)
art = ImageTk.PhotoImage(Image.open(BASE/"plush.png").resize((510,170),Image.Resampling.LANCZOS))
banner = tk.Label(root,image=art,bd=0,cursor="fleur")
banner.pack()
banner.bind("<ButtonPress-1>",grab)
banner.bind("<B1-Motion>",move)
body = tk.Frame(root,bg=PANEL)
body.pack(fill="x",padx=12,pady=(10,4))
bar = tk.Frame(body,bg=PANEL)
bar.pack(fill="x",padx=10,pady=7)
label(bar,"Audio mixer",INK,12,True).pack(side="left")
button(bar,"Refresh",refresh).pack(side="right")
microphone = button(bar,"Mic",lambda:mic(True))
microphone.pack(side="right",padx=6)
scroll = tk.Canvas(body,width=464,height=132,bg=PANEL,highlightthickness=0)
scroll.pack(padx=10,pady=(0,6))
mixer = tk.Frame(scroll,bg=PANEL)
scroll.create_window(0,0,anchor="nw",window=mixer,width=462)
root.bind_all("<MouseWheel>",lambda e: scroll.yview_scroll(-int(e.delta/120),"units")
              if e.widget.master is not root and e.widget != notes else None)
capture = tk.Frame(root,bg=BG)
capture.pack(fill="x",padx=14,pady=6)
label(capture,"OBS",MINT,10,True).pack(side="left")
for title, action in [("Save clip","clip"),("Buffer on/off","buffer"),("Record / stop","record")]:
    button(capture,title,lambda a=action:obs(a),action=="clip").pack(side="right",padx=3)
memo = tk.Frame(root,bg=BG)
memo.pack(fill="x",padx=14,pady=5)
button(memo,"Save notes",save).pack(side="right",padx=3)
notes = tk.Text(memo,height=2,width=38,wrap="word",bg=PANEL,fg=INK,
                insertbackground=PINK,relief="flat",padx=8,pady=5)
notes.pack(side="left",fill="x",expand=True,padx=(0,6))
if (HOME/"notes.txt").exists():
    notes.insert("1.0",(HOME/"notes.txt").read_text(encoding="utf-8"))
tk.Label(root,textvariable=status,bg=BG,fg=DIM).pack(pady=(3,10))
events = queue.SimpleQueue()
ready = threading.Event()
stopping = threading.Event()


def listen():
    msg = wintypes.MSG()
    for key, vk, fn in [(1, 0x71, toggle), (2, 0x72, lambda: mic(True))]:
        if user.RegisterHotKey(None, key, 0x4004, vk):
            registered[key] = fn
    ready.set()
    while not stopping.wait(0.025):
        while user.PeekMessageW(ctypes.byref(msg), None, 0x312, 0x312, 1):
            events.put(msg.wParam)
    for key in registered:
        user.UnregisterHotKey(None, key)


worker = threading.Thread(target=listen, daemon=True)
worker.start()
ready.wait(2)
if 1 not in registered:
    hide.config(state="disabled")
if len(registered)<2:
    status.set("Shortcut unavailable: "+", ".join("Shift+F"+str(i+1) for i in (1,2) if i not in registered))


def tick():
    while not events.empty():
        key = events.get()
        if key in registered:
            registered[key]()
    elapsed = int(time.monotonic()-started)
    clock.config(text=f"{elapsed//3600:02}:{elapsed//60%60:02}:{elapsed%60:02}")
    root.after(40,tick)


refresh()
tick()
root.mainloop()
