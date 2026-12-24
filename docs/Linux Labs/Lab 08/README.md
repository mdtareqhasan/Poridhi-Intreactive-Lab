# Linux Performance Analysis

Ever wondered what's going on under the hood of your Linux system? Whether you're a sysadmin, developer, or just a curious tech enthusiast, understanding system performance is key to keeping things running smoothly. In this lab, we'll dive into a hands-on exploration of Linux performance analysis using a suite of powerful, built-in tools.

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/arch.png)

## 1. `uptime` - A Quick Pulse Check on System Load

Imagine you want to know how busy the system is. The `uptime` command is like asking, "How's the workload been?"

```bash
uptime
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-24.png)

This command gives you a snapshot of system load averages over the last 1, 5, and 15 minutes. These numbers represent the number of processes either running or waiting for CPU time, plus those blocked on I/O operations (like disk or network). If your system has 4 CPUs, a load average of 4 means it's fully utilized. Higher than 4? You might have a bottleneck.

**Why it matters**: Load averages help you gauge whether your system is keeping up with demand. A sudden spike could indicate a rogue process or an overloaded application.

## 2. `dmesg | tail` - Peeking at the System's Diary

Think of `dmesg` as the system's logbook, where the kernel scribbles notes about important events. By piping it to `tail`, we get the last 10 entries:

```bash
dmesg | tail
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-25.png)

These messages can reveal critical issues, like hardware failures or the dreaded **Out of Memory (OOM) killer** kicking in when the system runs out of RAM. The OOM killer is like a bouncer at a crowded club—it terminates processes to free up memory.

**Why it matters**: Checking recent kernel messages helps you catch problems early, like memory exhaustion or driver issues, before they spiral out of control.

## 3. `vmstat 1` - A Window into Virtual Memory

The `vmstat` command is like a dashboard for your system's memory and CPU activity. By adding `1`, it refreshes every second, giving you a real-time view:

```bash
$ vmstat 1
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-26.png)

Here are the key columns to watch:

| Column | Meaning | Red Flag |
|--------|---------|----------|
| **r** | Processes waiting for CPU | Higher than CPU count = CPU overload |
| **free** | Free memory (KB) | Very low = memory pressure |
| **si, so** | Swap in/out per second | Non-zero = system is swapping, likely out of memory |
| **us** | User CPU time (%) | High = heavy application load |
| **sy** | System CPU time (%) | >20% = kernel doing too much work (I/O issues?) |
| **id** | Idle CPU (%) | Low = system is busy |
| **wa** | Wait I/O (%) | High = disk or network bottleneck |

**Why it matters**: `vmstat` helps you spot CPU saturation, memory shortages, or I/O bottlenecks. For example, if `wa` is high, your disk might be slowing things down.

## 4. `mpstat -P ALL 1` - Zooming in on Each CPU

If `vmstat` is a dashboard, `mpstat -P ALL 1` is a per-CPU magnifying glass. It shows usage stats for each processor, updating every second:

```bash
$ mpstat -P ALL 1
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-27.png)

Key metrics include:

- **%usr**: Time spent on user applications.
- **%sys**: Time spent in the kernel (system calls, I/O).
- **%iowait**: Time waiting for I/O to complete.
- **%idle**: Time the CPU is twiddling its thumbs.

In the sample output, we can see that all 4 CPUs combined were only ~3.5% busy, with 95.76% idle. This system is chilling!

**Why it matters**: Uneven CPU usage could point to a misconfigured application or a single-threaded process hogging one core. `mpstat` helps you pinpoint the issue.

## 5. `pidstat 1` - Who's Eating All the CPU?

Now, let's get granular with `pidstat 1`, which shows CPU usage per process, refreshing every second:

```bash
$ pidstat 1
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-28.png)

Key columns:

- **UID**: User ID (0 = root).
- **PID**: Process ID.
- **%usr**: CPU used in user space.
- **%system**: CPU used in kernel space.
- **%CPU**: Total CPU usage.
- **Command**: The process name.

This is like catching a sneaky process red-handed. For example, a web server eating 80% CPU might need optimization.

**Why it matters**: `pidstat` lets you identify resource-hungry processes, helping you decide whether to optimize, kill, or renice them.

## 6. `iostat -xz 1` - Disk I/O Under the Microscope

Disk performance can make or break your system. `iostat -xz 1` gives you detailed I/O stats, updated every second:

```bash
$ iostat -xz 1
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-29.png)

It has two sections:

### `avg-cpu`
Shows CPU usage, similar to `mpstat`. In a sample, the CPU was 95.28% idle with minimal I/O wait—nice and relaxed.

### `Device` (e.g., `vda` disk)
Key metrics for the disk:

- **r/s, w/s**: Reads and writes per second (e.g., 14.87 reads, 785.99 writes).
- **rkB/s, wkB/s**: Read/write throughput (e.g., 68.83 KB/s read, 212.60 KB/s write).
- **r_await, w_await**: Average wait time for reads/writes (e.g., 0.07 ms—super fast).
- **aqu-sz**: Queue length (0.08 = no backlog).
- **%util**: Disk utilization (1.97% = almost idle).

**Why it matters**: High write activity or long wait times could indicate a stressed disk. Low utilization and fast response times, like in our example, mean your disk is happy.

---

## 7. `free -m` - Checking Memory Health

Memory is the lifeblood of your system. The `free -m` command shows memory usage in megabytes:

```bash
$ free -m
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-30.png)

What to look for:

- **Buffers/cached**: Shouldn't be near zero. These are used for file system caching, which speeds up disk access.
- **Swap usage**: Non-zero swap means your system is running out of RAM.
- **-/+ buffers/cache**: This line shows "available" memory more accurately.

**Why it matters**: Low free memory or active swapping signals memory pressure, which can slow your system to a crawl.

---

## 8. `sar -n DEV 1` - Network Performance Insights

Networks can be bottlenecks too. `sar -n DEV 1` shows network interface stats, refreshing every second:

```bash
$ sar -n DEV 1
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-31.png)

Key metrics:

- **rxkB/s, txkB/s**: Received/transmitted throughput in KB/s.
- **rxpck/s, txpck/s**: Packet rates.
- **%ifutil**: Network utilization (when available).

For context, a 1 Gbps network maxes out at ~125,000 KB/s, and 10 Gbps at ~1,250,000 KB/s.

**Why it matters**: High throughput or packet rates could indicate heavy network usage, like a backup job or streaming service.

## 9. `sar -n TCP,ETCP 1` - Keeping Tabs on TCP Health

TCP connections are the backbone of networked applications. `sar -n TCP,ETCP 1` monitors them:

```bash
$ sar -n TCP,ETCP 1
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-32.png)

Key metrics:

| Metric | Meaning | Watch For |
|--------|---------|-----------|
| **active/s** | Outbound connections per second | High = heavy client activity |
| **passive/s** | Inbound connections per second | High = busy server |
| **retrans/s** | Retransmissions per second | >0 = network or server issues |

Red flags include high retransmissions (network problems) or excessive connection rates (potential DoS).

**Why it matters**: TCP issues can degrade application performance or signal an attack. Monitoring helps you stay proactive.

## 10. `top` - The Real-Time Performance Hub

Finally, `top` is your all-in-one performance monitor, like a live TV broadcast of your system's activity:

```bash
$ top
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-33.png)

It shows CPU, memory, and per-process stats in real time. You can sort processes by CPU or memory usage, spot outliers, and even kill rogue processes directly.





## Stress-Testing: Dive into Performance Analysis

In this section, we’ll take through a hands-on lab where we push a Linux system to its limits—hammering the CPU, stressing memory, clogging the disk, and saturating the network.

### Setting Up the Lab

Before we start stressing our system, we need to set up the right tools. We’ll install tools to both stress the system and monitor its performance. All of these commands will be run on **`Poridhi`** Labs VM.

```bash
# Update package lists and install tools
sudo apt update
sudo apt install -y stress-ng sysstat iperf3 fio htop

# Enable and start sysstat for performance data collection
sudo systemctl enable sysstat
sudo systemctl start sysstat
```

Here’s what we’re installing:
- **stress-ng**: A versatile stress-testing tool to push CPU, memory, disk, and network.
- **sysstat**: Provides commands like `sar` and `mpstat` for detailed system stats.
- **iperf3**: Measures network bandwidth.
- **fio**: Tests disk I/O performance.
- **htop**: A colorful, interactive version of `top` for process monitoring.

With our toolkit ready, let’s jump into the scenarios!

### Scenario 1: Cranking Up the CPU Heat

In this scenario, we’re going to stress the CPU and see how the CPU handles max load. We’ll use `stress-ng` to simulate heavy CPU usage and monitor the system’s response.

#### Step 1: Baseline Metrics (Before Stress)

Before stressing the CPU, let’s check the system’s idle state using these commands in separate terminals:

```bash
# Terminal 1: Overall system stats
watch -n 1 'uptime; echo "---"; vmstat 1 1; echo "---"; mpstat 1 1'

# Terminal 2: Per-process CPU usage
pidstat 1

# Terminal 3: Per-CPU utilization
mpstat -P ALL 1
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-3.png)

Here’s what we see:
- **`uptime`**: Load averages are low (e.g., 2.19, 1.01, 0.42), meaning the system is barely working.
- **`vmstat`**: CPU is ~90% idle, with minimal user (`us`) and system (`sy`) activity.
- **`mpstat -P ALL`**: All cores are ~95% idle. The system is practically napping!

This baseline tells us the system is healthy and ready for action.

### Step 2: Stress the CPU

Let’s crank things up with `stress-ng`, which will spawn one CPU-hogging process per core:

```bash
stress-ng --cpu $(nproc) --timeout 300s --metrics-brief
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-4.png)

This command runs for 300 seconds, keeping each core at 100% utilization. It’s like asking your CPU to solve a million math problems at once!

### Step 3: Monitoring During Stress

Now, let’s check our monitoring terminals:

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-1.png)


- **`uptime`**: Load averages climb (e.g., 3.52, 1.71, 0.84). The system is feeling the pressure!
- **`mpstat -P ALL`**: All cores are now ~100% busy, with some kernel activity on one core.
- **`pidstat`**: Shows four `stress-ng-cpu` processes, each eating ~100% of a core. These are our culprits!

### Step 4: Post-Stress Analysis

Once the 300 seconds are up, the system calms down. Check the monitors again to confirm the load averages drop and CPUs return to mostly idle. This confirms the system handled the stress and recovered gracefully.

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image.png)

**Why it matters**: High CPU load is common in compute-heavy tasks like video encoding or machine learning. Monitoring helps you confirm the system is maxed out and identify which processes are responsible.

### Scenario 2: Memory Pressure & OOM Killer

Now, let’s see how the system copes when memory is scarce. It’s like filling a backpack to the brim and seeing if it bursts!

#### Step 1: Monitor Memory

Open a terminal to watch memory usage:

```bash
watch -n 1 'free -m; echo "---"; vmstat 1 1'
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-5.png)

This shows free memory and swap activity in real time. At baseline, you’ll likely see plenty of free memory and no swap usage.

#### Step 2: Stress Memory (Gradual)

Let’s start gently by consuming 80% of available memory:

```bash
stress-ng --vm 1 --vm-bytes 80% --vm-keep --timeout 300s
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-6.png)

This spawns one process that hogs 80% of RAM for 300 seconds. Check `free -m`—you’ll see free memory drop, but the system should stay stable since it’s not maxed out.

### Step 3: Go Extreme (Trigger OOM)

Now, let’s push the limits with two processes eating 95% of memory each:

```bash
stress-ng --vm 2 --vm-bytes 95% --timeout 120s
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-7.png)

This command spawns **2 memory-hogging processes**, each attempting to consume **up to 95% of available memory**, for **120 seconds**.

#### Step 4: Watch for the OOM Killer

When memory runs out, Linux’s **Out of Memory (OOM) killer** steps in like a referee, terminating processes to free up RAM. Check for OOM activity:

```bash
sudo dmesg | tail -f
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-8.png)

In our test, the OOM killer terminated a `stress-ng-vm` process (PID 84005) that was using ~3.8 GB of RAM. The kernel’s **OOM reaper** quickly freed the memory, stabilizing the system.

**Why it matters**: Memory exhaustion can crash applications or slow the system to a crawl. Monitoring memory and checking for OOM events helps you understand when and why the system is struggling.

### Scenario 3: Disk I/O Overload

Disks can be a major bottleneck, especially for database servers or file-heavy workloads. Let’s clog the disk and see what happens.

### Step 1: Baseline I/O Metrics

Before stressing, check disk activity:

```bash
iostat -xz 1
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-10.png)


```bash
vmstat 1
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-11.png)

At baseline, you’ll likely see low read/write rates and minimal I/O wait (`wa` in `vmstat`).

### Step 2: Stress the Disk

Let’s stress the disk with four I/O-intensive processes:

```bash
stress-ng --io 4 --timeout 300s --metrics-brief
```

This simulates heavy disk activity with small, frequent reads and writes.

### Step 3: Monitor During Stress

Check `iostat -xz 1` again. You might see:

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-14.png)
- High writes per second (`w/s`), but low write throughput (`wkB/s`).
- Disk utilization (`%util`) at 100%.
- High kernel CPU usage (`%system`) and some I/O wait (`%iowait`).

This happens because `stress-ng --io` performs tiny, frequent writes, overwhelming the disk scheduler.

To identify the culprits, install and run `iotop`:

```bash
sudo apt install iotop
iotop
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-13.png)

You’ll see `stress-ng` processes dominating disk I/O.

**Why it matters**: Disk bottlenecks can slow down applications like databases or web servers. Monitoring I/O stats helps you pinpoint whether the disk is the weak link.

### Scenario 4: Network Saturation

Finally, let’s flood the network to test its limits. Think of this as a digital traffic jam!

### Step 1: Baseline Network Metrics

Monitor network activity with `sar` and `ss`:

```bash
sar -n DEV 1
sar -n TCP,ETCP 1
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-22.png)
![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-16.png)

Monitor network connections:

```bash
ss -tuln
```
This command displays **listening and open sockets** (`ss`) for:

* `-t`: TCP sockets
* `-u`: UDP sockets
* `-l`: Listening sockets
* `-n`: Show IPs and ports numerically (not resolving names)


![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-18.png)

You can also use `iftop` for real-time bandwidth monitoring:

```bash
sudo apt install iftop
iftop
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-17.png)

At baseline, you might see:
- Low throughput (`rxkB/s`, `txkB/s`) and packet rates (`rxpck/s`, `txpck/s`).
- No TCP retransmissions (`retrans/s` = 0).
- Listening sockets (e.g., SSH on port 22, a web app on 8080).

### Step 2: Stress the Network

We’ll use two methods to generate network load.

#### Method 1: `iperf3` for Bandwidth Testing

In one terminal, start an `iperf3` server:

```bash
iperf3 -s -p 5001
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-19.png)

In another, run a client to flood the network with four parallel streams for 300 seconds:

```bash
iperf3 -c localhost -p 5001 -t 300 -P 4
```

Check `sar -n DEV 1` and `iftop`—you’ll see high throughput and packet rates.

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-20.png)
![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-21.png)

#### Method 2: `stress-ng` for Socket Stress

Alternatively, use `stress-ng` to open 10 socket connections:

```bash
stress-ng --sock 10 --timeout 300s
```

![alt text](https://raw.githubusercontent.com/poridhiEng/lab-asset/refs/heads/main/Linux%20Labs/Lab%2008/images/image-23.png)

This simulates a busy server handling multiple connections.

### Step 3: Analyze During Stress

With `iperf3` or `stress-ng` running, check:
- **`sar -n DEV 1`**: High `rxkB/s` and `txkB/s` indicate heavy traffic.
- **`sar -n TCP,ETCP 1`**: Look for retransmissions (`retrans/s` > 0), which suggest network issues.
- **`ss -tuln`**: Confirms open sockets.
- **`iftop`**: Shows real-time bandwidth usage.

In our test, `iperf3` pushed significant traffic with no errors, and `stress-ng` created socket activity without retransmissions. The network held up well!

**Why it matters**: Network saturation can degrade services like web servers or file transfers. Monitoring helps you confirm network capacity and detect issues like packet loss.

## Conclusion

In this lab, we have seen how to stress the system and monitor its performance. We have seen how to identify performance bottlenecks and how to fix them.








