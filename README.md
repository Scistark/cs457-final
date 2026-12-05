# CS 457 Final Project: Networked Connect 4

A two-player console Connect 4 game over TCP, built over six sprints for CS 457 (Computer Networks). One authoritative server holds the game state. Two clients find the server through DNS (`server.schneckloth.edu`) and play in the terminal. The project runs in a Cisco CML topology with one IOSv router doing routing, DHCP, and DNS for three subnets.

**Student:** Eli Schneckloth

## Features
- Custom application protocol: newline-delimited JSON over TCP ([sprint_1_protocol.md](sprint_1_protocol.md))
- Server-side move validation, turn enforcement, win and draw detection, and score tracking
- Multithreaded server: one worker thread per client, one global lock around shared game state
- DNS hostname resolution with a clear error if the name can't be resolved
- **Stateful disconnect and reconnect (Sprint 5):** if a client drops mid-game, the server holds the board, scores, and turn for a grace period. The player rejoins with the same name and gets a `STATE_RESUME`.

## Requirements
- Python 3.6 or newer (standard library only, nothing to install)
- For the full deployment: Cisco CML with the topology in [sprint_4_topology.yaml](sprint_4_topology.yaml)

## Running

Start the server (on `ES-Server`, 192.168.20.100):
```
python3 server.py -p 8080
```

Start each client (on `ES-Client1` and `ES-Client2`):
```
python3 client.py -i server.schneckloth.edu -p 8080
```

To test on one machine, use `-i localhost`.

### CLI flags

| Program | Flag | Required | Description |
|---|---|---|---|
| server.py | `-p`, `--port` | yes | TCP port to listen on |
| client.py | `-i`, `--hostname` | yes | Server DNS name or IP |
| client.py | `-p`, `--port` | yes | Server port |

### Playing
- Player 1 is `X` and goes first. Player 2 is `O`.
- On your turn, type a column number `0`–`6`.
- Type `q` to quit. This sends `DISCONNECT`, and your opponent wins by forfeit.
- Press **Ctrl+C** (or close the terminal) to drop without quitting. The server holds your seat for 60 seconds. Run the client again and enter the same name to resume the game.

## Network Topology (CML)

| Node | Interface | Address | Role |
|---|---|---|---|
| ES-R1 (IOSv) | Gi0/1 | 192.168.10.1/24 | Gateway for Subnet A, DHCP pool `CLIENT1_POOL`, DNS server |
| ES-R1 | Gi0/2 | 192.168.11.1/24 | Gateway for Subnet B, DHCP pool `CLIENT2_POOL`, DNS server |
| ES-R1 | Gi0/3 | 192.168.20.1/24 | Gateway for Subnet C (server) |
| ES-Client1 | eth0 | DHCP 192.168.10.x | Player X |
| ES-Client2 | eth0 | DHCP 192.168.11.x | Player O |
| ES-Server | eth0 | 192.168.20.100 (static) | Game server |

R1 resolves `server.schneckloth.edu` to 192.168.20.100 with `ip dns server` and `ip host`.

## Repository Layout

| Path | Contents |
|---|---|
| `server.py` | Game server: threads, FSM, game logic, reconnect handling |
| `client.py` | Console client: DNS lookup, board rendering, input |
| `sprint_0_sow.md` | Statement of Work (Sprint 0) |
| `sprint_1_protocol.md` | Application protocol blueprint (Sprint 1, updated in Sprint 5) |
| `sprint_1_fsm.md` | Server finite state machine (Sprint 1, updated in Sprint 5) |
| `sprint_2_concurrency.md` | Concurrency design (Sprint 2, updated in Sprint 5) |
| `docs/sequence_diagram.md` | Move validation sequence diagram |
| `docs/ai_prompts.md` | AI prompting strategy (Sprint 3) |
| `Sprint 3.pdf` | Sprint 3 submission |
| `sprint_4_topology.yaml` | Exported CML topology (Sprint 4) |
| `sprint_4_network_report.pdf`, `sprint_4_dns_lookup.pcap` | Sprint 4 report and DNS capture |
| `sprint_5_report.md` | Sprint 5 impairment, reconnection, and architecture report |
| `sprint_5_degraded_network.pcap` | Capture of gameplay under CML link impairment |
| `sprint_5_video_walkthrough.mp4` | 10-minute video walkthrough (or link in the report) |
