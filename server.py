import socket
import threading

HOST = '[IP_ADDRESS]' # รับการเชื่อมต่อจากทุก IP ในวงแลน
PORT = 5000

clients = []
nicknames = []

def broadcast(message): 
    # ทำหน้าที่ส่งข้อความกระจายไปยังผู้ใช้ (client) ทุกคนที่กำลังเชื่อมต่ออยู่
    for client in clients: 
        try: 
            client.send(message) 
        except: 
            continue 

def handle(client): 
    # ฟังข้อความจากผู้ใช้แต่ละคน พิมพ์มาปุ๊บก็ส่งต่อให้ broadcast นำไปกระจาย
    # หากผู้ใช้หลุดการเชื่อมต่อ จะลบออกจากระบบและแจ้งให้คนอื่นๆ ทราบ
    while True: 
        try: 
            message = client.recv(1024)  # client.recv(1024) คือการรับข้อความจาก client แบบ buffer size 1024 bytes
            broadcast(message) # broadcast(message) คือการส่งข้อความไปยัง client ทุกคนที่กำลังเชื่อมต่ออยู่

        except: 
            index = clients.index(client) # clients.index(client) คือการหา index ของ client ใน list clients
            clients.remove(client) # clients.remove(client) คือการลบ client ออกจาก list clients
            client.close() # client.close() คือการปิดการเชื่อมต่อกับ client
            nickname = nicknames[index] # nicknames[index] คือการหาชื่อเล่นของ client
            broadcast(f'{nickname} ออกจากแชทแล้ว!'.encode('utf-8')) # broadcast(f'{nickname} ออกจากแชทแล้ว!'.encode('utf-8')) คือการส่งข้อความไปยัง client ทุกคนที่กำลังเชื่อมต่ออยู่
            nicknames.remove(nickname) # nicknames.remove(nickname) คือการลบชื่อเล่นของ client ออกจาก list nicknames
            break 

def receive():
    # ฟังก์ชันเริ่มระบบ: เปิดพอร์ต 5000 รอรับการเชื่อมต่อใหม่ 
    # ไปขอชื่อเล่น เซฟเก็บไว้ ประกาศต้อนรับ แล้วแยก Thread ไปตัวต่อตัวเพื่อดูแล
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM) # สร้าง Socket สำหรับ Server
    server.bind((HOST, PORT)) # ผูก Socket เข้ากับ IP และ Port
    server.listen() # เริ่มรับการเชื่อมต่อ
    print("Server กำลังทำงาน...") 
    while True: 
        client, address = server.accept() # รอรับการเชื่อมต่อใหม่
        print(f"Connected with {str(address)}") 
        
        try: # ขอชื่อเล่นจาก Client
            client.send('NICK'.encode('utf-8')) # ส่งคำขอให้ Client ส่งชื่อเล่นกลับมา
            nickname = client.recv(1024).decode('utf-8') # รับชื่อเล่นที่ Client ส่งกลับมา

            if nickname:
                nicknames.append(nickname) # เก็บชื่อเล่นไว้ใน nicknames
                clients.append(client) # เก็บ Socket ของ Client ไว้ใน clients

                print(f"Nickname is {nickname}") # แสดงชื่อเล่นที่เชื่อมต่อ
                broadcast(f'{nickname} เข้าร่วมแชทแล้ว!'.encode('utf-8')) # กระจายข้อความต้อนรับไปยังผู้ใช้ทุกคน
            
                thread = threading.Thread(target=handle, args=(client,)) # สร้าง Thread สำหรับ Client เพื่อรอรับข้อความ
                thread.start()

        except Exception as e:
            print(f"เกิดข้อผิดพลาดในการรับชื่อ: {e}")
            client.close()

if __name__ == "__main__": 
    receive() 