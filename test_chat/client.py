#!/usr/bin/env python3
"""
Chat Client - Modern dark-themed GUI using tkinter
"""

import socket
import threading
import json
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime
import queue


SERVER_HOST = '127.0.0.1'
SERVER_PORT = 9999

# ── Color Palette ──────────────────────────────────────────────
BG_DARK      = '#0d0f14'
BG_SIDEBAR   = '#13161e'
BG_PANEL     = '#1a1d27'
BG_INPUT     = '#20243a'
BG_MSG_SELF  = '#2e4a8a'
BG_MSG_OTHER = '#1e2235'
BG_HOVER     = '#252840'
BG_ITEM_SEL  = '#1f3060'

ACCENT       = '#4f7ef8'
ACCENT2      = '#7c5cfc'
GREEN        = '#3ecf8e'
RED          = '#f25f5c'
YELLOW       = '#f4c430'

TEXT_PRIMARY = '#e8ecf4'
TEXT_SEC     = '#8892a4'
TEXT_MUTED   = '#4a5168'

FONT_SANS    = ('Segoe UI', 10)
FONT_BOLD    = ('Segoe UI', 10, 'bold')
FONT_TITLE   = ('Segoe UI', 13, 'bold')
FONT_SMALL   = ('Segoe UI', 8)
FONT_MSG     = ('Segoe UI', 10)
FONT_TIME    = ('Segoe UI', 8)


def send_msg(sock, data):
    msg = json.dumps(data).encode('utf-8')
    length = len(msg).to_bytes(4, 'big')
    sock.sendall(length + msg)


def recv_msg(sock):
    raw_len = recvall(sock, 4)
    if not raw_len:
        return None
    length = int.from_bytes(raw_len, 'big')
    data = recvall(sock, length)
    if not data:
        return None
    return json.loads(data.decode('utf-8'))


def recvall(sock, n):
    data = b''
    while len(data) < n:
        packet = sock.recv(n - len(data))
        if not packet:
            return None
        data += packet
    return data


class ScrollableFrame(tk.Frame):
    def __init__(self, parent, bg=BG_PANEL, **kw):
        super().__init__(parent, bg=bg, **kw)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.scrollbar = tk.Scrollbar(self, orient='vertical',
                                       command=self.canvas.yview,
                                       bg=BG_DARK, troughcolor=BG_DARK,
                                       activebackground=ACCENT)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self.inner_id = self.canvas.create_window((0, 0), window=self.inner, anchor='nw')
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.scrollbar.pack(side='right', fill='y')
        self.canvas.pack(side='left', fill='both', expand=True)
        self.inner.bind('<Configure>', self._on_inner_configure)
        self.canvas.bind('<Configure>', self._on_canvas_configure)
        self.canvas.bind_all('<MouseWheel>', self._on_mousewheel)

    def _on_inner_configure(self, e):
        self.canvas.configure(scrollregion=self.canvas.bbox('all'))

    def _on_canvas_configure(self, e):
        self.canvas.itemconfig(self.inner_id, width=e.width)

    def _on_mousewheel(self, e):
        self.canvas.yview_scroll(int(-1 * (e.delta / 120)), 'units')

    def scroll_to_bottom(self):
        self.canvas.update_idletasks()
        self.canvas.yview_moveto(1.0)


class ChatApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('PyChat')
        self.geometry('1100x720')
        self.minsize(900, 600)
        self.configure(bg=BG_DARK)
        self.resizable(True, True)

        self.sock = None
        self.username = None
        self.users = []
        self.groups = {}           # name -> [members]
        self.current_chat = None   # ('private', username) or ('group', groupname)
        self.history = {}          # key -> list of (sender, text, ts, is_self)
        self.msg_queue = queue.Queue()
        self.unread = {}           # chat_key -> count

        self._build_login()

    # ── Login Screen ───────────────────────────────────────────
    def _build_login(self):
        self.login_frame = tk.Frame(self, bg=BG_DARK)
        self.login_frame.place(relx=0.5, rely=0.5, anchor='center')

        # Card
        card = tk.Frame(self.login_frame, bg=BG_PANEL,
                        padx=40, pady=40)
        card.pack()

        tk.Label(card, text='PyChat', font=('Segoe UI', 28, 'bold'),
                 fg=ACCENT, bg=BG_PANEL).pack(pady=(0, 4))
        tk.Label(card, text='เชื่อมต่อและเริ่มแชทได้เลย',
                 font=FONT_SANS, fg=TEXT_SEC, bg=BG_PANEL).pack(pady=(0, 28))

        self._lbl_field(card, 'Server IP')
        self.entry_host = self._entry(card)
        self.entry_host.insert(0, SERVER_HOST)

        self._lbl_field(card, 'Port')
        self.entry_port = self._entry(card)
        self.entry_port.insert(0, str(SERVER_PORT))

        self._lbl_field(card, 'ชื่อผู้ใช้')
        self.entry_user = self._entry(card)
        self.entry_user.focus()
        self.entry_user.bind('<Return>', lambda e: self._do_login())

        self.login_status = tk.Label(card, text='', font=FONT_SMALL,
                                     fg=RED, bg=BG_PANEL)
        self.login_status.pack(pady=(8, 0))

        btn = tk.Button(card, text='เข้าสู่ระบบ', font=FONT_BOLD,
                        bg=ACCENT, fg='white', relief='flat',
                        padx=24, pady=10, cursor='hand2',
                        activebackground='#3a6ae0', activeforeground='white',
                        command=self._do_login)
        btn.pack(pady=(16, 0), fill='x')

    def _lbl_field(self, parent, text):
        tk.Label(parent, text=text, font=FONT_SMALL,
                 fg=TEXT_SEC, bg=BG_PANEL, anchor='w').pack(fill='x', pady=(8, 2))

    def _entry(self, parent):
        e = tk.Entry(parent, font=FONT_SANS, bg=BG_INPUT, fg=TEXT_PRIMARY,
                     insertbackground=TEXT_PRIMARY, relief='flat',
                     bd=0, highlightthickness=1,
                     highlightbackground=TEXT_MUTED,
                     highlightcolor=ACCENT, width=28)
        e.pack(ipady=8, fill='x')
        return e

    def _do_login(self):
        host = self.entry_host.get().strip()
        try:
            port = int(self.entry_port.get().strip())
        except:
            self.login_status.config(text='Port ไม่ถูกต้อง')
            return
        uname = self.entry_user.get().strip()
        if not uname:
            self.login_status.config(text='กรุณากรอกชื่อผู้ใช้')
            return

        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((host, port))
        except Exception as e:
            self.login_status.config(text=f'เชื่อมต่อไม่ได้: {e}')
            return

        send_msg(self.sock, {'type': 'login', 'username': uname})
        resp = recv_msg(self.sock)
        if resp and resp.get('type') == 'login_ok':
            self.username = resp['username']
            self.login_frame.destroy()
            self._build_main()
            threading.Thread(target=self._recv_loop, daemon=True).start()
            self.after(50, self._process_queue)
        else:
            err = resp.get('text', 'ล็อกอินไม่สำเร็จ') if resp else 'ไม่มีการตอบสนอง'
            self.login_status.config(text=err)
            self.sock.close()

    # ── Main UI ─────────────────────────────────────────────────
    def _build_main(self):
        self.title(f'PyChat — {self.username}')

        # Root layout
        self.main = tk.Frame(self, bg=BG_DARK)
        self.main.pack(fill='both', expand=True)

        self._build_sidebar()
        self._build_chat_area()

    # ── Sidebar ─────────────────────────────────────────────────
    def _build_sidebar(self):
        self.sidebar = tk.Frame(self.main, bg=BG_SIDEBAR, width=240)
        self.sidebar.pack(side='left', fill='y')
        self.sidebar.pack_propagate(False)

        # User badge
        top = tk.Frame(self.sidebar, bg=BG_PANEL, pady=14)
        top.pack(fill='x')
        av = tk.Label(top, text=self.username[0].upper(), font=('Segoe UI', 14, 'bold'),
                      bg=ACCENT, fg='white', width=3, height=1)
        av.pack(side='left', padx=(14, 10))
        info = tk.Frame(top, bg=BG_PANEL)
        info.pack(side='left')
        tk.Label(info, text=self.username, font=FONT_BOLD,
                 fg=TEXT_PRIMARY, bg=BG_PANEL).pack(anchor='w')
        tk.Label(info, text='● ออนไลน์', font=FONT_SMALL,
                 fg=GREEN, bg=BG_PANEL).pack(anchor='w')

        # Sections
        self._section(self.sidebar, '👥  ผู้ใช้ออนไลน์', self._show_users, None)
        self.users_list_frame = tk.Frame(self.sidebar, bg=BG_SIDEBAR)
        self.users_list_frame.pack(fill='x')

        self._section(self.sidebar, '🗂  กลุ่มของฉัน',
                      None, self._create_group)
        self.groups_list_frame = tk.Frame(self.sidebar, bg=BG_SIDEBAR)
        self.groups_list_frame.pack(fill='x')

    def _section(self, parent, title, cmd_refresh, cmd_add):
        row = tk.Frame(parent, bg=BG_SIDEBAR, pady=2)
        row.pack(fill='x', padx=8, pady=(10, 2))
        tk.Label(row, text=title, font=('Segoe UI', 8, 'bold'),
                 fg=TEXT_SEC, bg=BG_SIDEBAR).pack(side='left')
        btns = tk.Frame(row, bg=BG_SIDEBAR)
        btns.pack(side='right')
        if cmd_refresh:
            tk.Button(btns, text='↻', font=FONT_SMALL, bg=BG_SIDEBAR,
                      fg=TEXT_SEC, relief='flat', cursor='hand2',
                      activebackground=BG_HOVER, activeforeground=TEXT_PRIMARY,
                      command=cmd_refresh).pack(side='left')
        if cmd_add:
            tk.Button(btns, text='＋', font=FONT_SMALL, bg=ACCENT,
                      fg='white', relief='flat', cursor='hand2',
                      activebackground='#3a6ae0',
                      command=cmd_add).pack(side='left', padx=(4, 0))

    def _render_users(self):
        for w in self.users_list_frame.winfo_children():
            w.destroy()
        for u in self.users:
            if u == self.username:
                continue
            key = ('private', u)
            unread = self.unread.get(key, 0)
            row = tk.Frame(self.users_list_frame, bg=BG_SIDEBAR, cursor='hand2')
            row.pack(fill='x')
            av = tk.Label(row, text=u[0].upper(), font=('Segoe UI', 9, 'bold'),
                          bg=GREEN, fg='white', width=2)
            av.pack(side='left', padx=(12, 8), pady=4)
            tk.Label(row, text=u, font=FONT_SANS,
                     fg=TEXT_PRIMARY, bg=BG_SIDEBAR).pack(side='left')
            if unread:
                tk.Label(row, text=str(unread), font=FONT_SMALL,
                         bg=ACCENT, fg='white', padx=5).pack(side='right', padx=8)
            if self.current_chat == key:
                row.config(bg=BG_ITEM_SEL)
                for c in row.winfo_children():
                    if isinstance(c, tk.Label):
                        c.config(bg=BG_ITEM_SEL)
            row.bind('<Button-1>', lambda e, un=u: self._open_private(un))
            for child in row.winfo_children():
                child.bind('<Button-1>', lambda e, un=u: self._open_private(un))
            row.bind('<Enter>', lambda e, r=row: self._on_row_hover(r, True))
            row.bind('<Leave>', lambda e, r=row, k=key: self._on_row_hover(r, False, k))

    def _render_groups(self):
        for w in self.groups_list_frame.winfo_children():
            w.destroy()
        for gname, members in self.groups.items():
            key = ('group', gname)
            unread = self.unread.get(key, 0)
            row = tk.Frame(self.groups_list_frame, bg=BG_SIDEBAR, cursor='hand2')
            row.pack(fill='x')
            av = tk.Label(row, text='#', font=('Segoe UI', 9, 'bold'),
                          bg=ACCENT2, fg='white', width=2)
            av.pack(side='left', padx=(12, 8), pady=4)
            tk.Label(row, text=gname, font=FONT_SANS,
                     fg=TEXT_PRIMARY, bg=BG_SIDEBAR).pack(side='left')
            tk.Label(row, text=f'{len(members)}', font=FONT_SMALL,
                     fg=TEXT_MUTED, bg=BG_SIDEBAR).pack(side='left', padx=4)
            if unread:
                tk.Label(row, text=str(unread), font=FONT_SMALL,
                         bg=ACCENT, fg='white', padx=5).pack(side='right', padx=8)
            if self.current_chat == key:
                row.config(bg=BG_ITEM_SEL)
                for c in row.winfo_children():
                    if isinstance(c, tk.Label):
                        c.config(bg=BG_ITEM_SEL)
            row.bind('<Button-1>', lambda e, gn=gname: self._open_group(gn))
            for child in row.winfo_children():
                child.bind('<Button-1>', lambda e, gn=gname: self._open_group(gn))
            row.bind('<Enter>', lambda e, r=row: self._on_row_hover(r, True))
            row.bind('<Leave>', lambda e, r=row, k=key: self._on_row_hover(r, False, k))

    def _on_row_hover(self, row, enter, key=None):
        if enter:
            row.config(bg=BG_HOVER)
            for c in row.winfo_children():
                if isinstance(c, tk.Label):
                    c.config(bg=BG_HOVER)
        else:
            bg = BG_ITEM_SEL if self.current_chat == key else BG_SIDEBAR
            row.config(bg=bg)
            for c in row.winfo_children():
                if isinstance(c, tk.Label):
                    c.config(bg=bg)

    # ── Chat Area ───────────────────────────────────────────────
    def _build_chat_area(self):
        self.chat_area = tk.Frame(self.main, bg=BG_DARK)
        self.chat_area.pack(side='left', fill='both', expand=True)

        self._show_welcome()

    def _show_welcome(self):
        for w in self.chat_area.winfo_children():
            w.destroy()
        frame = tk.Frame(self.chat_area, bg=BG_DARK)
        frame.place(relx=0.5, rely=0.5, anchor='center')
        tk.Label(frame, text='💬', font=('Segoe UI', 48),
                 bg=BG_DARK, fg=TEXT_MUTED).pack()
        tk.Label(frame, text='เลือกการสนทนาเพื่อเริ่มแชท',
                 font=FONT_TITLE, fg=TEXT_SEC, bg=BG_DARK).pack(pady=8)
        tk.Label(frame, text='คลิกผู้ใช้หรือกลุ่มทางซ้ายมือ',
                 font=FONT_SANS, fg=TEXT_MUTED, bg=BG_DARK).pack()

    def _open_private(self, target):
        self.current_chat = ('private', target)
        self.unread[self.current_chat] = 0
        self._build_chat_panel(f'🔒 {target}', target)
        self._render_users()
        self._render_groups()

    def _open_group(self, gname):
        self.current_chat = ('group', gname)
        self.unread[self.current_chat] = 0
        members = self.groups.get(gname, [])
        subtitle = f'{len(members)} สมาชิก'
        self._build_chat_panel(f'# {gname}', subtitle, is_group=True, gname=gname)
        self._render_users()
        self._render_groups()

    def _build_chat_panel(self, title, subtitle, is_group=False, gname=None):
        for w in self.chat_area.winfo_children():
            w.destroy()

        # Header
        header = tk.Frame(self.chat_area, bg=BG_PANEL, pady=12, padx=16)
        header.pack(fill='x')
        tk.Label(header, text=title, font=FONT_TITLE,
                 fg=TEXT_PRIMARY, bg=BG_PANEL).pack(side='left')
        tk.Label(header, text=subtitle, font=FONT_SMALL,
                 fg=TEXT_SEC, bg=BG_PANEL).pack(side='left', padx=10, pady=2)

        if is_group:
            btn_frame = tk.Frame(header, bg=BG_PANEL)
            btn_frame.pack(side='right')
            tk.Button(btn_frame, text='+ เชิญสมาชิก', font=FONT_SMALL,
                      bg=ACCENT2, fg='white', relief='flat', padx=10, pady=4,
                      cursor='hand2', activebackground='#6a4de0',
                      command=lambda: self._invite_to_group(gname)).pack(side='left', padx=4)
            tk.Button(btn_frame, text='ออกจากกลุ่ม', font=FONT_SMALL,
                      bg=RED, fg='white', relief='flat', padx=10, pady=4,
                      cursor='hand2', activebackground='#d94444',
                      command=lambda: self._leave_group(gname)).pack(side='left')

        # Divider
        tk.Frame(self.chat_area, bg=TEXT_MUTED, height=1).pack(fill='x')

        # Messages area
        self.msg_scroll = ScrollableFrame(self.chat_area, bg=BG_DARK)
        self.msg_scroll.pack(fill='both', expand=True)

        # Load history
        key = self.current_chat
        for sender, text, ts, is_self in self.history.get(key, []):
            self._render_bubble(sender, text, ts, is_self)
        self.msg_scroll.scroll_to_bottom()

        # Input bar
        input_bar = tk.Frame(self.chat_area, bg=BG_PANEL, pady=12, padx=14)
        input_bar.pack(fill='x')

        self.input_var = tk.StringVar()
        entry = tk.Entry(input_bar, textvariable=self.input_var,
                         font=FONT_MSG, bg=BG_INPUT, fg=TEXT_PRIMARY,
                         insertbackground=TEXT_PRIMARY, relief='flat',
                         bd=0, highlightthickness=1,
                         highlightbackground=TEXT_MUTED,
                         highlightcolor=ACCENT)
        entry.pack(side='left', fill='x', expand=True, ipady=10, padx=(0, 10))
        entry.bind('<Return>', lambda e: self._send_message())
        entry.focus()

        tk.Button(input_bar, text='ส่ง ➤', font=FONT_BOLD,
                  bg=ACCENT, fg='white', relief='flat',
                  padx=16, pady=8, cursor='hand2',
                  activebackground='#3a6ae0',
                  command=self._send_message).pack(side='right')

    def _render_bubble(self, sender, text, ts, is_self):
        outer = tk.Frame(self.msg_scroll.inner, bg=BG_DARK, pady=3)
        outer.pack(fill='x', padx=12)

        if is_self:
            container = tk.Frame(outer, bg=BG_DARK)
            container.pack(side='right')
            bubble = tk.Frame(container, bg=BG_MSG_SELF, padx=12, pady=8)
            bubble.pack(anchor='e')
            tk.Label(bubble, text=text, font=FONT_MSG,
                     fg=TEXT_PRIMARY, bg=BG_MSG_SELF,
                     wraplength=400, justify='left').pack(anchor='w')
            tk.Label(bubble, text=ts, font=FONT_TIME,
                     fg='#a0b4d0', bg=BG_MSG_SELF).pack(anchor='e')
        else:
            container = tk.Frame(outer, bg=BG_DARK)
            container.pack(side='left')
            tk.Label(container, text=sender[0].upper(),
                     font=('Segoe UI', 9, 'bold'),
                     bg=ACCENT2, fg='white', width=2,
                     pady=4).pack(side='left', anchor='n', padx=(0, 8))
            right = tk.Frame(container, bg=BG_DARK)
            right.pack(side='left')
            tk.Label(right, text=sender, font=('Segoe UI', 8, 'bold'),
                     fg=TEXT_SEC, bg=BG_DARK).pack(anchor='w')
            bubble = tk.Frame(right, bg=BG_MSG_OTHER, padx=12, pady=8)
            bubble.pack(anchor='w')
            tk.Label(bubble, text=text, font=FONT_MSG,
                     fg=TEXT_PRIMARY, bg=BG_MSG_OTHER,
                     wraplength=400, justify='left').pack(anchor='w')
            tk.Label(bubble, text=ts, font=FONT_TIME,
                     fg=TEXT_MUTED, bg=BG_MSG_OTHER).pack(anchor='e')

    def _send_message(self):
        text = self.input_var.get().strip()
        if not text or not self.current_chat:
            return
        self.input_var.set('')
        kind, target = self.current_chat
        ts = datetime.now().strftime('%H:%M')

        if kind == 'private':
            send_msg(self.sock, {'type': 'private_msg', 'to': target, 'text': text})
        else:
            send_msg(self.sock, {'type': 'group_msg', 'group_name': target, 'text': text})

        key = self.current_chat
        if key not in self.history:
            self.history[key] = []
        self.history[key].append((self.username, text, ts, True))
        self._render_bubble(self.username, text, ts, True)
        self.msg_scroll.scroll_to_bottom()

    # ── Group Actions ───────────────────────────────────────────
    def _create_group(self):
        gname = simpledialog.askstring('สร้างกลุ่ม', 'ชื่อกลุ่มใหม่:', parent=self)
        if gname and gname.strip():
            send_msg(self.sock, {'type': 'create_group', 'group_name': gname.strip()})

    def _invite_to_group(self, gname):
        other_users = [u for u in self.users if u != self.username
                       and u not in self.groups.get(gname, [])]
        if not other_users:
            messagebox.showinfo('เชิญสมาชิก', 'ไม่มีผู้ใช้ที่จะเชิญได้')
            return
        win = tk.Toplevel(self)
        win.title('เชิญสมาชิกเข้ากลุ่ม')
        win.geometry('300x380')
        win.configure(bg=BG_PANEL)
        win.grab_set()

        tk.Label(win, text=f'เชิญเข้ากลุ่ม: {gname}', font=FONT_BOLD,
                 fg=TEXT_PRIMARY, bg=BG_PANEL).pack(pady=14)
        tk.Label(win, text='เลือกผู้ใช้ที่ต้องการเชิญ', font=FONT_SMALL,
                 fg=TEXT_SEC, bg=BG_PANEL).pack()

        listbox = tk.Listbox(win, font=FONT_SANS, bg=BG_INPUT, fg=TEXT_PRIMARY,
                             selectbackground=ACCENT, selectforeground='white',
                             relief='flat', bd=0, highlightthickness=0,
                             activestyle='none')
        listbox.pack(fill='both', expand=True, padx=16, pady=12)
        for u in other_users:
            listbox.insert('end', u)

        def do_invite():
            sel = listbox.curselection()
            if not sel:
                return
            invitee = listbox.get(sel[0])
            send_msg(self.sock, {'type': 'invite_to_group',
                                 'group_name': gname, 'invitee': invitee})
            win.destroy()

        tk.Button(win, text='เชิญ', font=FONT_BOLD, bg=ACCENT2, fg='white',
                  relief='flat', pady=8, cursor='hand2',
                  command=do_invite).pack(fill='x', padx=16, pady=(0, 14))

    def _leave_group(self, gname):
        if messagebox.askyesno('ออกจากกลุ่ม', f'ต้องการออกจากกลุ่ม "{gname}" ใช่ไหม?'):
            send_msg(self.sock, {'type': 'leave_group', 'group_name': gname})
            self.current_chat = None
            self._show_welcome()

    # ── Show Users ──────────────────────────────────────────────
    def _show_users(self):
        send_msg(self.sock, {'type': 'get_users'})

    # ── Network receive loop ────────────────────────────────────
    def _recv_loop(self):
        while True:
            try:
                msg = recv_msg(self.sock)
                if msg is None:
                    self.msg_queue.put(('disconnected',))
                    break
                self.msg_queue.put(('msg', msg))
            except:
                self.msg_queue.put(('disconnected',))
                break

    def _process_queue(self):
        try:
            while True:
                item = self.msg_queue.get_nowait()
                if item[0] == 'disconnected':
                    messagebox.showerror('การเชื่อมต่อ', 'หลุดการเชื่อมต่อจาก server')
                    self.destroy()
                    return
                self._handle_msg(item[1])
        except queue.Empty:
            pass
        self.after(50, self._process_queue)

    def _handle_msg(self, msg):
        t = msg.get('type')

        if t == 'user_list':
            self.users = msg.get('users', [])
            self._render_users()

        elif t == 'group_list':
            self.groups = msg.get('groups', {})
            self._render_groups()

        elif t == 'group_created':
            gname = msg.get('group_name')
            self.groups[gname] = [self.username]
            self._render_groups()

        elif t == 'group_invite':
            gname = msg.get('group_name')
            by = msg.get('invited_by')
            self.groups[gname] = self.groups.get(gname, []) + [self.username]
            self._render_groups()
            self._show_notification(f'คุณถูกเชิญเข้ากลุ่ม "{gname}" โดย {by}')

        elif t == 'invite_ok':
            invitee = msg.get('invitee')
            gname = msg.get('group_name')
            if gname in self.groups and invitee not in self.groups[gname]:
                self.groups[gname].append(invitee)
            self._render_groups()
            self._show_notification(f'เชิญ {invitee} เข้ากลุ่ม "{gname}" สำเร็จ')

        elif t == 'left_group':
            gname = msg.get('group_name')
            self.groups.pop(gname, None)
            self._render_groups()

        elif t == 'private_msg':
            sender = msg.get('from')
            text = msg.get('text')
            ts = msg.get('timestamp')
            key = ('private', sender)
            if key not in self.history:
                self.history[key] = []
            self.history[key].append((sender, text, ts, False))
            if self.current_chat == key:
                self._render_bubble(sender, text, ts, False)
                self.msg_scroll.scroll_to_bottom()
            else:
                self.unread[key] = self.unread.get(key, 0) + 1
                self._render_users()
                self._show_notification(f'💬 {sender}: {text[:30]}')

        elif t == 'private_msg_sent':
            pass  # already added on send

        elif t == 'group_msg':
            gname = msg.get('group_name')
            sender = msg.get('from')
            text = msg.get('text')
            ts = msg.get('timestamp')
            key = ('group', gname)
            if key not in self.history:
                self.history[key] = []
            self.history[key].append((sender, text, ts, False))
            if self.current_chat == key:
                self._render_bubble(sender, text, ts, False)
                self.msg_scroll.scroll_to_bottom()
            else:
                self.unread[key] = self.unread.get(key, 0) + 1
                self._render_groups()
                self._show_notification(f'# {gname} | {sender}: {text[:30]}')

        elif t == 'group_msg_sent':
            pass  # already added on send

        elif t == 'error':
            messagebox.showerror('ข้อผิดพลาด', msg.get('text', 'เกิดข้อผิดพลาด'))

    def _show_notification(self, text):
        notif = tk.Toplevel(self)
        notif.overrideredirect(True)
        notif.attributes('-topmost', True)
        notif.configure(bg=BG_PANEL)
        # Position bottom-right
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        notif.geometry(f'280x54+{sw-296}+{sh-80}')
        tk.Label(notif, text=text, font=FONT_SANS, fg=TEXT_PRIMARY,
                 bg=BG_PANEL, wraplength=260, justify='left',
                 padx=12, pady=10).pack(fill='both', expand=True)
        notif.after(3000, notif.destroy)


if __name__ == '__main__':
    app = ChatApp()
    app.mainloop()