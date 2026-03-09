import tkinter as tk
from tkinter import scrolledtext, messagebox 
import threading 
import socket 
import time 
from client import ChatClient 
import server 

class ChatGUI: 
    def __init__(self):
        # 1. รัน server อัตโนมัติด้วย Thread เบื้องหลัง
        # threading.Thread(target=self.start_server, daemon=True) คือการสร้าง Thread ใหม่
        # target=self.start_server คือการกำหนดให้ Thread นี้ทำงานที่ฟังก์ชัน start_server
        # daemon=True คือการกำหนดให้ Thread นี้เป็น Daemon Thread ซึ่งจะทำงานเบื้องหลังและจะถูกปิดเมื่อโปรแกรมหลักปิด
        server_thread = threading.Thread(target=self.start_server, daemon=True)
        server_thread.start() 
        
        # หน่วงเวลารอ Server รันให้เสร็จ
        time.sleep(0.5)
        
        # 2. สร้างหน้าต่างหลัก และซ่อนไว้ก่อน
        self.window = tk.Tk()
        self.window.withdraw() 
        
        self.nickname = None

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

        # ป้ายข้อความ IP
        ip_label = tk.Label(container, text="IP:", font=("Arial", 10), bg="#2C2F33", fg="#99AAB5")
        ip_label.pack(pady=(0, 5))

        # ช่องกรอก IP
        ip_entry = tk.Entry(container, font=("Arial", 12), justify="center", bg="#40444B", fg="white", insertbackground="white", borderwidth=0)
        ip_entry.insert(0, "127.0.0.1") # ตั้งค่าเริ่มต้นเป็น localhost
        ip_entry.pack(ipadx=10, ipady=5, pady=(0, 15))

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
            
            # ถ้าไม่ได้กรอก IP ให้ใช้ localhost
            if not self.server_ip:
                self.server_ip = "127.0.0.1"
                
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
        ip_entry.bind("<Return>", lambda e: entry.focus()) # กด Enter ที่ช่อง IP ให้ไปช่องชื่อ
        
        # ปุ่มตกลง
        btn = tk.Button(container, text="เข้าสู่ห้องแชท", command=on_submit, bg="#7289DA", fg="white", font=("Arial", 10, "bold"), activebackground="#5b6eae", activeforeground="white", cursor="hand2", borderwidth=0)
        btn.pack(pady=15, ipadx=10, ipady=3)

        # ผูกปุ่มกากบาท X กับฟังก์ชันยกเลิก
        dialog.protocol("WM_DELETE_WINDOW", on_cancel)
        
        # 4. เริ่มการทำงานของ GUI (เปิด Loop)
        self.window.mainloop() 

    def connect_and_start(self):
        # ตั้งค่าขนาดหน้าต่างหลักรอไว้
        self.window.geometry("500x600") 
        
        try: 
            # พยายามเชื่อมต่อเข้า Server
            self.client = ChatClient(self.server_ip, 5000, self.nickname) 
        except Exception as e: 
            # ถ้าเชื่อมต่อไม่สำเร็จ ให้แจ้งเตือนและปิดโปรแกรม
            print(f"Error connecting: {e}") 
            messagebox.showerror("Connection Error", f"ไม่สามารถเชื่อมต่อเซิร์ฟเวอร์ได้\n{e}")
            self.window.destroy() 
            return 
            
        # ถ้าเชื่อมต่อสำเร็จ ให้วาดหน้าต่างแชท
        self.setup_gui() 
        
    def start_server(self):
        # ฟังก์ชันเช็คและรันเซิร์ฟเวอร์ (จะรันแค่ตอนทดสอบบนเครื่องตัวเองเท่านั้น)
        test_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        result = test_socket.connect_ex(('127.0.0.1', 5000))
        test_socket.close()
        
        if result == 0: 
            print("พบ Server เดิมทำงานอยู่แล้ว เข้าสู่โหมด Client เท่านั้น")
        else:
            print("ยังไม่มี Server รันอยู่... กำลังเริ่มรัน Server ให้โดยอัตโนมัติ")
            server.receive() 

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

        # กล่องแสดงประวัติแชท
        self.text_area = scrolledtext.ScrolledText( 
            self.window, bg=TEXT_BG, fg=TEXT_COLOR, font=FONT_MAIN, 
            wrap=tk.WORD, borderwidth=0, padx=10, pady=10 
        )
        self.text_area.pack(padx=20, pady=(20, 10), fill=tk.BOTH, expand=True) 
        self.text_area.config(state='disabled') 

        # สร้าง Tag สำหรับจัดตำแหน่งข้อความ ซ้าย/ขวา/กลาง และสี
        self.text_area.tag_configure("right", justify="right", foreground="#7289DA") # ข้อความเราสีฟ้า
        self.text_area.tag_configure("left", justify="left", foreground="#FFFFFF")   # ข้อความคนอื่นสีขาว
        self.text_area.tag_configure("center", justify="center", foreground="#99AAB5") # ข้อความระบบสีเทา

        # กรอบด้านล่างสำหรับใส่ช่องพิมพ์และปุ่มส่ง
        bottom_frame = tk.Frame(self.window, bg=BG_COLOR) 
        bottom_frame.pack(padx=20, pady=(0, 20), fill=tk.X) 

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

    def receive_loop(self):
        while self.running:
            message = self.client.receive() # รับข้อความจาก client
            if message:
                self.text_area.config(state='normal') # กำหนดให้ self.text_area เป็น normal เพื่อให้สามารถแก้ไขได้
                # เช็คว่าใครเป็นคนส่งเพื่อใช้ Tag จัดหน้า
                if message.startswith(f"{self.nickname}:"): # ถ้าข้อความขึ้นต้นด้วยชื่อเล่นของตัวเอง
                    self.text_area.insert(tk.END, message + '\n', "right") # แสดงข้อความทางขวา
                elif "เข้าร่วมแชทแล้ว!" in message or "ออกจากแชทแล้ว!" in message: # ถ้าข้อความมีคำว่า "เข้าร่วมแชทแล้ว!" หรือ "ออกจากแชทแล้ว!"
                    self.text_area.insert(tk.END, message + '\n', "center") # แสดงข้อความตรงกลาง
                else: # ถ้าข้อความไม่ได้ขึ้นต้นด้วยชื่อเล่นของตัวเองและไม่ได้มีคำว่า "เข้าร่วมแชทแล้ว!" หรือ "ออกจากแชทแล้ว!"
                    self.text_area.insert(tk.END, message + '\n', "left") # แสดงข้อความทางซ้าย
                self.text_area.config(state='disabled') # กำหนดให้ self.text_area เป็น disabled เพื่อไม่ให้สามารถแก้ไขได้
                self.text_area.yview(tk.END) # เลื่อน self.text_area ไปยังข้อความล่าสุด
                
    def on_closing(self): 
        # ฟังก์ชันเมื่อกดกากบาทปิดหน้าต่าง
        self.running = False 
        self.window.destroy() 
        if hasattr(self, 'client') and hasattr(self.client, 'sock'): 
            self.client.sock.close() 

if __name__ == "__main__": 
    gui = ChatGUI()
