# Connect 4  Protocol Blueprint

## Message Summary
| Message | Direction | Purpose |
|---|---|---|
| CONNECT | C → S | Client connects to server to join game|
| LOBBY_WAIT | S → C | Server tells client that their opponent has not arrived |
| GAME_START | S → C | Both clients get message informing them game has started |
| MOVE | C → S | Player whos turn it is selects the column to fill in |
| STATE_UPDATE | S → both | Server Cbecks if valid, and updates both clients with new placment |
| ERROR | S → C | Server sends retry message if client was invalid or data was currupted |
| DISCONNECT | C → S | Client tells server it intends on leaving |
| GAME_OVER | S → both |Server updates clients with a win/loss tie |
| OPPONENT_DISCONNECTED | S → C | (Sprint 5) Opponent's socket dropped; game is paused for the grace period |
| STATE_RESUME | S → both | (Sprint 5) Full board, scores, and turn sent after a player reconnects |

## Message Schemas

### CONNECT (client → server)
Client sends this to join a game.

* Wire:
```
{"msg_type":"CONNECT","player_id":"Alice","payload":{},"timestamp":1727000000}\n
```
* JSON Structure:
```json
{
  "msg_type": "CONNECT",   // string
  "player_id": "Alice",    // string, player's name
  "payload": {},           // empty
  "timestamp": 1727000000  // int
}
```

### LOBBY_WAIT (server → client)
Tells player 1 we're waiting on player 2.

* Wire:
```
{"msg_type":"LOBBY_WAIT","player_id":"SERVER","payload":{"message":"Waiting for Player 2"},"timestamp":1727000001}\n
```
* JSON Structure:
```json
{
  "msg_type": "LOBBY_WAIT",
  "player_id": "SERVER",
  "payload": {
    "message": "Waiting for Player 2"   // string
  },
  "timestamp": 1727000001
}
```

### GAME_START (server → client)
Game starts. Each player is told if they're X or O.

* Wire:
```
{"msg_type":"GAME_START","player_id":"SERVER","payload":{"your_number":1,"your_piece":"X","opponent":"Bob","first_turn":"Alice"},"timestamp":1727000010}\n
```
* JSON Structure:
```json
{
  "msg_type": "GAME_START",
  "player_id": "SERVER",
  "payload": {
    "your_number": 1,        // int, 1 or 2
    "your_piece": "X",       // string, "X" or "O"
    "opponent": "Bob",       // string
    "first_turn": "Alice"    // string, player 1 goes first
  },
  "timestamp": 1727000010
}
```

### MOVE (client → server)
Player picks a column. The server figures out which row it lands in.

* Wire:
```
{"msg_type":"MOVE","player_id":"Alice","payload":{"col":3},"timestamp":1727000015}\n
```
* JSON Structure:
```json
{
  "msg_type": "MOVE",
  "player_id": "Alice",
  "payload": {
    "col": 3        // int
  },
  "timestamp": 1727000015
}
```

### STATE_UPDATE (server → client)
Sent after every good move so both players see the same board.

* Wire:
```
{"msg_type":"STATE_UPDATE","player_id":"SERVER","payload":{"board":[[0,0,0,0,0,0,0],[0,0,0,0,0,0,0],[0,0,0,0,0,0,0],[0,0,0,0,0,0,0],[0,0,0,0,0,0,0],[0,0,0,1,0,0,0]],"last_move":{"player_id":"Alice","row":5,"col":3},"active_player":"Bob"},"timestamp":1727000016}\n
```
* JSON Structure:
```json
{
  "msg_type": "STATE_UPDATE",
  "player_id": "SERVER",
  "payload": {
    "board": [[0,0,0,0,0,0,0], ...],   //int array
    "last_move": {
      "player_id": "Alice",            // string
      "row": 5,                        // int
      "col": 3                         // int
    },
    "active_player": "Bob"             // string
  },
  "timestamp": 1727000016
}
```

### ERROR (server → client)
Player did something wrong. Board doesn't change.

* Wire:
```
{"msg_type":"ERROR","player_id":"SERVER","payload":{"code":"NOT_YOUR_TURN","message":"Wait for Bob"},"timestamp":1727000017}\n
```
* JSON Structure:
```json
{
  "msg_type": "ERROR",
  "player_id": "SERVER",
  "payload": {
    "code": "NOT_YOUR_TURN",   // string, see list
    "message": "Wait for Bob"  // string
  },
  "timestamp": 1727000017
}
```
* Error codes: `NOT_YOUR_TURN`, `INVALID_COLUMN` (not 0-6), `COLUMN_FULL`, `MALFORMED_MESSAGE` (bad json/missing field), `ROOM_FULL` (3rd player)

### DISCONNECT (client → server)
Player quits. If mid-game, the other player wins by forfeit.

* Wire:
```
{"msg_type":"DISCONNECT","player_id":"Bob","payload":{"reason":"quit"},"timestamp":1727000030}\n
```
* JSON Structure:
```json
{
  "msg_type": "DISCONNECT",
  "player_id": "Bob",
  "payload": {
    "reason": "quit"   // string
  },
  "timestamp": 1727000030
}
```

### GAME_OVER (server → client)
Game's done. Says who won or if it's a draw, then the server resets.

* Wire:
```
{"msg_type":"GAME_OVER","player_id":"SERVER","payload":{"result":"WIN","winner":"Alice","board":[[0,0,0,0,0,0,0],[0,0,0,0,0,0,0],[0,0,0,0,0,0,0],[0,0,0,0,0,0,0],[0,0,0,0,0,0,0],[1,1,1,1,2,2,2]],"scores":{"Alice":1,"Bob":0}},"timestamp":1727000050}\n
```
* JSON Structure:
```json
{
  "msg_type": "GAME_OVER",
  "player_id": "SERVER",
  "payload": {
    "result": "WIN",        // string, win/draw
    "winner": "Alice",      // string, or null on draw
    "board": [[...]],       // 6x7 int array
    "scores": {"Alice": 1, "Bob": 0}  // wins per player name
  },
  "timestamp": 1727000050
}
```

### OPPONENT_DISCONNECTED (server → client) — Sprint 5
Sent to the player who is still connected when the other player's socket drops without a DISCONNECT message.

* Wire:
```
{"msg_type":"OPPONENT_DISCONNECTED","player_id":"SERVER","payload":{"player":"Alice","grace_seconds":60},"timestamp":1727000060}\n
```
* JSON Structure:
```json
{
  "msg_type": "OPPONENT_DISCONNECTED",
  "player_id": "SERVER",
  "payload": {
    "player": "Alice",       // string, who dropped
    "grace_seconds": 60      // int, how long the seat is held
  },
  "timestamp": 1727000060
}
```

### STATE_RESUME (server → both) — Sprint 5
Sent to both players after a reconnect. Each player gets their own copy (`your_piece` and `opponent` differ). It carries everything needed to redraw the game.

* Wire:
```
{"msg_type":"STATE_RESUME","player_id":"SERVER","payload":{"your_piece":"X","opponent":"Bob","board":[[0,0,0,0,0,0,0],[0,0,0,0,0,0,0],[0,0,0,0,0,0,0],[0,0,0,0,0,0,0],[0,0,0,0,0,0,0],[0,0,0,1,2,0,0]],"scores":{"Alice":0,"Bob":0},"active_player":"Alice"},"timestamp":1727000070}\n
```
* JSON Structure:
```json
{
  "msg_type": "STATE_RESUME",
  "player_id": "SERVER",
  "payload": {
    "your_piece": "X",                // string
    "opponent": "Bob",                // string
    "board": [[...]],                 // 6x7 int array
    "scores": {"Alice": 0, "Bob": 0}, // wins per player name
    "active_player": "Alice"          // whose turn it is
  },
  "timestamp": 1727000070
}
```

## Framing & Wire Format

* Transport: TCP
* Serialization: JSON, UTF-8
* Framing Rule: Every message is one JSON object on one line, ending with \n.

One recv() might have multiple messages or only part of one . The \n marks where each message ends.

###example
```
{"msg_type":"CONNECT","player_id":"Alice","payload":{},"timestamp":1727000000}\n{"msg_type":"MOVE","player_id":"Alice","payload":{"col":3},"timestamp":1727000015}\n
```
this would be one message as it ends in \n

### Receiver logic
1. every time a recv() comes in, it is added to a buffer
2. if the buffer detects a /n it will turn that portion into a json object
3. leftover the leftovers wait in the buffer until another /n comes through signaling that the whole json object has been recived

## Connection Termination
### Graceful disconnect (player quits)
- Client sends DISCONNECT (typing `q`). If a game is in progress, the other player wins right away.

### Abrupt disconnect (Sprint 5: stateful reconnect)
- The client crashes, the terminal is closed, Ctrl+C is pressed, or the network drops. No DISCONNECT is sent.
- The server sees one of these on the client's socket and does not crash:
  - `ConnectionResetError`: peer sent a TCP RST (crashed process)
  - `BrokenPipeError`: server tried to send to a socket that is already closed
  - `recv()` returns 0 bytes (EOF) without a DISCONNECT message first
- In the lobby (only 1 player), the player is just removed.
- Mid-game, the server:
  1. Marks the player `TEMPORARILY_DISCONNECTED` and keeps the board, scores, and turn in memory.
  2. Sends `OPPONENT_DISCONNECTED` to the other player and moves the FSM to `WAITING_FOR_RECONNECT`. Moves sent while paused are ignored.
  3. Starts a 60 second grace timer (`GRACE_SECONDS` in server.py).

### Reconnection handshake
1. The returning player runs `client.py` again and enters the **same player name**, which is sent in a normal `CONNECT`.
2. The server matches the name to the held seat, attaches the new socket, and cancels the grace timer.
3. The server sends `STATE_RESUME` to both players and the FSM goes back to `PLAYER_TURN`.

### Grace period expires
- If the player has not reconnected when the timer fires, the opponent wins by forfeit (`GAME_OVER`) and the server resets for the next game.
