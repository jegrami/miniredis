import socket

HOST = "127.0.0.1"
PORT = 6380

def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((HOST, PORT))
    print(f"Connected to {HOST}:{PORT}. Type a message and press Enter (Ctrl+C to quit).")

    with sock:
        while True:
            try:
                line = input(">> ")
            except KeyboardInterrupt:
                print("\nDisconnecting from server ...")
                print("\nDisconnected")
                break
            try:
                sock.sendall((line + "\n").encode())
                data = sock.recv(1024)
            except (ConnectionError, OSError):
                print("Server closed the connection.")
                break

            if not data:
                print("Server closed the connection.")
                break
            print(f"< {data.decode().rstrip()}")

if __name__ == "__main__":
    main()
    