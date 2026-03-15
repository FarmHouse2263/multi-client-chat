import socket
import threading

HOST = '0.0.0.0' # รับการเชื่อมต่อจากทุก IP ในวงแลน
PORT = 5000

clients = []
nicknames = []
custom_groups = {} # { 'group_name': { 'members': [nickname1, nickname2, ...] } }

def broadcast(message):
    # ทำหน้าที่ส่งข้อความกระจายไปยังผู้ใช้ (client) ทุกคนที่กำลังเชื่อมต่ออยู่
    for client in clients:
        try:
            client.send(message)
        except:
            continue

def broadcast_users():
    users_list = "USERS:" + ",".join(nicknames)
    broadcast(users_list.encode('utf-8'))

def handle(client):
    # ฟังข้อความจากผู้ใช้แต่ละคน พิมพ์มาปุ๊บก็ส่งต่อให้ broadcast นำไปกระจาย
    # หากผู้ใช้หลุดการเชื่อมต่อ จะลบออกจากระบบและแจ้งให้คนอื่นๆ ทราบ
    while True:
        try:
            message = client.recv(1024)  # client.recv(1024) คือการรับข้อความจาก client แบบ buffer size 1024 bytes
            if not message:
                # ถ้า message ว่างเปล่าแสดงว่า Client ตัดการเชื่อมต่อแล้ว
                raise Exception("Client closed connection")
                
            msg_str = message.decode('utf-8')
            if ": " in msg_str:
                sender, text = msg_str.split(": ", 1)
                
                # === แชทส่วนตัว ===
                if text.startswith('PRIVATE:'):
                    # รูปแบบ: PRIVATE:ชื่อเป้าหมาย:ข้อความ
                    parts = text.split(':', 2)
                    if len(parts) >= 3:
                        target = parts[1]
                        private_msg = parts[2]
                        if target in nicknames:
                            target_index = nicknames.index(target)
                            target_client = clients[target_index]
                            target_client.send(f"PRIVATE_RECV:{sender}:{private_msg}".encode('utf-8'))
                        elif target == sender:
                            client.send(f"[System]: คุณส่งข้อความหาตัวเองไม่ได้".encode('utf-8'))
                        else:
                            client.send(f"[System]: ไม่พบผู้ใช้ {target} หรือออฟไลน์ไปแล้ว".encode('utf-8'))
                    continue
                
                # === สร้างกลุ่ม ===
                elif text.startswith('CREATE_GROUP:'):
                    group_name = text.split(':', 1)[1]
                    if group_name in custom_groups:
                        client.send(f"[System]: กลุ่ม '{group_name}' มีอยู่แล้ว".encode('utf-8'))
                    else:
                        custom_groups[group_name] = {'members': [sender]}
                        client.send(f"GROUP_CREATED:{group_name}".encode('utf-8'))
                        print(f"Group '{group_name}' created by {sender}")
                    continue
                
                # === เชิญเพื่อนเข้ากลุ่ม ===
                elif text.startswith('INVITE:'):
                    parts = text.split(':', 2)
                    if len(parts) >= 3:
                        group_name = parts[1]
                        target = parts[2]
                        if group_name not in custom_groups:
                            client.send(f"[System]: ไม่พบกลุ่ม '{group_name}'".encode('utf-8'))
                        elif target not in nicknames:
                            client.send(f"[System]: ไม่พบผู้ใช้ {target} หรือออฟไลน์ไปแล้ว".encode('utf-8'))
                        elif target in custom_groups[group_name]['members']:
                            client.send(f"[System]: {target} อยู่ในกลุ่ม '{group_name}' อยู่แล้ว".encode('utf-8'))
                        else:
                            target_index = nicknames.index(target)
                            target_client = clients[target_index]
                            target_client.send(f"GROUP_INVITE:{group_name}:{sender}".encode('utf-8'))
                            client.send(f"[System]: ส่งคำเชิญไปยัง {target} เรียบร้อยแล้ว".encode('utf-8'))
                    continue
                
                # === ตอบรับเข้ากลุ่ม ===
                elif text.startswith('JOIN_GROUP:'):
                    group_name = text.split(':', 1)[1]
                    if group_name in custom_groups:
                        if sender not in custom_groups[group_name]['members']:
                            custom_groups[group_name]['members'].append(sender)
                        # แจ้งสมาชิกทุกคนในกลุ่มว่ามีคนใหม่เข้า
                        for member_name in custom_groups[group_name]['members']:
                            if member_name in nicknames:
                                idx = nicknames.index(member_name)
                                clients[idx].send(f"GROUP_SYSTEM:{group_name}:{sender} เข้าร่วมกลุ่มแล้ว!".encode('utf-8'))
                        # ส่ง GROUP_JOINED ให้ Client ที่เข้าร่วมเพื่อเปิดหน้าต่าง
                        client.send(f"GROUP_JOINED:{group_name}".encode('utf-8'))
                    else:
                        client.send(f"[System]: ไม่พบกลุ่ม '{group_name}'".encode('utf-8'))
                    continue
                
                # === ส่งข้อความในกลุ่ม ===
                elif text.startswith('GROUP_MSG:'):
                    parts = text.split(':', 2)
                    if len(parts) >= 3:
                        group_name = parts[1]
                        group_msg = parts[2]
                        if group_name in custom_groups and sender in custom_groups[group_name]['members']:
                            for member_name in custom_groups[group_name]['members']:
                                if member_name != sender and member_name in nicknames:
                                    idx = nicknames.index(member_name)
                                    clients[idx].send(f"GROUP_RECV:{group_name}:{sender}:{group_msg}".encode('utf-8'))
                    continue
                        
            broadcast(message) # broadcast(message) คือการส่งข้อความไปยัง client ทุกคนที่กำลังเชื่อมต่ออยู่

        except: 
            index = clients.index(client) # clients.index(client) คือการหา index ของ client ใน list clients
            clients.remove(client) # clients.remove(client) คือการลบ client ออกจาก list clients
            client.close() # client.close() คือการปิดการเชื่อมต่อกับ client
            nickname = nicknames[index] # nicknames[index] คือการหาชื่อเล่นของ client
            broadcast(f'{nickname} ออกจากแชทแล้ว!'.encode('utf-8'))
            nicknames.remove(nickname)
            # ลบสมาชิกออกจากกลุ่มที่เข้าร่วมอยู่
            for gname in list(custom_groups.keys()):
                if nickname in custom_groups[gname]['members']:
                    custom_groups[gname]['members'].remove(nickname)
                    # แจ้งสมาชิกที่เหลือ
                    for m in custom_groups[gname]['members']:
                        if m in nicknames:
                            idx = nicknames.index(m)
                            clients[idx].send(f"GROUP_SYSTEM:{gname}:{nickname} ออกจากกลุ่มแล้ว".encode('utf-8'))
                    # ถ้าไม่มีสมาชิกเหลือ ลบกลุ่มทิ้ง
                    if len(custom_groups[gname]['members']) == 0:
                        del custom_groups[gname]
            broadcast_users()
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
        
        # ตรวจสอบว่า IP ที่เชื่อมต่อเข้ามาเป็นของเครื่องตัวเองหรือไม่
        client_ip = address[0]
        local_ips = ['127.0.0.1', 'localhost', '0.0.0.0']
        try:
            hostname = socket.gethostname()
            local_ips.append(socket.gethostbyname(hostname))
            _, _, ips = socket.gethostbyname_ex(hostname)
            local_ips.extend(ips)
        except:
            pass

        if client_ip not in local_ips:
            try:
                client.send('ERROR: ไม่อนุญาตให้ IP อื่นเข้าร่วมแชท!'.encode('utf-8'))
                client.close()
                print(f"Rejected connection from {client_ip}")
            except:
                pass
            continue # ข้ามไปยังการเชื่อมต่อถัดไป
            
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
                broadcast_users()

        except Exception as e:
            print(f"เกิดข้อผิดพลาดในการรับชื่อ: {e}")
            client.close()

if __name__ == "__main__": 
    receive() 
