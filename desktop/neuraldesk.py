import ctypes
import json
import os
import pathlib
import queue
import re
import subprocess
import sys
import tkinter as tk
from tkinter import ttk
import urllib.parse
import webbrowser

if sys.platform != "win32":
    raise SystemExit("NeuralDesk Desktop requires Windows.")
import sounddevice as sd
from vosk import Model, KaldiRecognizer

ROOT = pathlib.Path(__file__).resolve().parent
AUDIO = queue.Queue(maxsize=32)
user32 = ctypes.windll.user32
APPS = {"notepad": "notepad.exe", "calculator": "calc.exe", "file explorer": "explorer.exe", "task manager": "taskmgr.exe"}
CHROME_PATHS = [pathlib.Path(os.environ.get(k, "")) / "Google/Chrome/Application/chrome.exe" for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA") if os.environ.get(k)]
def chrome():
    for p in CHROME_PATHS:
        if p.is_file():
            subprocess.Popen([str(p)])
            return "Chrome opened"
    raise RuntimeError("Chrome not found in standard installation folders.")
def media_key(code, count=1):
    for _ in range(count):
        user32.keybd_event(code, 0, 0, 0)
        user32.keybd_event(code, 0, 2, 0)
def execute(command):
    command = " ".join(command.lower().strip().split()).rstrip(".!?")
    if command in ("open chrome", "open google chrome"):
        return chrome()
    if command.startswith("open ") and command[5:] in APPS:
        subprocess.Popen([APPS[command[5:]]])
        return "Opened " + command[5:]
    if command.startswith("search for ") or command.startswith("search google for "):
        query = command.split("for ", 1)[1].strip()
        if not query or len(query) > 300:
            return "Search query missing or too long"
        url = "https://www.google.com/search?" + urllib.parse.urlencode({"q":query})
        webbrowser.open(url)
        return "Searching for " + query
    if command in ("volume up", "increase volume", "turn up the volume"):
        media_key(0xAF, 5)
        return "Volume increased"
    if command in ("volume down", "decrease volume", "turn down the volume"):
        media_key(0xAE, 5)
        return "Volume decreased"
    if command in ("mute", "mute volume", "toggle mute"):
        media_key(0xAD)
        return "Mute toggled"
    if command in ("play pause", "pause music", "resume music"):
        media_key(0xB3)
        return "Play/pause toggled"
    if command == "next track":
        media_key(0xB0)
        return "Next track"
    if command == "previous track":
        media_key(0xB1)
        return "Previous track"
    if command == "lock screen":
        if not user32.LockWorkStation():
            raise ctypes.WinError()
        return "Lock requested"
    return "Unknown command; nothing executed"

class Desktop:
    def __init__(self, root):
        self.root = root
        self.stream = None
        self.model = None
        self.recognizer = None
        self.pending_lock = False
        self.epoch = 0
        root.title("NeuralDesk | Windows Control")
        root.geometry("760x590")
        root.configure(bg="#0b1220")
        style=ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", padding=10)
        tk.Label(root,text="NEURALDESK / DESKTOP",fg="#79efda",bg="#0b1220",font=("Segoe UI",14,"bold")).pack(pady=(25,5))
        tk.Label(root,text="Your voice. Your workspace.",fg="white",bg="#0b1220",font=("Segoe UI",25,"bold")).pack()
        self.status=tk.StringVar(value="Microphone off")
        tk.Label(root,textvariable=self.status,fg="#79efda",bg="#0b1220",font=("Segoe UI",12)).pack(pady=10)
        row=tk.Frame(root,bg="#0b1220");row.pack()
        self.start_button=ttk.Button(row,text="Enable microphone",command=self.start);self.start_button.pack(side="left",padx=5)
        ttk.Button(row,text="Stop microphone",command=self.stop).pack(side="left",padx=5)
        tk.Label(root,text="Say: NeuralDesk open Chrome / NeuralDesk volume up",fg="#b4c2d2",bg="#0b1220").pack(pady=12)
        self.entry=ttk.Entry(root,width=65);self.entry.pack(pady=5);self.entry.bind("<Return>",lambda e:self.submit())
        ttk.Button(root,text="Run typed command",command=self.submit).pack(pady=5)
        self.log=tk.Text(root,height=13,bg="#111e2d",fg="#d7e6f4",wrap="word",state="disabled");self.log.pack(fill="both",expand=True,padx=24,pady=15)
        self.write("Offline speech recognition. Voice commands require the NeuralDesk prefix. Locking requires confirmation. No arbitrary shell commands.")
        root.protocol("WM_DELETE_WINDOW",self.close)
        root.after(40,self.poll)
    def write(self, text):
        self.log.configure(state="normal");self.log.insert("end",text+"\n");self.log.see("end");self.log.configure(state="disabled")
    def start(self):
        if self.stream is not None: return
        try:
            model_path=ROOT/"model"
            if not model_path.is_dir():
                raise RuntimeError("Missing model folder; follow desktop README.")
            self.status.set("Loading offline speech model…");self.root.update_idletasks()
            if self.model is None:self.model=Model(str(model_path))
            rate=int(sd.query_devices(kind="input")["default_samplerate"])
            self.recognizer=KaldiRecognizer(self.model,rate)
            self.epoch+=1;epoch=self.epoch
            def callback(indata, frames, time_info, status):
                try:AUDIO.put_nowait((epoch,bytes(indata)))
                except queue.Full:pass
            self.stream=sd.RawInputStream(samplerate=rate,blocksize=4000,dtype="int16",channels=1,callback=callback)
            self.stream.start();self.start_button.configure(state="disabled");self.status.set("Listening locally • say NeuralDesk first")
        except Exception as exc:
            self.stop();self.write("Microphone error: "+str(exc))
    def stop(self):
        self.epoch+=1
        if self.stream is not None:
            stream=self.stream;self.stream=None
            try:stream.abort();stream.close()
            except Exception:pass
        self.recognizer=None;self.pending_lock=False
        self.start_button.configure(state="normal");self.status.set("Microphone off")
    def submit(self):
        text=self.entry.get();self.entry.delete(0,"end");self.handle(text,False)
    def handle(self,text,voice):
        text=" ".join(text.lower().split()).rstrip(".!?")
        if voice:
            match=re.match(r"^(?:neural\s*desk|neuro\s*desk)\s+(.+)$",text)
            if not match:return
            text=match.group(1)
        if text=="stop listening":self.stop();self.write("Stopped listening");return
        if text=="confirm lock" and self.pending_lock:
            self.pending_lock=False
            try:self.write(execute("lock screen"))
            except Exception as exc:self.write("Error: "+str(exc))
            return
        if text=="lock screen":
            self.pending_lock=True
            self.root.after(8000,self.expire_lock)
            self.write("Confirm within 8 seconds: NeuralDesk confirm lock");return
        self.pending_lock=False
        try:self.write(text+" → "+execute(text))
        except Exception as exc:self.write("Error: "+str(exc))
    def expire_lock(self):
        if self.pending_lock:self.pending_lock=False;self.write("Lock confirmation expired")
    def poll(self):
        try:
            for _ in range(6):
                try:epoch,data=AUDIO.get_nowait()
                except queue.Empty:break
                if self.recognizer is not None and epoch==self.epoch and self.recognizer.AcceptWaveform(data):
                    text=json.loads(self.recognizer.Result()).get("text","")
                    if text:self.handle(text,True)
        except Exception as exc:self.stop();self.write("Recognition error: "+str(exc))
        self.root.after(40,self.poll)
    def close(self):self.stop();self.root.destroy()

if __name__=="__main__":
    root=tk.Tk();Desktop(root);root.mainloop()
