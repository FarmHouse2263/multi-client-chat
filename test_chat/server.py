#!/usr/bin/env python3
"""
Chat Server - Handles group chats and private messages
"""

import socket
import threading
import json
import time
from datetime import datetime

HOST = '127.0.0.1'
PORT = 9999

clients = {}       # username -> socket
groups = {}        # group_name -> {creator, members: set()}
lock = threading.Lock()


def broadcast_to_group(group_name, message_data, exclude=None):
    with lock:
        members = groups.get(group_name, {}).get('members', set())
        for member in members:
            if member != exclude and member in clients:
                try:
                    send_msg(clients[member], message_data)
                except:
                    pass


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


def handle_client(conn, addr):
    username = None
    try:
        # Login
        msg = recv_msg(conn)
        if not msg or msg.get('type') != 'login':
            conn.close()
            return

        username = msg['username'].strip()
        with lock:
            if username in clients:
                send_msg(conn, {'type': 'login_error', 'text': 'ชื่อผู้ใช้นี้มีอยู่แล้ว'})
                conn.close()
                return
            clients[username] = conn

        send_msg(conn, {'type': 'login_ok', 'username': username})
        print(f"[+] {username} connected from {addr}")

        # Notify others
        broadcast_user_list()

        # Main loop
        while True:
            msg = recv_msg(conn)
            if not msg:
                break

            t = msg.get('type')

            if t == 'private_msg':
                target = msg.get('to')
                text = msg.get('text', '')
                timestamp = datetime.now().strftime('%H:%M')
                with lock:
                    target_sock = clients.get(target)
                if target_sock:
                    send_msg(target_sock, {
                        'type': 'private_msg',
                        'from': username,
                        'text': text,
                        'timestamp': timestamp
                    })
                    # echo back to sender
                    send_msg(conn, {
                        'type': 'private_msg_sent',
                        'to': target,
                        'text': text,
                        'timestamp': timestamp
                    })
                else:
                    send_msg(conn, {'type': 'error', 'text': f'ไม่พบผู้ใช้ {target}'})

            elif t == 'create_group':
                group_name = msg.get('group_name', '').strip()
                with lock:
                    if group_name in groups:
                        send_msg(conn, {'type': 'error', 'text': f'กลุ่ม "{group_name}" มีอยู่แล้ว'})
                    elif not group_name:
                        send_msg(conn, {'type': 'error', 'text': 'ชื่อกลุ่มไม่ถูกต้อง'})
                    else:
                        groups[group_name] = {'creator': username, 'members': {username}}
                        send_msg(conn, {'type': 'group_created', 'group_name': group_name})
                        print(f"[G] Group '{group_name}' created by {username}")
                broadcast_group_list()

            elif t == 'invite_to_group':
                group_name = msg.get('group_name')
                invitee = msg.get('invitee')
                with lock:
                    grp = groups.get(group_name)
                    if grp and username in grp['members']:
                        if invitee in clients:
                            grp['members'].add(invitee)
                            # notify invitee
                            send_msg(clients[invitee], {
                                'type': 'group_invite',
                                'group_name': group_name,
                                'invited_by': username
                            })
                            send_msg(conn, {'type': 'invite_ok', 'invitee': invitee, 'group_name': group_name})
                        else:
                            send_msg(conn, {'type': 'error', 'text': f'ไม่พบผู้ใช้ {invitee}'})
                    else:
                        send_msg(conn, {'type': 'error', 'text': 'ไม่มีสิทธิ์เชิญในกลุ่มนี้'})
                broadcast_group_list()

            elif t == 'group_msg':
                group_name = msg.get('group_name')
                text = msg.get('text', '')
                timestamp = datetime.now().strftime('%H:%M')
                with lock:
                    grp = groups.get(group_name)
                    in_group = grp and username in grp['members']
                if in_group:
                    data = {
                        'type': 'group_msg',
                        'group_name': group_name,
                        'from': username,
                        'text': text,
                        'timestamp': timestamp
                    }
                    broadcast_to_group(group_name, data)
                    # echo to sender
                    send_msg(conn, {
                        'type': 'group_msg_sent',
                        'group_name': group_name,
                        'text': text,
                        'timestamp': timestamp
                    })
                else:
                    send_msg(conn, {'type': 'error', 'text': 'คุณไม่ได้อยู่ในกลุ่มนี้'})

            elif t == 'leave_group':
                group_name = msg.get('group_name')
                with lock:
                    grp = groups.get(group_name)
                    if grp and username in grp['members']:
                        grp['members'].discard(username)
                        send_msg(conn, {'type': 'left_group', 'group_name': group_name})
                        if not grp['members']:
                            del groups[group_name]
                broadcast_group_list()

            elif t == 'get_users':
                broadcast_user_list_to(conn)

            elif t == 'get_groups':
                send_group_list_to(conn, username)

    except Exception as e:
        print(f"[!] Error with {username}: {e}")
    finally:
        if username:
            with lock:
                clients.pop(username, None)
                for grp in groups.values():
                    grp['members'].discard(username)
            print(f"[-] {username} disconnected")
            broadcast_user_list()
            broadcast_group_list()
        conn.close()


def broadcast_user_list():
    with lock:
        user_list = list(clients.keys())
        conns = list(clients.values())
    data = {'type': 'user_list', 'users': user_list}
    for c in conns:
        try:
            send_msg(c, data)
        except:
            pass


def broadcast_user_list_to(conn):
    with lock:
        user_list = list(clients.keys())
    send_msg(conn, {'type': 'user_list', 'users': user_list})


def broadcast_group_list():
    with lock:
        snapshot = {k: list(v['members']) for k, v in groups.items()}
        conns = list(clients.items())
    for uname, conn in conns:
        my_groups = {k: v for k, v in snapshot.items() if uname in v}
        try:
            send_msg(conn, {'type': 'group_list', 'groups': my_groups})
        except:
            pass


def send_group_list_to(conn, username):
    with lock:
        my_groups = {k: list(v['members']) for k, v in groups.items() if username in v['members']}
    send_msg(conn, {'type': 'group_list', 'groups': my_groups})


def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(50)
    print(f"[*] Chat Server listening on {HOST}:{PORT}")
    while True:
        conn, addr = server.accept()
        t = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
        t.start()


if __name__ == '__main__':
    main()