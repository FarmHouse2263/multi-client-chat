import socket

class ChatClient: 
    def __init__(self, host, port, nickname):
        # เตรียมการเชื่อมต่อ: สร้างท่อเครือข่าย Socket และเชื่อมไปที่ Server
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM) # สร้าง Socket
        self.sock.settimeout(3.0) # ตั้งเวลา 3 วินาที เผื่อเชื่อมต่อไม่ได้จะได้ไม่ค้าง
        self.sock.connect((host, port)) # เชื่อมต่อ Server
        self.sock.settimeout(None) # ยกเลิกการจำกัดเวลา เพื่อให้แชทได้อย่างต่อเนื่อง
        self.nickname = nickname # เก็บชื่อเล่นไว้ใน self.nickname

    def send_message(self, msg): 
        # รวมชื่อเข้ากับข้อความและส่งไปยังฝั่ง Server
        message = f"{self.nickname}: {msg}" # แสดงชื่อและข้อความ
        self.sock.send(message.encode('utf-8')) # ส่งข้อความไปยัง Server ผ่าน Socket

    def receive(self): 
        # รอรับข้อมูล ถ้าระบบต้องการชื่อ (NICK) ก็ส่งชื่อไป ถ้าเป็นข้อความปกติก็ส่งต่อให้ GUI
        try: 
            message = self.sock.recv(1024).decode('utf-8') # รับข้อความจาก Server
            if message.startswith('ERROR:'):
                raise ConnectionAbortedError(message)
            if message == 'NICK': # ถ้าข้อความคือ 'NICK' ให้ส่งชื่อเล่นไปยัง Server
                self.sock.send(self.nickname.encode('utf-8')) # ส่งชื่อเล่นไปยัง Server
                return None
            return message # ส่งข้อความไปยัง GUI
        except: 
            self.sock.close()
            return None 
