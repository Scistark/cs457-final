"""Connect 4 client - CS 457 Sprint 5.

Connects to the server by DNS hostname, then reads newline-delimited
JSON messages and prompts for a column when it is this player's turn.
Type q to quit (opponent wins). Ctrl+C drops the connection instead, and
running the client again with the same name resumes the game.
"""
import argparse
import json
import select
import signal
import socket
import struct
import sys
import time

ROWS, COLS = 6, 7
PIECES = {0: ".", 1: "X", 2: "O"}


def send(sock, msg_type, name, payload):
    """Send one framed JSON message."""
    msg = {"msg_type": msg_type, "player_id": name,
           "payload": payload, "timestamp": int(time.time())}
    sock.sendall((json.dumps(msg) + "\n").encode())


def print_board(board):
    print()
    for row in board:
        print(" ".join(PIECES[cell] for cell in row))
    print(" ".join(str(c) for c in range(COLS)))
    print()


def handle(sock, name, msg, game):
    """Handle one server message. Return False when the client should exit.

    `game["my_turn"]` says whether typed input should be sent as a MOVE.
    """
    msg_type, p = msg["msg_type"], msg["payload"]

    if msg_type == "LOBBY_WAIT":
        print(p["message"] + "...")

    elif msg_type == "GAME_START":
        print(f"Game started! You are {p['your_piece']} vs {p['opponent']}.")
        print_board([[0] * COLS for _ in range(ROWS)])
        set_turn(game, p["first_turn"] == name, p["opponent"])

    elif msg_type == "STATE_UPDATE":
        last = p["last_move"]
        print(f"{last['player_id']} dropped a piece in column {last['col']}.")
        print_board(p["board"])
        set_turn(game, p["active_player"] == name, p["active_player"])

    elif msg_type == "OPPONENT_DISCONNECTED":
        game["my_turn"] = False          # game is paused until they return
        print(f"\n[INFO] {p['player']} disconnected. Game paused - waiting up to "
              f"{p['grace_seconds']}s for them to reconnect...")

    elif msg_type == "STATE_RESUME":
        print(f"\n[RESUME] Game resumed. You are {p['your_piece']} vs {p['opponent']}.")
        print_board(p["board"])
        print("Scores: " + ", ".join(f"{n}: {s}" for n, s in p["scores"].items()))
        set_turn(game, p["active_player"] == name, p["active_player"])

    elif msg_type == "ERROR":
        print(f"[ERROR] {p['message']}")
        if p["code"] in ("INVALID_COLUMN", "COLUMN_FULL"):
            set_turn(game, True, None)    # still our turn, try again
        if p["code"] == "ROOM_FULL":
            return False

    elif msg_type == "GAME_OVER":
        print_board(p["board"])
        if p["result"] == "DRAW":
            print("Game over: it's a draw!")
        elif p["winner"] == name:
            print("Game over: you win!")
        else:
            print(f"Game over: {p['winner']} wins.")
        print("Scores: " + ", ".join(f"{n}: {s}" for n, s in p["scores"].items()))
        return False

    return True


def set_turn(game, mine, waiting_on):
    """Show the move prompt if it is our turn, otherwise who we wait for."""
    game["my_turn"] = mine
    if mine:
        print(">>> Your Turn - pick a column 0-6 (q to quit): ", end="", flush=True)
    else:
        print(f"Waiting for {waiting_on}...")


def on_keyboard(sock, name, game):
    """Handle one typed line. Return False if the player quits."""
    line = sys.stdin.readline()
    if not line:                      # stdin closed (Ctrl+D)
        send(sock, "DISCONNECT", name, {"reason": "quit"})
        return False
    choice = line.strip()
    if choice.lower() == "q":
        send(sock, "DISCONNECT", name, {"reason": "quit"})
        return False
    if not game["my_turn"]:
        print("[INFO] Not your turn right now.")
    elif choice.isdigit():
        game["my_turn"] = False
        send(sock, "MOVE", name, {"col": int(choice)})
    else:
        print("Please enter a number 0-6.")
        set_turn(game, True, None)
    return True


def main():
    parser = argparse.ArgumentParser(description="Connect 4 client")
    parser.add_argument("-i", "--hostname", required=True,
                        help="server DNS hostname, e.g. server.schneckloth.edu")
    parser.add_argument("-p", "--port", type=int, required=True,
                        help="server port")
    args = parser.parse_args()

    # Resolve the hostname through DNS; fail cleanly if it can't be resolved
    try:
        server_ip = socket.gethostbyname(args.hostname)
    except socket.gaierror:
        print(f"[ERROR] Unable to resolve DNS hostname '{args.hostname}'.")
        print("Please check your Cisco router DNS configuration "
              "('ip dns server' / 'ip host') or verify domain spelling.")
        sys.exit(1)

    name = input("Enter your name: ").strip() or "Player"

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.connect((server_ip, args.port))
    except OSError as e:
        print(f"[ERROR] Could not connect to {server_ip}:{args.port} ({e})")
        sys.exit(1)
    print(f"Connected to {args.hostname} ({server_ip}:{args.port})")
    send(sock, "CONNECT", name, {})

    # Ctrl+Z would only pause (suspend) the process and leave its socket
    # open. Treat it like Ctrl+C so the program really exits.
    signal.signal(signal.SIGTSTP, signal.default_int_handler)

    # Watch the socket AND the keyboard at the same time, so server
    # messages (like OPPONENT_DISCONNECTED) show up even while we are
    # sitting at the "Your Turn" prompt.
    buffer = ""
    game = {"my_turn": False}
    try:
        while True:
            ready, _, _ = select.select([sock, sys.stdin], [], [])
            if sys.stdin in ready:
                if not on_keyboard(sock, name, game):
                    return
            if sock in ready:
                data = sock.recv(4096)
                if not data:
                    print("\n[INFO] Server closed the connection.")
                    break
                buffer += data.decode()
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    if not handle(sock, name, json.loads(line), game):
                        return
    except KeyboardInterrupt:
        # Simulate a crash: close with a TCP RST and no DISCONNECT, so the
        # server holds our seat and we can rejoin with the same name.
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        print("\n[INFO] Disconnected. Run the client again with the same name to rejoin.")
    except (ConnectionResetError, BrokenPipeError):
        print("[ERROR] Lost connection to server.")
    finally:
        sock.close()


if __name__ == "__main__":
    main()
