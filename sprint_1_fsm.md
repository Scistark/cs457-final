# Connect 4 FSM

Updated in Sprint 5 with the `WAITING_FOR_RECONNECT` state for stateful disconnect and reconnect.

```mermaid
stateDiagram-v2
    [*] --> INIT
    INIT --> WAITING_FOR_PLAYERS: server starts
    WAITING_FOR_PLAYERS --> GAME_START: 2 players join
    GAME_START --> PLAYER_TURN: assign P1 X and P2 O
    PLAYER_TURN --> PLAYER_TURN: out of turn, send ERROR
    PLAYER_TURN --> EVALUATE_MOVE: move received
    EVALUATE_MOVE --> PLAYER_TURN: invalid move, send ERROR
    EVALUATE_MOVE --> PLAYER_TURN: no win, swap turn
    EVALUATE_MOVE --> GAME_OVER: win or draw
    PLAYER_TURN --> GAME_OVER: DISCONNECT message, opponent wins
    PLAYER_TURN --> WAITING_FOR_RECONNECT: socket drops (reset / EOF)
    WAITING_FOR_RECONNECT --> PLAYER_TURN: same name reconnects, STATE_RESUME
    WAITING_FOR_RECONNECT --> GAME_OVER: grace period expires, opponent wins
    GAME_OVER --> CLEANUP: send results
    CLEANUP --> WAITING_FOR_PLAYERS: reset for next game
```

## States
- INIT: server starts
- WAITING_FOR_PLAYERS: waits for 2 players to connect
- GAME_START: assigns Player 1 X and Player 2 O
- PLAYER_TURN: waits for the current player's move
- EVALUATE_MOVE: checks the move, places the piece, checks for a win or draw
- WAITING_FOR_RECONNECT: a player's socket dropped mid-game. The board, scores, and turn are held in memory and the player is marked `TEMPORARILY_DISCONNECTED` for the 60 second grace period. Moves are ignored.
- GAME_OVER: sends the result to both players
- CLEANUP: closes sockets and resets the board

## Per-player connection status
Each seat also has its own status, separate from the game FSM:

| Status | Meaning |
|---|---|
| `CONNECTED` | Socket is attached and the player is receiving messages |
| `TEMPORARILY_DISCONNECTED` | Socket dropped; seat is held until the player reconnects or the grace timer fires |
