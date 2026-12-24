# Connection Monitoring with `netstat` and `ss`

When an application stops accepting connections, a port appears to be in use by an unknown process, or connection counts are climbing unexpectedly — the first step is not to guess, it is to ask the kernel directly. Two tools give you a live, complete view of every socket on the system: `ss` (socket statistics, the modern tool built into `iproute2`) and `netstat` (the classic, still present on almost every Linux system in existence).

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/7549ac1f4b11cc59ba30c571a184bc22b28fce46/Linux%20Labs/Lab%2016/images/ss-arch.svg)

A **socket** is the kernel's representation of one endpoint of a network connection — the combination of an IP address, a port, and a transport protocol (TCP or UDP). When a service starts, it creates a socket and puts it into `LISTEN` state. When a client connects, the kernel creates a second socket specifically for that conversation. Understanding how to read this information — filtering by state, port, process, and address family — is one of the most essential diagnostic skills in Linux.

By the end of this lab, you will be able to:

- List all listening ports and identify which process owns each one with `ss` and `netstat`
- Filter connections by state, port, and protocol
- Interpret TCP connection states (`LISTEN`, `ESTABLISHED`, `TIME_WAIT`, `CLOSE_WAIT`)
- Count connections per state to spot anomalies like a `CLOSE_WAIT` buildup
- Know when to use `ss` vs `netstat` and how their output differs

## The Scenario: Something Is Listening on Port 9090

The operations team at `Poridhi.io` has flagged an alert: **api-server-01** is consuming more ports than expected, and the monitoring dashboard shows connection counts climbing on port `9090` — a port that should not be in use. Nobody deployed anything new. You need to answer four questions:

1. What is listening on port 9090, and which process owns it?
2. How many connections are currently `ESTABLISHED` on that port?
3. Are there any connections stuck in `TIME_WAIT` or `CLOSE_WAIT`?
4. What are all the ports this server is currently listening on?

To simulate this on a lab VM, we will use `netcat` and Python's built-in HTTP server to create services and connections that can be investigated with the real tools.

## Part 1: TCP Connection States

Before reading socket output, you need to understand what the **State** column means. TCP is a stateful protocol — each connection moves through a defined lifecycle as it opens, transfers data, and closes.

| State | What it means | What to look for |
|-------|--------------|-----------------|
| `LISTEN` | Socket is waiting for incoming connections | A service is running and accepting clients |
| `ESTABLISHED` | Connection is active — data can flow | Normal active client/server communication |
| `TIME_WAIT` | Connection was closed by this end; waiting to ensure the remote ACK arrived | Short-lived — clears automatically after ~60 seconds. High counts are normal on busy HTTP servers |
| `CLOSE_WAIT` | Remote end closed; local application has not called `close()` yet | Growing counts indicate a bug — the app is not closing sockets properly |
| `SYN_SENT` | Connection attempt in progress — SYN sent, waiting for SYN-ACK | Expected briefly; persistent entries suggest a blocked port |
| `SYN_RECV` | SYN received — completing the three-way handshake | Expected briefly; large backlogs suggest a SYN flood |
| `FIN_WAIT1` / `FIN_WAIT2` | This side initiated the close sequence | Transient during normal shutdown |
| `LAST_ACK` | Waiting for the final ACK from the remote | Transient |

In a healthy system, you expect to see mostly `LISTEN` and `ESTABLISHED`. A large number of `TIME_WAIT` entries indicates high connection turnover — common for HTTP/1.1 servers. A growing number of `CLOSE_WAIT` entries almost always means a bug in the application code.

## Part 2: Exploring Your Current System State

Before starting any services, take a baseline reading of your VM's socket state. This gives you a reference point — you will see exactly how the output changes after Part 3's setup steps, which makes the later investigation sections more meaningful.

### Step 1: Check What Is Currently Listening

```bash
sudo ss -tlnp
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/7549ac1f4b11cc59ba30c571a184bc22b28fce46/Linux%20Labs/Lab%2016/images/image.png)

In the Poridhi lab environment you will see more than just SSH. Here is what each pre-existing listener is:

| Port | Process | What it is | Relevant to this lab? |
|------|---------|-----------|----------------------|
| `53` (×2) | `systemd-resolve` | DNS stub resolver — handles DNS queries from local processes. Two listeners: one on `127.0.0.53` and one on `127.0.0.54` | No |
| `22` | `sshd` | SSH server — carrying your active session. Listed twice: once for IPv4 (`0.0.0.0`) and once for IPv6 (`[::]`) | Read-only observation only |
| `3000` | `node` | A Node.js application pre-deployed on the Poridhi platform | No — do not modify |
| `7070` | `node` | A second Node.js application pre-deployed on the Poridhi platform | No — do not modify |

Make a mental note of everything listed here — this is your baseline. After Part 3, you will see port `9090` (netcat) and `8080` (Python HTTP server) added to this list.

### Step 2: Check Active Connections

```bash
ss -tn state established
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/7549ac1f4b11cc59ba30c571a184bc22b28fce46/Linux%20Labs/Lab%2016/images/image-1.png)

**What the Columns Mean:**

```bash
Recv-Q  →  data received but not yet read by the app (0 = healthy)
Send-Q  →  data sent but not yet acknowledged (0 = healthy)
Local Address:Port  →  this machine's IP and port
Peer Address:Port   →  the remote machine's IP and port
```

All `Recv-Q` and `Send-Q` values are `0` here — meaning no data is stuck or backed up anywhere. Everything is healthy.

> **Note:** Do not modify anything in this part. This is observation only — you are reading the real state of your VM before generating anything new to investigate.

## Part 3: Setting Up the Lab Environment

We will start three services to give us something realistic to investigate.

### Step 1: Install Required Tools

```bash
sudo apt update && sudo apt install -y netcat-openbsd net-tools
```

`net-tools` provides `netstat`. `netcat-openbsd` gives us `nc`, which we will use to create listening services and active connections.

### Step 2: Start a Listener on Port 9090

Open a **second terminal** and start a netcat listener — this is our "mystery service":

```bash
# Terminal 2 — keep this running
nc -lk 9090
```

The `-l` flag puts netcat into listen mode. The `-k` flag keeps it alive after each client disconnects, so it continues accepting new connections.

### Step 3: Start an HTTP Server on Port 8080

Open a **third terminal** and start Python's built-in HTTP server:

```bash
# Terminal 3 — keep this running
python3 -m http.server 8080
```

### Step 4: Create Active Connections to Port 9090

Back in **Terminal 1**, open three connections to the netcat listener in the background:

```bash
nc localhost 9090 &
nc localhost 9090 &
nc localhost 9090 &
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/7549ac1f4b11cc59ba30c571a184bc22b28fce46/Linux%20Labs/Lab%2016/images/image-2.png)

We now have: a mystery service on `9090`, an HTTP server on `8080`, and three active connections. Let's investigate.

## Part 4: Socket Statistics with `ss`

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/7549ac1f4b11cc59ba30c571a184bc22b28fce46/Linux%20Labs/Lab%2016/images/socket-sequence.svg)

`ss` is the modern replacement for `netstat`. It queries the kernel directly via the netlink interface, making it faster and more accurate — especially on systems with thousands of sockets. It is the preferred tool on any modern Linux system.

### Step 1: List All Listening Sockets

```bash
sudo ss -tlnp
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/7549ac1f4b11cc59ba30c571a184bc22b28fce46/Linux%20Labs/Lab%2016/images/image-3.png)

Breaking down the flags:

| Flag | Meaning |
|------|---------|
| `-t` | Show TCP sockets only |
| `-l` | Show only sockets in the `LISTEN` state |
| `-n` | Numeric output — do not resolve hostnames or port names |
| `-p` | Show the process (PID and name) that owns each socket |

The output columns:

| Column | Meaning |
|--------|---------|
| `Netid` | Protocol (`tcp`, `udp`, `unix`) |
| `State` | Socket state |
| `Recv-Q` | Bytes in receive queue waiting for the application |
| `Send-Q` | For LISTEN sockets: the connection backlog size |
| `Local Address:Port` | IP address and port this socket is bound to |
| `Peer Address:Port` | Remote end (`0.0.0.0:*` for listeners — accepting from any address) |
| `Process` | PID and program name (requires `sudo` for sockets owned by other users) |

You should see `nc` on port `9090` and `python3` on port `8080`.

> **Note:** The `Local Address` `0.0.0.0` means the service is listening on all IPv4 interfaces. `127.0.0.1` means localhost only. `[::]` means all IPv6 interfaces.

### Step 2: List All Established Connections

```bash
ss -tnp state established
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/7549ac1f4b11cc59ba30c571a184bc22b28fce46/Linux%20Labs/Lab%2016/images/image-4.png)

This filters to only `ESTABLISHED` connections. The three `nc` background processes we started should appear here, each with a different ephemeral source port connecting to `127.0.0.1:9090`.

Notice that each connection appears **twice** — once for the client socket and once for the server socket on the same machine, because both ends are on the same host.

### Step 3: Filter by Port

```bash
# Show all connections (any state) involving port 9090
ss -tnp '( dport = :9090 or sport = :9090 )'
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/7549ac1f4b11cc59ba30c571a184bc22b28fce46/Linux%20Labs/Lab%2016/images/image-5.png)

The filter expression is `ss`'s built-in query language. `dport` matches the destination port (the server's listening port), `sport` matches the source port (the client's ephemeral port). Together they show every socket touching port `9090` from either direction.

### Step 4: Count Connections per State

```bash
ss -tan | awk 'NR>1 {print $1}' | sort | uniq -c | sort -rn
```

Breaking down the pipeline:
- `ss -tan` — TCP, all states, numeric
- `awk 'NR>1 {print $1}'` — skip the header, print the State column
- `sort | uniq -c` — count unique values
- `sort -rn` — sort by count, highest first

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/7549ac1f4b11cc59ba30c571a184bc22b28fce46/Linux%20Labs/Lab%2016/images/image-6.png)

On a production web server, this one-liner tells you instantly whether you have a `TIME_WAIT` storm, a `CLOSE_WAIT` accumulation, or a healthy mix of `ESTABLISHED` and `LISTEN`.

**Why it matters**: `ss` is the standard first step when an application reports "address already in use", "connection refused", or "too many open files". Listing listening sockets confirms the service is actually running; listing established connections confirms clients can reach it; counting by state identifies pathological patterns.

## Part 5: Classic Network Statistics with `netstat`

`netstat` is part of the `net-tools` package and has been on Linux systems since the early 1990s. While `ss` is the preferred modern tool, `netstat` remains relevant because it is pre-installed on nearly every system you will encounter, its output format is widely documented, and it provides some views (interface statistics, routing tables) that `ss` does not replicate.

### Step 1: List All Listening Ports

```bash
sudo netstat -tlnp
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/7549ac1f4b11cc59ba30c571a184bc22b28fce46/Linux%20Labs/Lab%2016/images/image-7.png)

The flags carry the same meaning as in `ss`. The output columns:

| Column | Meaning |
|--------|---------|
| `Proto` | `tcp`, `tcp6`, `udp`, `udp6` |
| `Recv-Q` | Bytes received but not yet read by the application |
| `Send-Q` | Bytes sent but not yet acknowledged by the remote |
| `Local Address` | Bound IP and port |
| `Foreign Address` | Remote IP and port (`0.0.0.0:*` for listeners) |
| `State` | Connection state |
| `PID/Program name` | Process ID and executable name of the socket owner |

### Step 2: List All Connections Across All States

```bash
sudo netstat -tanp
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/7549ac1f4b11cc59ba30c571a184bc22b28fce46/Linux%20Labs/Lab%2016/images/image-8.png)

The `-a` flag adds all states to the output, not just `LISTEN`. This is the full picture — listeners, active connections, and connections in teardown states all at once.

### Step 3: Filter for a Specific Port

```bash
sudo netstat -tanp | grep ':9090'
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/7549ac1f4b11cc59ba30c571a184bc22b28fce46/Linux%20Labs/Lab%2016/images/image-9.png)

Piping through `grep` on the port number is the standard `netstat` filtering technique. You will see both the `LISTEN` entry (owned by `nc`) and the three `ESTABLISHED` connections.

### Step 4: View Network Interface Statistics

`netstat -i` shows packet-level counters for each interface — useful for spotting hardware errors that the routing tools cannot see:

```bash
netstat -i
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/7549ac1f4b11cc59ba30c571a184bc22b28fce46/Linux%20Labs/Lab%2016/images/image-10.png)

| Column | Meaning |
|--------|---------|
| `MTU` | Maximum transmission unit configured on the interface |
| `RX-OK` | Received frames without errors |
| `RX-ERR` | Received frames with errors |
| `RX-DRP` | Received frames dropped (buffer overflow or filter) |
| `RX-OVR` | Received frames lost due to buffer overflow |
| `TX-OK` | Transmitted frames without errors |
| `TX-ERR` | Transmit errors |
| `TX-DRP` | Transmitted frames dropped |

Any non-zero value in `RX-ERR`, `RX-DRP`, `TX-ERR`, or `TX-DRP` on a production interface warrants investigation — these point to hardware problems, driver issues, or overloaded buffers.

### Step 5: View the Routing Table

```bash
netstat -rn
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/7549ac1f4b11cc59ba30c571a184bc22b28fce46/Linux%20Labs/Lab%2016/images/image-11.png)

`-r` shows the routing table, `-n` keeps addresses numeric. This is the same routing table you saw with `ip route show` in previous lab — just a different output format.

| Column | Meaning |
|--------|---------|
| `Destination` | Network or host this entry matches |
| `Gateway` | Next-hop address (`0.0.0.0` means direct delivery) |
| `Genmask` | Subnet mask in dotted decimal (equivalent to CIDR prefix length) |
| `Flags` | `U` = up, `G` = via a gateway, `H` = host route |
| `Iface` | Interface to send matching traffic out of |

**Why it matters**: `netstat -i` is the fastest way to check for a flapping interface or a NIC accumulating hardware errors. High `TX-DRP` and `TX-ERR` values together often indicate a cable or switch problem rather than a software issue — something `ss` and `ip` will not show you.

## Part 6: `ss` vs `netstat` — When to Use Which

| Task | Preferred tool | Command |
|------|---------------|---------|
| List all listening TCP ports | `ss` | `sudo ss -tlnp` |
| Find which process owns a port | `ss` | `sudo ss -tlnp sport = :<port>` |
| Count connections by state | `ss` | `ss -tan \| awk 'NR>1 {print $1}' \| sort \| uniq -c` |
| Show socket memory/buffer info | `ss` | `ss -tm` |
| Filter connections by state | `ss` | `ss -tn state <statename>` |
| Show all connections including states | `netstat` | `sudo netstat -tanp` |
| View interface error counters | `netstat` | `netstat -i` |
| View routing table in classic format | `netstat` | `netstat -rn` |
| Quick check on a server without iproute2 | `netstat` | `sudo netstat -tanp` |

**The key technical difference:** `ss` queries the kernel via **netlink sockets** and is accurate to the millisecond. `netstat` reads from `/proc/net/tcp` and `/proc/net/udp`, which are snapshots updated on each read — slightly stale on very busy systems with thousands of connections.

## Part 7: Answering the Investigation Questions

Now let's answer the original four questions the operations team raised.

### Q1: What is listening on port 9090, and which process owns it?

```bash
sudo ss -tlnp sport = :9090
```

The `Process` column shows the PID and program name. In our lab, it shows `nc` along with its PID. In production, this might reveal an unexpected service, a forgotten test process, or a legitimate background daemon.

### Q2: How many connections are currently ESTABLISHED on that port?

```bash
ss -tn state established '( dport = :9090 or sport = :9090 )' | grep -v "^Netid" | wc -l
```

Remember that on localhost, each connection appears twice (one socket for each end), so divide by two to get the true number of client connections.

### Q3: Are there connections stuck in CLOSE_WAIT?

```bash
ss -tn state close-wait
```

If this returns no rows, the system is healthy — no sockets are stuck waiting for the application to call `close()`. In production, a growing list of `CLOSE_WAIT` entries on a specific port almost always means the application serving that port has a connection leak.

### Q4: What are all ports currently listening on this server?

```bash
sudo ss -tlnp
```

This is the authoritative list of every port accepting connections on this machine. Compare it against your expected service manifest — anything unexpected warrants immediate investigation.

## Conclusion

In this lab, we used `ss` and `netstat` to answer every question a network diagnostic session typically raises:

- `ss -tlnp` — what is listening and which process owns each socket
- `ss -tnp state established` — which connections are currently active
- `ss -tan | awk ...` — how many connections are in each state across the system
- `netstat -i` — are any interfaces accumulating hardware-level errors
- `netstat -rn` — what does the routing table look like in the classic format

The diagnostic pattern is always the same: start with listening ports to confirm services are running, then look at established connections to confirm clients are connecting successfully, then count by state to detect pathological patterns like `TIME_WAIT` accumulation (high connection churn) or `CLOSE_WAIT` buildup (application not closing sockets). `ss` and `netstat` give you the complete picture in seconds — and that speed matters when something is failing in production.