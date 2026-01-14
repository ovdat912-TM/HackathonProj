import socket
import struct

MAGIC_COOKIE = 0xabcddcba
OFFER_MESSAGE_TYPE = 0x2
UDP_PORT = 13122

def main():
    print("Client started, listening for offer requests...")

    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    udp_socket.bind(('', UDP_PORT))

    while True:
        data, addr = udp_socket.recvfrom(1024)
        if len(data) < 39:
            continue
        magic_cookie, msg_type, tcp_port, server_name = struct.unpack("!IbH32s", data[:39])
        if magic_cookie != MAGIC_COOKIE or msg_type != OFFER_MESSAGE_TYPE:
            continue

        server_ip = addr[0]
        server_name = server_name.partition(b'\x00')[0].decode()
        print(f"Received offer from {server_ip} ({server_name}), attempting to connect...")

        try:
            tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            tcp_socket.connect((server_ip, tcp_port))
            print("Connected to server successfully")

            # Game loop
            while True:
                server_msg = tcp_socket.recv(1024)
                if not server_msg:
                    print("Server disconnected")
                    break
                print(server_msg.decode().strip())

                choice = input().strip()
                tcp_socket.sendall(choice.encode())

                # If player typed 'no', break the client loop
                if choice.lower() not in ['hit', 'stand', 'yes']:
                    print("Exiting game.")
                    break

            tcp_socket.close()
            break
        except Exception as e:
            print(f"Connection failed: {e}")

if __name__ == "__main__":
    main()
