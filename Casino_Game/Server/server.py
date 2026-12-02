"""

Casino Chat Server

A simple multi-client TCP chat server. Clients connect over TCP, send
JSON messages, and the server relays them to everyone. The server also
broadcasts a UDP beacon on the local network so clients can discover it
automatically without knowing its IP address.

This server is used to allow users to chat with other users while playing
the casino game. If a user wins big, a message is send to all players.


Methods:
    _upd_beacon   - Broadcast the server's presence across the local subnet.
    broadcast     - Send a JSON message to every connected client.
    handle_client - Handle all communication with a single connected client.
    run_server    - Start the chat server and accept incoming connections forever.
    
    
How to run:
    python server.py
    
"""


import socket
import threading
import json
import time


# Configuration

HOST = "0.0.0.0"        # Listen on all network interfaces
PORT = 9001             # TCP port for chat connections
DISCOVERY_PORT = 9002   # UDP port used for the auto-discovery beacon


# Shared state

clients = {}                     # Maps each connected client socket -> that client's username
clients_lock = threading.Lock()  # Guards `clients`, since many threads touch it

def _udp_beacon():
    """
    Broadcast the server's presence across the local subnet.

    Runs forever in a background thread. Every 1.5 seconds it sends a UDP
    broadcast packet containing the TCP port, so clients listening on the
    discovery port can find the server and connect automatically.
    """
    
    # Create a UDP socket and allow it to send broadcast packets
    beacon_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    beacon_sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    
    # The message clients look for; indicates the TCP port to connect to
    payload = f"CASINO_BEACON:{PORT}".encode("utf-8")
    while True:
        try:
            # Sends the packet to every host on the local subnet
            beacon_sock.sendto(payload, ("<broadcast>", DISCOVERY_PORT))
        except Exception:
            # Ignore hiccups and try again
            pass
        time.sleep(1.5)

def broadcast(payload, exclude_sock=None):
    """
    Send a JSON message to every connected client.

    Args:
        payload: A dict that will be serialized to JSON and sent.
        exclude_sock: Optional client socket to skip (e.g. the sender).

    Messages are newline-terminated so clients can split the stream into
    individual JSON messages. Clients whose connections fail are removed.
    """
    
    # Serialize once, then reuse the same bytes for every client
    raw_data = (json.dumps(payload) + "\n").encode("utf-8")
    
    
    with clients_lock:
        # Collect fialures so we don't modify the dict mid-loop
        dead_clients = []
        for client_sock in clients:
            if client_sock != exclude_sock:
                try:
                    client_sock.sendall(raw_data)
                except (OSError, BrokenPipeError):
                    # Connection is broken; mark this client for removal
                    dead_clients.append(client_sock)
                    
        # Safely drop the dead connections
        for dead in dead_clients:
            del clients[dead]

def handle_client(sock, addr):
    """
    Handle all communication with a single connected client.

    Args:
        sock: The client's TCP socket.
        addr: The client's (ip, port) address tuple (currently unused).

    Runs in its own thread. Reads newline-delimited JSON messages and reacts
    based on the "type" field: "join", "chat", or "announcement". When the
    client disconnects or an error occurs, it cleans up and notifies others.
    """
    
    # Default name until the client sends a "join" message
    username = "Guest"
    try:
        
        # Wrap the socket in a file-like obj so we can interate line by line
        sock_file = sock.makefile("r", encoding="utf-8")
        for line in sock_file:
            if not line.strip():
                continue
            
            # Parse incoming JSON message & decide how to handle it
            data = json.loads(line)
            msg_type = data.get("type")

            if msg_type == "join":
                # Register the client under their chosen username
                username = data.get("username", "Guest")
                with clients_lock:
                    clients[sock] = username
                broadcast({"type": "system", "text": f"{username} entered the casino."})

            elif msg_type == "chat":
                # Relay a chat message to everyone, trimmed to 120 chars
                text = data.get("text", "").strip()
                if text:
                    broadcast({"type": "chat", "sender": username, "text": text[:120]})

            elif msg_type == "announcement":
                # Relay a server-wide announcement
                broadcast({"type": "announcement", "text": data.get("text", "")})

    except Exception:
        # Any error just ends this client
        pass
    finally:
        # Remove the client, tell others, and close the socket
        with clients_lock:
            if sock in clients:
                del clients[sock]
        broadcast({"type": "system", "text": f"{username} left the casino."})
        sock.close()

def run_server():
    """
    Start the chat server and accept incoming connections forever.

    Launches the UDP discovery beacon in a background thread, binds the TCP
    listening socket, then spawns a new thread for each client that connects.
    """
    
    # Start UDP discovery beacon in background
    # (daemon=True means it won't keep the program alive on exit)
    threading.Thread(target=_udp_beacon, daemon=True).start()

    # Create the TCP listening socket
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    # Allow quick restarts without "address already in use" errors
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    
    # Allow up to 15 queued pending connections
    server.listen(15)
    print(f"Casino Chat Server listening on {HOST}:{PORT} (Discovery on UDP {DISCOVERY_PORT})")


    # Main loop: wait for a client, then hand it off to its own thread
    while True:
        client_sock, addr = server.accept()
        t = threading.Thread(target=handle_client, args=(client_sock, addr), daemon=True)
        t.start()

if __name__ == "__main__":
    run_server()