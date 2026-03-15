import tkinter as tk
from tkinter import scrolledtext, messagebox, simpledialog 
import threading 
import socket 
import time 
from client import ChatClient 

class ChatGUI:
    def __init__(self):
        # 1. สร้างหน้าต่างหลัก และซ่อนไว้ก่อน
        self.window = tk.Tk()
        self.window.withdraw() 
        
        self.nickname = None
        self.private_windows = {} # เก็บหน้าต่างแชทส่วนตัว { 'ชื่อเพื่อน': (window, text_area) }
        self.group_windows = {} # เก็บหน้าต่างแชทกลุ่ม { 'ชื่อกลุ่ม': (window, text_area) }

        # 3. สร้างหน้าต่าง Pop-up สำหรับกรอกชื่อ
        dialog = tk.Toplevel(self.window)
        dialog.title("Aura Chat - Login")
        
        # อัปเดตสถานะหน้าต่างเพื่อคำนวณจุดกึ่งกลางหน้าจอได้อย่างแม่นยำ
        dialog.update_idletasks() 
        
        dialog_width = 500
        dialog_height = 600
        screen_width = dialog.winfo_screenwidth()
        screen_height = dialog.winfo_screenheight()
        x_cordinate = int((screen_width/2) - (dialog_width/2))
        y_cordinate = int((screen_height/2) - (dialog_height/2))
        
        # ตั้งค่าขนาดและตำแหน่งหน้าต่างกรอกชื่อ
        dialog.geometry(f"{dialog_width}x{dialog_height}+{x_cordinate}+{y_cordinate}")
        dialog.configure(bg="#2C2F33")
        dialog.resizable(False, False) 
        
        # ดึงความสนใจมาที่หน้าต่างนี้ (ไม่ต้องใช้ transient เพื่อป้องกันหน้าต่างหาย)
        dialog.grab_set()

        # สร้าง Container เพื่อจัดให้อยู่ตรงกลางหน้าต่าง
        container = tk.Frame(dialog, bg="#2C2F33")
        container.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        # สร้าง Frame สำหรับ IP และ Port ให้อยู่ข้างกัน
        ip_port_frame = tk.Frame(container, bg="#2C2F33")
        ip_port_frame.pack(pady=(0, 15))

        # --- ส่วนของ IP ---
        ip_frame = tk.Frame(ip_port_frame, bg="#2C2F33")
        ip_frame.pack(side=tk.LEFT, padx=(0, 5))
        
        ip_label = tk.Label(ip_frame, text="IP:", font=("Arial", 10), bg="#2C2F33", fg="#99AAB5")
        ip_label.pack(pady=(0, 5))

        ip_entry = tk.Entry(ip_frame, font=("Arial", 12), justify="center", bg="#40444B", fg="white", insertbackground="white", borderwidth=0, width=14)
        ip_entry.insert(0, "127.0.0.1") # ตั้งค่าเริ่มต้นเป็น localhost
        ip_entry.pack(ipadx=10, ipady=5)

        # --- ส่วนของ Port ---
        port_frame = tk.Frame(ip_port_frame, bg="#2C2F33")
        port_frame.pack(side=tk.LEFT, padx=(5, 0))

        port_label = tk.Label(port_frame, text="Port:", font=("Arial", 10), bg="#2C2F33", fg="#99AAB5")
        port_label.pack(pady=(0, 5))

        port_entry = tk.Entry(port_frame, font=("Arial", 12), justify="center", bg="#40444B", fg="white", insertbackground="white", borderwidth=0, width=6)
        port_entry.insert(0, "5000") # ตั้งค่าเริ่มต้นเป็น 5000
        port_entry.pack(ipadx=10, ipady=5)

        # ป้ายข้อความชื่อเล่น
        name_label = tk.Label(container, text="กรุณาใส่ชื่อเล่นของคุณ:", font=("Arial", 12), bg="#2C2F33", fg="white")
        name_label.pack(pady=(0, 10))

        # ช่องกรอกชื่อ
        entry = tk.Entry(container, font=("Arial", 12), justify="center", bg="#40444B", fg="white", insertbackground="white", borderwidth=0)
        entry.pack(ipadx=10, ipady=5)
        entry.focus() # ให้เคอร์เซอร์ไปกะพริบรอที่ช่องนี้เลย

        # ฟังก์ชันเมื่อกดปุ่มตกลง หรือกด Enter
        def on_submit(event=None):
            self.nickname = entry.get().strip()
            self.server_ip = ip_entry.get().strip()
            port_str = port_entry.get().strip()
            
            # ถ้าไม่ได้กรอก IP ให้ใช้ localhost
            if not self.server_ip:
                self.server_ip = "127.0.0.1"
                
            # ตรวจสอบว่าพอร์ตเป็นตัวเลขหรือไม่
            try:
                self.server_port = int(port_str) if port_str else 5000
            except ValueError:
                messagebox.showerror("Invalid Port", "กรุณาระบุ Port เป็นตัวเลข")
                port_entry.focus()
                return
                
            if self.nickname:
                dialog.grab_release()
                dialog.destroy()
                self.connect_and_start() # ไปเชื่อมต่อ Server
            else:
                entry.focus() # ถ้าไม่ได้พิมพ์อะไร ให้เด้งกลับไปที่ช่องพิมพ์
                
        # ฟังก์ชันเมื่อกดกากบาทปิดหน้าต่างกรอกชื่อ
        def on_cancel():
            dialog.destroy()
            self.window.destroy()

        # ผูกปุ่ม Enter เข้ากับฟังก์ชันตกลง
        entry.bind("<Return>", on_submit)
        ip_entry.bind("<Return>", lambda e: port_entry.focus()) # กด Enter ที่ช่อง IP ให้ไปช่อง Port
        port_entry.bind("<Return>", lambda e: entry.focus()) # กด Enter ที่ช่อง Port ให้ไปช่องชื่อ
        
        # ปุ่มตกลง
        btn = tk.Button(container, text="เข้าสู่ห้องแชท", command=on_submit, bg="#7289DA", fg="white", font=("Arial", 10, "bold"), activebackground="#5b6eae", activeforeground="white", cursor="hand2", borderwidth=0)
        btn.pack(pady=15, ipadx=10, ipady=3)

        # ผูกปุ่มกากบาท X กับฟังก์ชันยกเลิก
        dialog.protocol("WM_DELETE_WINDOW", on_cancel)
        
        # 4. เริ่มการทำงานของ GUI (เปิด Loop)
        self.window.mainloop() 

    def connect_and_start(self):
        # ตั้งค่าขนาดหน้าต่างหลักรอไว้
        self.window.geometry("700x600") 
        
        try: 
            # พยายามเชื่อมต่อเข้า Server
            self.client = ChatClient(self.server_ip, self.server_port, self.nickname) 
        except Exception as e: 
            # ตรวจสอบว่า IP ที่กรอกมาเป็น IP ของเครื่องตัวเองหรือไม่
            import socket
            local_ips = ['127.0.0.1', 'localhost', '0.0.0.0']
            try:
                hostname = socket.gethostname()
                local_ips.append(socket.gethostbyname(hostname))
                _, _, ips = socket.gethostbyname_ex(hostname)
                local_ips.extend(ips)
            except:
                pass
                
            # ถ้าเชื่อมต่อไม่สำเร็จ ให้เช็คว่าเป็น IP เครื่องตัวเองหรือไม่
            if self.server_ip in local_ips:
                try:
                    import server
                    # เริ่มการทำงานของ Server ใน Thread ใหม่
                    print("ไม่พบเซิร์ฟเวอร์ในระบบ กำลังสร้างเซิร์ฟเวอร์ส่วนตัว...")
                    server.PORT = self.server_port
                    server_thread = threading.Thread(target=server.receive, daemon=True)
                    server_thread.start()
                    
                    # รอให้ Server เริ่มทำงานให้เรียบร้อย
                    import time
                    time.sleep(0.5)
                    
                    # พยายามเชื่อมต่ออีกครั้ง
                    self.client = ChatClient(self.server_ip, self.server_port, self.nickname) 
                except Exception as inner_e:
                    print(f"Error starting auto-server: {inner_e}")
                    messagebox.showerror("Connection Error", f"ไม่สามารถสร้างหรือเชื่อมต่อเซิร์ฟเวอร์ส่วนตัวได้\n{inner_e}")
                    self.window.destroy() 
                    return
            else:
                # ถ้าเชื่อมต่อ IP อื่น (ไม่ใช่เครื่องตัวเอง) แล้วไม่สำเร็จ
                print(f"Error connecting: {e}") 
                messagebox.showerror("Connection Error", f"ไม่สามารถเชื่อมต่อเซิร์ฟเวอร์ปลายทางได้\n{e}")
                self.window.destroy() 
                return 
            
        # ถ้าเชื่อมต่อสำเร็จ ให้วาดหน้าต่างแชท
        self.setup_gui() 
        
    def setup_gui(self): 
        # โชว์หน้าต่างหลัก
        self.window.deiconify() 
        self.window.title(f"Aura Chat - {self.nickname}") 
        
        BG_COLOR = "#2C2F33"        
        TEXT_BG = "#23272A"         
        ENTRY_BG = "#40444B"        
        TEXT_COLOR = "#FFFFFF"      
        BTN_COLOR = "#7289DA"       
        BTN_ACTIVE = "#5b6eae"      
        FONT_MAIN = ("Arial", 11)   
        
        self.window.configure(bg=BG_COLOR) 

        # Create a main frame to hold chat area and users area
        main_frame = tk.Frame(self.window, bg=BG_COLOR)
        main_frame.pack(fill=tk.BOTH, expand=True)

        chat_frame = tk.Frame(main_frame, bg=BG_COLOR)
        chat_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        users_frame = tk.Frame(main_frame, bg=BG_COLOR, width=150)
        users_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 20), pady=(20, 10))

        # Online users list label
        users_label = tk.Label(users_frame, text="🟢 ผู้ใช้ออนไลน์", font=("Arial", 11, "bold"), bg=BG_COLOR, fg="#43b581")
        users_label.pack(pady=(0, 5), anchor="w")

        # Listbox for users
        self.users_listbox = tk.Listbox(
            users_frame, bg=TEXT_BG, fg=TEXT_COLOR, font=FONT_MAIN,
            borderwidth=0, highlightthickness=0, selectbackground=BTN_ACTIVE
        )
        self.users_listbox.pack(fill=tk.BOTH, expand=True)

        # ปุ่มสร้างกลุ่ม
        create_group_btn = tk.Button(
            users_frame, text="สร้างกลุ่มใหม่", bg=BTN_COLOR, fg="white",
            font=("Arial", 9, "bold"), borderwidth=0,
            activebackground=BTN_ACTIVE, activeforeground="white",
            cursor="hand2", command=self.create_group_dialog
        )
        create_group_btn.pack(fill=tk.X, pady=(5, 0), ipady=3)

        def on_user_double_click(event):
            selection = self.users_listbox.curselection()
            if selection:
                user_text = self.users_listbox.get(selection[0])
                user = user_text.replace(" (You)", "")
                if user != self.nickname:
                    self.open_private_chat(user)
                    
        self.users_listbox.bind("<Double-1>", on_user_double_click)

        # กล่องแสดงประวัติแชท
        self.text_area = scrolledtext.ScrolledText( 
            chat_frame, bg=TEXT_BG, fg=TEXT_COLOR, font=FONT_MAIN, 
            wrap=tk.WORD, borderwidth=0, padx=10, pady=10 
        )
        self.text_area.pack(padx=(20, 10), pady=(20, 10), fill=tk.BOTH, expand=True) 
        self.text_area.config(state='disabled') 

        # สร้าง Tag สำหรับจัดตำแหน่งข้อความ ซ้าย/ขวา/กลาง และสี
        self.text_area.tag_configure("right", justify="right", foreground="#7289DA") # ข้อความเราสีฟ้า
        self.text_area.tag_configure("left", justify="left", foreground="#FFFFFF")   # ข้อความคนอื่นสีขาว
        self.text_area.tag_configure("center", justify="center", foreground="#99AAB5") # ข้อความระบบสีเทา
        self.text_area.tag_configure("private_send", justify="right", foreground="#FF69B4") # สีชมพูสำหรับแชทส่วนตัว (ส่ง)
        self.text_area.tag_configure("private_recv", justify="left", foreground="#FF69B4") # สีชมพูสำหรับแชทส่วนตัว (รับ)
        self.text_area.tag_configure("system", justify="center", foreground="#F04747") # สีแดงสำหรับข้อผิดพลาด

        # กรอบด้านล่างสำหรับใส่ช่องพิมพ์และปุ่มส่ง
        bottom_frame = tk.Frame(chat_frame, bg=BG_COLOR) 
        bottom_frame.pack(padx=(20, 10), pady=(0, 20), fill=tk.X) 

        # ช่องพิมพ์ข้อความ
        self.input_area = tk.Entry(
            bottom_frame, bg=ENTRY_BG, fg=TEXT_COLOR, font=("Arial", 12), # สร้างช่องพิมพ์ข้อความ
            borderwidth=0, insertbackground="white" # insertbackground="white" คือการกำหนดสีของเส้นกระพริบในช่องพิมพ์ข้อความ
        )
        self.input_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10), ipady=8)
        self.input_area.bind("<Return>", lambda event: self.write())

        # ปุ่มส่งข้อความ
        self.send_button = tk.Button( 
            bottom_frame, text="ส่งข้อความ", bg=BTN_COLOR, fg="white", 
            font=("Arial", 10, "bold"), borderwidth=0, 
            activebackground=BTN_ACTIVE, activeforeground="white", 
            cursor="hand2", command=self.write # กดปุ่มส่งข้อความเรียกฟังก์ชัน write
        )
        self.send_button.pack(side=tk.RIGHT, ipadx=15, ipady=6) 

        # เริ่ม Thread ผู้ช่วยสำหรับรอรับข้อความ
        self.running = True # กำหนดให้ self.running เป็น True เพื่อให้ Thread ทำงาน
        rcv_thread = threading.Thread(target=self.receive_loop, daemon=True) # สร้าง Thread สำหรับ Client เพื่อรอรับข้อความ
        rcv_thread.start() # เริ่ม Thread

        # จัดการการปิดหน้าต่างอย่างปลอดภัย
        self.window.protocol("WM_DELETE_WINDOW", self.on_closing) 

    def write(self):
        # ฟังก์ชันส่งข้อความ
        message = self.input_area.get() # ดึงข้อความจากช่องพิมพ์
        if message:
            self.client.send_message(message) # ส่งข้อความไปยังฟังก์ชัน send_message ของ client
            self.input_area.delete(0, tk.END) # ลบข้อความออกจากช่องพิมพ์

    def open_private_chat(self, target_user):
        if target_user in self.private_windows and self.private_windows[target_user][0].winfo_exists():
            # ถ้ามีหน้าต่างอยู่แล้ว ให้เด้งขึ้นมา
            self.private_windows[target_user][0].lift()
            self.private_windows[target_user][0].focus_force()
            return
            
        # สร้างหน้าต่างใหม่
        pm_window = tk.Toplevel(self.window)
        pm_window.title(f"แชทส่วนตัวกับ {target_user}")
        pm_window.geometry("400x500")
        pm_window.configure(bg="#2C2F33")
        
        text_area = scrolledtext.ScrolledText( 
            pm_window, bg="#23272A", fg="#FFFFFF", font=("Arial", 11), 
            wrap=tk.WORD, borderwidth=0, padx=10, pady=10 
        )
        text_area.pack(padx=10, pady=10, fill=tk.BOTH, expand=True) 
        text_area.tag_configure("me", justify="right", foreground="#7289DA")
        text_area.tag_configure("them", justify="left", foreground="#FF69B4")
        text_area.config(state='disabled')
        
        input_frame = tk.Frame(pm_window, bg="#2C2F33")
        input_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        entry = tk.Entry(input_frame, bg="#40444B", fg="#FFFFFF", font=("Arial", 11), borderwidth=0, insertbackground="white")
        entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, ipady=5)
        
        def send_pm(event=None):
            msg = entry.get()
            if msg:
                # ส่งหา Server เพื่อเริ่มส่งแชทส่วนตัว
                self.client.send_message(f"PRIVATE:{target_user}:{msg}")
                # แสดงข้อความของตัวเองในหน้าจอทันที
                text_area.config(state='normal')
                text_area.insert(tk.END, f"คุณ: {msg}\n", "me")
                text_area.config(state='disabled')
                text_area.yview(tk.END)
                entry.delete(0, tk.END)
                
        entry.bind("<Return>", send_pm)
        
        btn = tk.Button(input_frame, text="ส่ง", bg="#7289DA", fg="white", borderwidth=0, command=send_pm, cursor="hand2")
        btn.pack(side=tk.RIGHT, padx=(5, 0), ipadx=10, ipady=3)
        
        self.private_windows[target_user] = (pm_window, text_area)
        
        def on_close():
            pm_window.destroy()
            if target_user in self.private_windows:
                del self.private_windows[target_user]
                
        pm_window.protocol("WM_DELETE_WINDOW", on_close)

    def handle_private_message(self, sender, message):
        # เปิดหน้าต่างแชทถ้ายังไม่ได้เปิด
        if sender not in self.private_windows or not self.private_windows[sender][0].winfo_exists():
            self.open_private_chat(sender)
            
        _, text_area = self.private_windows[sender]
        text_area.config(state='normal')
        text_area.insert(tk.END, f"{sender}: {message}\n", "them")
        text_area.config(state='disabled')
        text_area.yview(tk.END)

    # ==================== ระบบแชทกลุ่ม ====================

    def create_group_dialog(self):
        group_name = simpledialog.askstring("สร้างกลุ่มใหม่", "ตั้งชื่อกลุ่ม:", parent=self.window)
        if group_name and group_name.strip():
            group_name = group_name.strip()
            self.client.send_message(f"CREATE_GROUP:{group_name}")

    def open_group_chat(self, group_name):
        if group_name in self.group_windows and self.group_windows[group_name][0].winfo_exists():
            self.group_windows[group_name][0].lift()
            self.group_windows[group_name][0].focus_force()
            return

        gw = tk.Toplevel(self.window)
        gw.title(f"กลุ่ม: {group_name}")
        gw.geometry("450x550")
        gw.configure(bg="#2C2F33")

        # ปุ่มเชิญเพื่อนด้านบน
        top_frame = tk.Frame(gw, bg="#2C2F33")
        top_frame.pack(fill=tk.X, padx=10, pady=(10, 0))

        invite_btn = tk.Button(
            top_frame, text="เชิญเพื่อนเข้ากลุ่ม", bg="#43b581", fg="white",
            font=("Arial", 9, "bold"), borderwidth=0, cursor="hand2",
            command=lambda: self.invite_to_group(group_name)
        )
        invite_btn.pack(side=tk.RIGHT, ipadx=8, ipady=2)

        group_label = tk.Label(top_frame, text=f"กลุ่ม: {group_name}", font=("Arial", 11, "bold"), bg="#2C2F33", fg="#43b581")
        group_label.pack(side=tk.LEFT)

        text_area = scrolledtext.ScrolledText(
            gw, bg="#23272A", fg="#FFFFFF", font=("Arial", 11),
            wrap=tk.WORD, borderwidth=0, padx=10, pady=10
        )
        text_area.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        text_area.tag_configure("me", justify="right", foreground="#7289DA")
        text_area.tag_configure("others", justify="left", foreground="#FFFFFF")
        text_area.tag_configure("system", justify="center", foreground="#99AAB5")
        text_area.config(state='disabled')

        input_frame = tk.Frame(gw, bg="#2C2F33")
        input_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

        entry = tk.Entry(input_frame, bg="#40444B", fg="#FFFFFF", font=("Arial", 11), borderwidth=0, insertbackground="white")
        entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, ipady=5)

        def send_group_msg(event=None):
            msg = entry.get()
            if msg:
                self.client.send_message(f"GROUP_MSG:{group_name}:{msg}")
                text_area.config(state='normal')
                text_area.insert(tk.END, f"คุณ: {msg}\n", "me")
                text_area.config(state='disabled')
                text_area.yview(tk.END)
                entry.delete(0, tk.END)

        entry.bind("<Return>", send_group_msg)

        btn = tk.Button(input_frame, text="ส่ง", bg="#7289DA", fg="white", borderwidth=0, command=send_group_msg, cursor="hand2")
        btn.pack(side=tk.RIGHT, padx=(5, 0), ipadx=10, ipady=3)

        self.group_windows[group_name] = (gw, text_area)

        def on_close():
            gw.destroy()
            if group_name in self.group_windows:
                del self.group_windows[group_name]

        gw.protocol("WM_DELETE_WINDOW", on_close)

    def invite_to_group(self, group_name):
        target = simpledialog.askstring("เชิญเพื่อน", f"พิมพ์ชื่อเพื่อนที่ต้องการเชิญเข้ากลุ่ม '{group_name}':", parent=self.window)
        if target and target.strip():
            target = target.strip()
            self.client.send_message(f"INVITE:{group_name}:{target}")

    def handle_group_invite(self, group_name, sender):
        result = messagebox.askyesno("คำเชิญเข้ากลุ่ม", f"{sender} เชิญคุณเข้ากลุ่ม '{group_name}'\nคุณต้องการเข้าร่วมหรือไม่?")
        if result:
            self.client.send_message(f"JOIN_GROUP:{group_name}")

    def handle_group_message(self, group_name, sender, message):
        if group_name not in self.group_windows or not self.group_windows[group_name][0].winfo_exists():
            self.open_group_chat(group_name)
        _, text_area = self.group_windows[group_name]
        text_area.config(state='normal')
        text_area.insert(tk.END, f"{sender}: {message}\n", "others")
        text_area.config(state='disabled')
        text_area.yview(tk.END)

    def handle_group_system(self, group_name, system_msg):
        if group_name not in self.group_windows or not self.group_windows[group_name][0].winfo_exists():
            self.open_group_chat(group_name)
        _, text_area = self.group_windows[group_name]
        text_area.config(state='normal')
        text_area.insert(tk.END, f"{system_msg}\n", "system")
        text_area.config(state='disabled')
        text_area.yview(tk.END)

    def receive_loop(self):
        while self.running:
            try:
                message = self.client.receive() # รับข้อความจาก client
                if message:
                    if message.startswith("USERS:"):
                        users = message[6:].split(",")
                        self.users_listbox.delete(0, tk.END)
                        for user in users:
                            if user == self.nickname:
                                self.users_listbox.insert(tk.END, f"{user} (You)")
                            else:
                                self.users_listbox.insert(tk.END, user)
                        continue

                    if message.startswith("PRIVATE_RECV:"):
                        parts = message.split(":", 2)
                        if len(parts) >= 3:
                            sender = parts[1]
                            msg = parts[2]
                            self.window.after(0, lambda s=sender, m=msg: self.handle_private_message(s, m))
                        continue

                    # === รับการสร้างกลุ่มสำเร็จ -> เปิดหน้าต่างกลุ่ม ===
                    if message.startswith("GROUP_CREATED:"):
                        gname = message.split(":", 1)[1]
                        self.window.after(0, lambda g=gname: self.open_group_chat(g))
                        continue

                    # === รับคำเชิญเข้ากลุ่ม ===
                    if message.startswith("GROUP_INVITE:"):
                        parts = message.split(":", 2)
                        if len(parts) >= 3:
                            gname = parts[1]
                            sender = parts[2]
                            self.window.after(0, lambda g=gname, s=sender: self.handle_group_invite(g, s))
                        continue

                    # === ตอบรับเข้ากลุ่มสำเร็จ -> เปิดหน้าต่าง ===
                    if message.startswith("GROUP_JOINED:"):
                        gname = message.split(":", 1)[1]
                        self.window.after(0, lambda g=gname: self.open_group_chat(g))
                        continue

                    # === รับข้อความจากกลุ่ม ===
                    if message.startswith("GROUP_RECV:"):
                        parts = message.split(":", 3)
                        if len(parts) >= 4:
                            gname = parts[1]
                            sender = parts[2]
                            msg = parts[3]
                            self.window.after(0, lambda g=gname, s=sender, m=msg: self.handle_group_message(g, s, m))
                        continue

                    # === รับข้อความระบบของกลุ่ม ===
                    if message.startswith("GROUP_SYSTEM:"):
                        parts = message.split(":", 2)
                        if len(parts) >= 3:
                            gname = parts[1]
                            sys_msg = parts[2]
                            self.window.after(0, lambda g=gname, m=sys_msg: self.handle_group_system(g, m))
                        continue

                    self.text_area.config(state='normal') # กำหนดให้ self.text_area เป็น normal เพื่อให้สามารถแก้ไขได้
                    # เช็คว่าใครเป็นคนส่งเพื่อใช้ Tag จัดหน้า
                    if message.startswith("[System]:"):
                        self.text_area.insert(tk.END, message + '\n', "system")
                    elif message.startswith(f"{self.nickname}:"): # ถ้าข้อความขึ้นต้นด้วยชื่อเล่นของตัวเอง
                        self.text_area.insert(tk.END, message + '\n', "right") # แสดงข้อความทางขวา
                    elif "เข้าร่วมแชทแล้ว!" in message or "ออกจากแชทแล้ว!" in message: # ถ้าข้อความมีคำว่า "เข้าร่วมแชทแล้ว!" หรือ "ออกจากแชทแล้ว!"
                        self.text_area.insert(tk.END, message + '\n', "center") # แสดงข้อความตรงกลาง
                    else: # ถ้าข้อความไม่ได้ขึ้นต้นด้วยชื่อเล่นของตัวเองและไม่ได้มีคำว่า "เข้าร่วมแชทแล้ว!" หรือ "ออกจากแชทแล้ว!"
                        self.text_area.insert(tk.END, message + '\n', "left") # แสดงข้อความทางซ้าย
                    self.text_area.config(state='disabled') # กำหนดให้ self.text_area เป็น disabled เพื่อไม่ให้สามารถแก้ไขได้
                    self.text_area.yview(tk.END) # เลื่อน self.text_area ไปยังข้อความล่าสุด
            except ConnectionAbortedError as e:
                # กรณีโดนเตะออกจากเซิร์ฟเวอร์ (เช่น IP ไม่ถูกต้อง)
                self.running = False
                messagebox.showerror("Connection Rejected", str(e))
                self.window.destroy()
            except Exception as e:
                pass
                
    def on_closing(self): 
        # ฟังก์ชันเมื่อกดกากบาทปิดหน้าต่าง
        self.running = False 
        self.window.destroy() 
        if hasattr(self, 'client') and hasattr(self.client, 'sock'): 
            self.client.sock.close() 

if __name__ == "__main__": 
    gui = ChatGUI()
