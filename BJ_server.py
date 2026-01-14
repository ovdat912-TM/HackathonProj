import socket
import struct
import threading
import time
import random

MAGIC_COOKIE = 0xabcddcba
OFFER_MESSAGE_TYPE = 0x2
UDP_PORT = 13122
SERVER_NAME = "BlackjackServer"

# --- Classes ---
class Deck:
    def __init__(self):
        self.cards = [str(i) for i in range(2, 11)] + ['J', 'Q', 'K', 'A'] * 4
        random.shuffle(self.cards)

    def draw(self):
        card = self.cards.pop()
        print(f"[Deck] Drew card: {card}")
        return card

class Hand:
    def __init__(self):
        self.cards = []

    def add(self, card):
        self.cards.append(card)
        print(f"[Hand] Added card: {card}. Current hand: {self.cards}")

    def value(self):
        total = 0
        aces = 0
        for c in self.cards:
            if c in 'JQK':
                total += 10
            elif c == 'A':
                aces += 1
                total += 11
            else:
                total += int(c)
        while total > 21 and aces > 0:
            total -= 10
            aces -= 1
        return total

    def __str__(self):
        val = self.value()
        return f"{', '.join(self.cards)} (value {val}{' BUST!' if val > 21 else ''})"

# --- Server functions ---
def handle_client(client_socket, client_address):
    print(f"[Server] Handling client {client_address}")

    try:
        while True:  # Loop for multiple games
            deck = Deck()
            player_hand = Hand()
            dealer_hand = Hand()

            # Deal initial cards
            player_hand.add(deck.draw())
            player_hand.add(deck.draw())
            dealer_hand.add(deck.draw())

            msg = f"New game!\nYour hand: {player_hand}\nDealer shows: {dealer_hand}\nType 'Hit' or 'Stand'.\n"
            print(f"[Server -> Client] {msg.strip()}")
            client_socket.sendall(msg.encode())

            while True:
                try:
                    data = client_socket.recv(1024)
                except ConnectionResetError:
                    print(f"[Server] Connection lost with {client_address}, client aborted.")
                    return
                if not data:
                    print(f"[Server] Client {client_address} disconnected mid-game. Client loses.")
                    return

                choice = data.decode().strip().lower()
                print(f"[Client -> Server] {choice}")

                if choice == 'hit':
                    player_hand.add(deck.draw())
                    val = player_hand.value()
                    if val > 21:
                        msg = f"Your hand: {player_hand}\nYou BUSTED! You lose!\nPlay again? (yes/no)\n"
                        print(f"[Server -> Client] {msg.strip()}")
                        client_socket.sendall(msg.encode())
                        break
                    else:
                        msg = f"Your hand: {player_hand}\nType 'Hit' or 'Stand'.\n"
                        print(f"[Server -> Client] {msg.strip()}")
                        client_socket.sendall(msg.encode())

                elif choice == 'stand':
                    # Dealer draws until 17
                    while dealer_hand.value() < 17:
                        dealer_hand.add(deck.draw())
                    player_val = player_hand.value()
                    dealer_val = dealer_hand.value()

                    if dealer_val > 21 or player_val > dealer_val:
                        result = "You win!"
                    elif player_val < dealer_val:
                        result = "You lose!"
                    else:
                        result = "Draw!"

                    msg = f"Your hand: {player_hand}\nDealer hand: {dealer_hand}\n{result}\nPlay again? (yes/no)\n"
                    print(f"[Server -> Client] {msg.strip()}")
                    client_socket.sendall(msg.encode())
                    break

                else:
                    msg = "Invalid input. Type 'Hit' or 'Stand'.\n"
                    print(f"[Server -> Client] {msg.strip()}")
                    client_socket.sendall(msg.encode())

            # Wait for player response to start new game or exit
            data = client_socket.recv(1024)
            if not data:
                print(f"[Server] Client {client_address} disconnected after game. Client loses.")
                return
            if data.decode().strip().lower() != 'yes':
                msg = "Thanks for playing! Goodbye.\n"
                print(f"[Server -> Client] {msg.strip()}")
                client_socket.sendall(msg.encode())
                print(f"[Server] Closing connection with {client_address}")
                return

    finally:
        client_socket.close()
        print(f"[Server] Connection with {client_address} closed.")

def udp_broadcast(tcp_port):
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    udp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    server_name_bytes = SERVER_NAME.encode().ljust(32, b'\x00')[:32]

    while True:
        offer_packet = struct.pack(
            "!IbH32s",
            MAGIC_COOKIE,
            OFFER_MESSAGE_TYPE,
            tcp_port,
            server_name_bytes
        )
        udp_socket.sendto(offer_packet, ('255.255.255.255', UDP_PORT))
        print(f"[Server UDP] Broadcasted offer on UDP port {UDP_PORT}")
        time.sleep(1)

def main():
    tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    tcp_socket.bind(('', 0))
    tcp_socket.listen()
    tcp_port = tcp_socket.getsockname()[1]
    print(f"[Server] Started on {socket.gethostbyname(socket.gethostname())}, TCP port {tcp_port}")

    threading.Thread(target=udp_broadcast, args=(tcp_port,), daemon=True).start()

    while True:
        client_socket, client_address = tcp_socket.accept()
        print(f"[Server] Accepted connection from {client_address}")
        threading.Thread(target=handle_client, args=(client_socket, client_address), daemon=True).start()

if __name__ == "__main__":
    main()
