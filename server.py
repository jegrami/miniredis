import logging
import selectors
import socket
import time

from protocol import handle_command

logger = logging.getLogger("miniredis")


def run_server(host: str, port: int, cache, aof):
    sel = selectors.DefaultSelector()
    buffers = {}
    start_time = time.time()

    def accept_connection(server_sock):
        conn, addr = server_sock.accept()
        logger.info(f"Client connected: {addr}")
        conn.setblocking(False)
        buffers[conn] = b""
        sel.register(conn, selectors.EVENT_READ, data=read_client)

    def read_client(conn):
        try:
            data = conn.recv(1024)
        except ConnectionResetError:
            data = b""

        if not data:
            logger.info("Client disconnected")
            sel.unregister(conn)
            del buffers[conn]
            conn.close()
            return

        buffers[conn] += data
        while b"\n" in buffers[conn]:
            line, buffers[conn] = buffers[conn].split(b"\n", 1)
            line = line.decode().strip()
            if not line:
                continue
            try:
                response = handle_command(cache, buffers, start_time, aof, line)
            except Exception as e:
                logger.warning(f"Unexpected error handling command {line!r}: {e!r}")
                response = "ERROR internal server error"
            conn.sendall((response + "\n").encode())

    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_sock.bind((host, port))
    server_sock.listen()
    server_sock.setblocking(False)
    logger.info(f"Listening on {host}:{port}")

    sel.register(server_sock, selectors.EVENT_READ, data=accept_connection)

    try:
        while True:
            events = sel.select(timeout=2)
            for key, _ in events:
                callback = key.data
                callback(key.fileobj)

            expired = cache.sweep_expired()
            for key in expired:
                logger.info(f"Actively expired key: {key!r}")
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    finally:
        for conn in list(buffers.keys()):
            sel.unregister(conn)
            conn.close()
        sel.unregister(server_sock)
        server_sock.close()
        sel.close()
        aof.close()
        logger.info("Server closed cleanly.")