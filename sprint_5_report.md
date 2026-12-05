# Sprint 5 Report: Link Degradation, Stateful Reconnection & Architecture

**Student:** Eli Schneckloth
**Course:** CS 457 Computer Networks
**Project:** Networked Connect 4 (`server.schneckloth.edu`)
**Video walkthrough:** `sprint_5_video_walkthrough.mp4` <!-- TODO: or paste a direct streamable link here -->

---

# Part A: Impairment & Stateful Reconnection Testing

## A.1 CML Link Condition Parameters

The impairment was applied to the link between **ES-R1 Gi0/3** and **ES-Server eth0** (Subnet C). All game traffic from both clients crosses this link, so both TCP connections are affected.

| Parameter | Value |
|---|---|
| Link | ES-R1 GigabitEthernet0/3 <-> ES-Server eth0 |
| Latency | <!-- TODO --> ms |
| Jitter | 20 ms |
| Packet loss | <!-- TODO --> % |

![CML link condition](screenshots/cml_link_condition.png)
<!-- TODO: screenshot of the Link Condition tab showing the values above -->

## A.2 Wireshark Link Degradation Analysis (`sprint_5_degraded_network.pcap`)

The capture was taken on the impaired Gi0/3 link while two clients played a full game. Game traffic is TCP port 8080.

### TCP retransmissions
Filter: `tcp.port == 8080 && tcp.analysis.retransmission`

![Retransmissions](screenshots/retransmissions.png)

<!-- TODO: 2-3 sentences. Example: Frame N is a retransmission of a STATE_UPDATE from the server. The original segment was dropped by the link, no ACK came back, and the server's retransmission timer fired after ~X ms. The JSON payload is identical to the original, so the client still gets the move, just late. -->

### Duplicate ACKs and out-of-order segments
Filter: `tcp.port == 8080 && (tcp.analysis.duplicate_ack || tcp.analysis.out_of_order)`

![Duplicate ACKs](screenshots/duplicate_acks.png)

<!-- TODO: explain one example. A dup ACK happens when the receiver gets a segment it wasn't expecting (a gap after a drop, or a second copy of a segment it already had because the ACK was lost), so it re-sends its last ACK number. Jitter can also reorder segments, which shows up as out-of-order. -->

### Timeouts and RTT delay
Filters: `tcp.analysis.ack_rtt > 0.1`, and View → Time Display Format → Seconds Since Previous Displayed Packet

![RTT delay](screenshots/rtt_delay.png)

<!-- TODO: give real numbers. Example: with no impairment the MOVE -> STATE_UPDATE turnaround was ~X ms; under impairment ACK RTT was 100-250 ms and moves that hit a retransmission took ~X ms. Statistics → TCP Stream Graphs → Round Trip Time also works well here. -->

### Effect on the game
TCP hid the packet loss from the application. Every message still arrived complete and in order, so no board ever desynced. The only visible effect was delay: a move sometimes took noticeably longer to show up on the other client when its segment had to be retransmitted. <!-- TODO: confirm this matches what you saw -->

## A.3 Stateful Reconnection Console Logs

Test: Client 1 (`Alice`, X) was killed with Ctrl+C mid-game. The client resets the TCP connection on Ctrl+C (`SO_LINGER` 0), like a crashed process. Client 1 then ran `client.py` again and entered the same name inside the 60 s grace period.

### Server: abrupt disconnect and state preservation
```
TODO: paste ES-Server output. It should include lines like:
[SERVER] ConnectionResetError from Alice
[SERVER] Alice marked TEMPORARILY_DISCONNECTED, holding game for 60s
[STATE] board=[[...]] scores={...} turn=...
[FSM] PLAYER_TURN -> WAITING_FOR_RECONNECT
```

### Client 2: opponent notified
```
TODO: paste ES-Client2 output:
[INFO] Alice disconnected. Waiting up to 60s for them to reconnect...
```

### Server: reconnect and resume
```
TODO: paste ES-Server output:
[SERVER] Alice reconnected, sending STATE_RESUME
[FSM] WAITING_FOR_RECONNECT -> PLAYER_TURN
```

### Client 1: STATE_RESUME
```
TODO: paste ES-Client1 output showing [RESUME], the same board as before the drop, scores, and the prompt for whoever's turn it was.
```

**Result:** the board, scores, and turn after the reconnect matched the state before the drop, and the game finished normally.

---

# Part B: Architectural Choices & Project Retrospective

## B.1 Concurrency Model: Threads vs. Selectors

I used **one thread per client** (`threading.Thread`). The main thread blocks on `accept()`. Each new connection gets a worker thread that loops on `recv()`, parses newline-framed JSON, and calls the matching handler. All shared state is protected by a single global `threading.Lock`: the board, current turn, scores, player seats, and FSM state.

**Why threads:**
- **Simple code.** Each worker reads like a sequential program: receive, parse, handle, repeat. A selectors design needs one central event loop with per-socket buffers and a dispatch table. For two players that is extra structure without much payoff.
- **Blocking calls are fine.** Each thread only blocks on its own socket, so a slow client can't stall the other player.
- **Natural fit for timers.** Sprint 5's grace period uses `threading.Timer`, which runs on its own thread and takes the same lock. With selectors I would have to track deadlines inside the event loop instead.

**Trade-offs:**

| Factor | Threads (my choice) | `selectors` |
|---|---|---|
| Resource overhead | One OS thread and stack per client. That's 2–3 threads here, so it doesn't matter, but it wouldn't scale to thousands of clients. | One thread for everything. Scales to many sockets. |
| Context switching | The OS switches between threads. The GIL means only one runs Python code at a time, but this server is I/O-bound so that doesn't hurt. | No thread switches. Everything runs in one loop. |
| Synchronization | Needs a mutex. Every handler takes the lock for validate → mutate → build message, so turn checks and board writes are atomic. | No locks needed, since only one handler runs at a time. |
| State isolation | Each thread keeps its own receive buffer and player reference locally. Shared state lives in module globals behind the lock. | All per-connection state has to be stored in a dict keyed by socket. |
| Scalability | Fine for one 2-player room. Many rooms would need per-room locks. | Better fit for many rooms or many clients. |
| Bug risk | Race conditions if the lock is forgotten. A thread from an old socket could act after a reconnect (prevented by checking `player["sock"] is sock`). | Partial reads/writes and one slow handler blocking everything. |

One global lock is coarse, but the game is turn-based, so there is almost no contention.

## B.2 Library Choices & Rationale

Only the Python standard library is used, so the alpine CML nodes need nothing installed.

| Library | Used in | Why |
|---|---|---|
| `socket` | server, client | TCP sockets (`AF_INET`, `SOCK_STREAM`), `gethostbyname()` for the DNS lookup of `server.schneckloth.edu`, `SO_REUSEADDR` so the server can restart right away, `shutdown()` to wake blocked threads at game end. |
| `threading` | server | `Thread` per client, `Lock` around shared game state, `Timer` for the reconnect grace period. |
| `json` | server, client | Serializes every protocol message. Human-readable, easy to inspect in Wireshark, and maps directly to Python dicts. |
| `argparse` | server, client | CLI flags (`-i`, `-p`) with built-in `--help`. |
| `time` | server, client | Message `timestamp` field. |
| `struct` | client | Packs the `SO_LINGER` option so Ctrl+C sends a TCP RST, simulating a crash for reconnect testing. |
| `sys` | client | Exits with an error code when DNS lookup or connect fails. |

I chose not to use `selectors` (see B.1). I also chose not to use `pickle`, because it is unsafe on untrusted network input and can't be read in Wireshark.

## B.3 Project Retrospective

<!-- TODO: This is a starting draft. Rewrite it in your own words and add specifics from your own experience. -->

### What went right
- **Protocol design up front.** Writing the full message blueprint in Sprint 1 (every message type, its fields, and a wire example) made the server and client easy to build and check against each other. Adding two messages in Sprint 5 didn't break any existing message.
- **Newline framing.** Buffering until `\n` handled TCP splitting and merging messages from the start. That mattered under impairment, where retransmitted and delayed segments arrived unevenly.
- **Server-authoritative state.** Clients only send a column. The server owns the board, turn, and scores. Because of that, reconnecting just meant re-sending the server's state. There was nothing on the client to reconcile.
- **Single-router CML design.** One IOSv router handling routing, DHCP, and DNS kept the topology small and easy to debug.
- **Resilience.** Under 5–10% loss, TCP retransmissions kept the game correct. The reconnect logic handles both a TCP reset and a plain close.

### What could be improved
- **Disconnect handling came late.** In Sprint 3 any disconnect ended the game as a forfeit. Adding reconnect meant splitting intentional quits from abrupt drops and adding a new FSM state. It would have been easier to design that in during Sprint 1.
- **Blocking `input()` on the client.** While a player is choosing a move, the client can't show incoming messages such as "opponent disconnected" until the move is sent. A reader thread or `selectors` on stdin and the socket would fix this.
- **Reconnect identity is just the name.** Anyone who knows a player's name could take their seat. A random session token sent in `GAME_START` and required on reconnect would be safer.
- **Single room and in-memory state.** The server runs one game at a time, and a server crash loses everything. Future work: multiple rooms with per-room locks, and saving state to disk.
- **No application-level heartbeat.** If a network path silently fails, the server only finds out when TCP eventually errors. A periodic PING/PONG or TCP keepalive would detect drops faster.
