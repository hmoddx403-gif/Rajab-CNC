from datetime import datetime
import os
import socket
import subprocess
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import uuid
import winsound

SAVE_DIR = os.path.join(os.path.expanduser("~"), "Desktop", "رسومات_شركة_رجب")
os.makedirs(SAVE_DIR, exist_ok=True)

PORT = 5050
DISCOVERY_PORT = 5051
MY_ID = str(uuid.uuid4())

BG_MAIN = "#1E1E2E"
BG_CARD = "#2A2A3C"
FG_TEXT = "#FFFFFF"
FG_MUTED = "#A6ADC8"
ACCENT_BLUE = "#0078D7"
ACCENT_GREEN = "#28A745"
ACCENT_WARN = "#F39C12"


class RajabCNCApp:

  def __init__(self, root):
    self.root = root
    self.root.title("شركة رجب - نظام الربط الذكي لماكينات CNC")
    self.root.geometry("500x600")
    self.root.configure(bg=BG_MAIN)
    self.root.resizable(False, False)
    self.root.iconify()
    self.peer_ip = None

    self.build_ui()

    threading.Thread(target=self.auto_network, daemon=True).start()
    threading.Thread(target=self.broadcast_presence, daemon=True).start()
    threading.Thread(target=self.listen_for_peer, daemon=True).start()
    threading.Thread(target=self.start_server, daemon=True).start()

  def build_ui(self):
    header_frame = tk.Frame(self.root, bg=BG_CARD, pady=12, padx=15)
    header_frame.pack(fill=tk.X)

    title_lbl = tk.Label(
        header_frame,
        text="شركة رجب للصناعة والـ CNC",
        bg=BG_CARD,
        fg=FG_TEXT,
        font=("Tahoma", 13, "bold"),
    )
    title_lbl.pack(anchor="e")

    self.status_label = tk.Label(
        header_frame,
        text="● جاري تهيئة الشبكة اللاسلكية والبحث عن الجهاز الآخر...",
        bg=BG_CARD,
        fg=ACCENT_WARN,
        font=("Tahoma", 9, "bold"),
    )
    self.status_label.pack(anchor="e", pady=(4, 0))

    chat_container = tk.Frame(self.root, bg=BG_MAIN, padx=15, pady=10)
    chat_container.pack(fill=tk.BOTH, expand=True)

    tk.Label(
        chat_container,
        text="سجل الرسومات والمراسلات الفورية:",
        bg=BG_MAIN,
        fg=FG_MUTED,
        font=("Tahoma", 9, "bold"),
    ).pack(anchor="e", pady=(0, 5))

    self.chat_area = scrolledtext.ScrolledText(
        chat_container,
        state="disabled",
        bg=BG_CARD,
        fg=FG_TEXT,
        font=("Tahoma", 10),
        relief=tk.FLAT,
        padx=10,
        pady=10,
        wrap=tk.WORD,
    )
    self.chat_area.pack(fill=tk.BOTH, expand=True)

    input_frame = tk.Frame(self.root, bg=BG_CARD, padx=15, pady=15)
    input_frame.pack(fill=tk.X)

    tk.Label(
        input_frame,
        text="اكتب رسالتك أو تعليمات التشغيل (الريشة / السماكة / نوع الخامة):",
        bg=BG_CARD,
        fg=FG_TEXT,
        font=("Tahoma", 9, "bold"),
    ).pack(anchor="e", pady=(0, 6))

    self.msg_entry = tk.Entry(
        input_frame,
        font=("Tahoma", 11),
        justify="right",
        bg="#38384E",
        fg=FG_TEXT,
        insertbackground=FG_TEXT,
        relief=tk.FLAT,
    )
    self.msg_entry.pack(fill=tk.X, ipady=8, pady=(0, 12))
    self.msg_entry.bind("<Return>", self.send_message)

    btn_frame = tk.Frame(input_frame, bg=BG_CARD)
    btn_frame.pack(fill=tk.X)

    self.btn_send_file = tk.Button(
        btn_frame,
        text="📤 إرسال رسمة + الملاحظات",
        command=self.send_file_with_note,
        bg=ACCENT_BLUE,
        fg=FG_TEXT,
        activebackground="#005A9E",
        activeforeground=FG_TEXT,
        font=("Tahoma", 10, "bold"),
        relief=tk.FLAT,
        cursor="hand2",
        pady=8,
    )
    self.btn_send_file.pack(
        side=tk.RIGHT, expand=True, fill=tk.X, padx=(5, 0)
    )

    self.btn_send_msg = tk.Button(
        btn_frame,
        text="💬 إرسال نص فقط",
        command=self.send_message,
        bg=ACCENT_GREEN,
        fg=FG_TEXT,
        activebackground="#1E7E34",
        activeforeground=FG_TEXT,
        font=("Tahoma", 10, "bold"),
        relief=tk.FLAT,
        cursor="hand2",
        pady=8,
    )
    self.btn_send_msg.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 5))

    tk.Button(
        self.root,
        text="📁 فتح مجلد الرسومات المستلمة على سطح المكتب",
        command=lambda: os.startfile(SAVE_DIR),
        bg=BG_MAIN,
        fg=FG_MUTED,
        font=("Tahoma", 8, "underline"),
        relief=tk.FLAT,
        cursor="hand2",
        pady=5,
    ).pack()

  def log(self, text):
    now = datetime.now().strftime("%I:%M %p")
    self.chat_area.config(state="normal")
    self.chat_area.insert(tk.END, f"[{now}] {text}\n{'-'*45}\n")
    self.chat_area.see(tk.END)
    self.chat_area.config(state="disabled")

  def auto_network(self):
    while True:
      res = subprocess.run(
          'netsh wlan connect name="CNC_Link"',
          shell=True,
          capture_output=True,
          text=True,
      )
      if "successfully" not in res.stdout and "بنجاح" not in res.stdout:
        subprocess.run(
            "netsh wlan set hostednetwork mode=allow ssid=CNC_Link key=12345678",
            shell=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        subprocess.run(
            "netsh wlan start hostednetwork",
            shell=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
      time.sleep(10)

  def broadcast_presence(self):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    while True:
      try:
        sock.sendto(f"CNC_PEER:{MY_ID}".encode(), ("<broadcast>", DISCOVERY_PORT))
      except:
        pass
      time.sleep(3)

  def listen_for_peer(self):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("", DISCOVERY_PORT))
    while True:
      data, addr = sock.recvfrom(1024)
      msg = data.decode(errors="ignore")
      if msg.startswith("CNC_PEER:"):
        peer_id = msg.split(":", 1)[1]
        if peer_id != MY_ID and self.peer_ip != addr[0]:
          self.peer_ip = addr[0]
          self.status_label.config(
              text=f"● متصل بنجاح وجاهز للإرسال والاستقبال ({self.peer_ip})",
              fg=ACCENT_GREEN,
          )

  def start_server(self):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("0.0.0.0", PORT))
    server.listen(5)
    while True:
      conn, addr = server.accept()
      threading.Thread(
          target=self.handle_client, args=(conn,), daemon=True
      ).start()

  def alert_user(self, title, message, open_folder=False):
    for _ in range(3):
      winsound.Beep(1000, 300)
      time.sleep(0.1)

    alert_win = tk.Toplevel(self.root)
    alert_win.attributes("-topmost", True)
    alert_win.withdraw()
    messagebox.showinfo(title, message, parent=alert_win)
    alert_win.destroy()

    if open_folder:
      os.startfile(SAVE_DIR)

  def handle_client(self, conn):
    header = conn.recv(4096).decode("utf-8")
    if header.startswith("MSG:"):
      msg_text = header[4:]
      self.log(f"📩 رسالة واردة:\n{msg_text}")
      threading.Thread(
          target=self.alert_user,
          args=("شركة رجب - رسالة جديدة", msg_text, False),
          daemon=True,
      ).start()

    elif header.startswith("FILE:"):
      payload = header[5:]
      if "|||" in payload:
        filename, note = payload.split("|||", 1)
      else:
        filename, note = payload, "لا توجد ملاحظات إضافية"

      conn.send(b"READY")
      filepath = os.path.join(SAVE_DIR, filename)
      with open(filepath, "wb") as f:
        while True:
          data = conn.recv(4096)
          if not data:
            break
          f.write(data)

      self.log(f"✅ تم استلام رسمة جديدة: {filename}\n📝 التعليمات: {note}")
      alert_msg = (
          f"📁 اسم ملف الرسمة:\n{filename}\n\n📝 ملاحظات"
          f" التشغيل:\n{note}\n\n(اضغط موافق لفتح مجلد الرسمة مباشرة)"
      )
      threading.Thread(
          target=self.alert_user,
          args=("شركة رجب - وصلت رسمة CNC جديدة!", alert_msg, True),
          daemon=True,
      ).start()
    conn.close()

  def send_message(self, event=None):
    msg = self.msg_entry.get().strip()
    if not msg:
      return
    if not self.peer_ip:
      messagebox.showwarning(
          "تنبيه الاتصال", "الجهاز الآخر غير متصل حالياً، يرجى الانتظار لحظات."
      )
      return
    try:
      s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
      s.connect((self.peer_ip, PORT))
      s.send(f"MSG:{msg}".encode("utf-8"))
      s.close()
      self.log(f"📤 تم إرسال رسالة:\n{msg}")
      self.msg_entry.delete(0, tk.END)
    except:
      self.log("⚠️ تعذر الإرسال، جاري إعادة الربط بالشبكة...")
      self.peer_ip = None
      self.status_label.config(
          text="● انقطع الاتصال، جاري إعادة البحث...", fg=ACCENT_WARN
      )

  def send_file_with_note(self):
    if not self.peer_ip:
      messagebox.showwarning(
          "تنبيه الاتصال", "الجهاز الآخر غير متصل حالياً، تأكد من تشغيله."
      )
      return
    filepath = filedialog.askopenfilename(title="اختر ملف الرسمة لإرساله")
    if filepath:
      filename = os.path.basename(filepath)
      note = self.msg_entry.get().strip()
      if not note:
        note = "لا توجد ملاحظات إضافية"
      try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((self.peer_ip, PORT))
        s.send(f"FILE:{filename}|||{note}".encode("utf-8"))
        if s.recv(1024) == b"READY":
          with open(filepath, "rb") as f:
            while chunk := f.read(4096):
              s.send(chunk)
        s.close()
        self.log(f"🚀 تم إرسال الرسمة: {filename}\n📝 التعليمات: {note}")
        self.msg_entry.delete(0, tk.END)
      except Exception as e:
        self.log(f"⚠️ فشل إرسال الرسمة: {e}")


if __name__ == "__main__":
  root = tk.Tk()
  app = RajabCNCApp(root)
  root.mainloop()
