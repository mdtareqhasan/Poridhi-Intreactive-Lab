# Linux Labs

A structured series of hands-on labs covering Linux system administration, text processing, networking, and security — aligned with the Linux course syllabus.

## Module 1: Linux Fundamentals


| Lab    | Title                                  | Topic                                                                    | Status   |
| ------ | -------------------------------------- | ------------------------------------------------------------------------ | -------- |
| Lab 01 | Mastering Linux File System Navigation | `pwd`, `cd`, `ls`, `find` — basic navigation and directory management    | Complete |
| Lab 02 | Linux User and Group Management        | Creating users/groups, primary vs supplementary groups, locking accounts | Complete |
| Lab 03 | User Account Management in Linux       | Full user lifecycle: create, set passwords, modify properties, delete    | Complete |
| Lab 04 | Managing Sudo Access                   | Role-based sudo privileges, `/etc/sudoers`, `/etc/sudoers.d`             | Complete |
| Lab 05 | Understanding `/etc/skel/`             | Skeleton directory as a new-user template, customizing default configs   | Complete |
| Lab 06 | Linux User Modification                | `usermod` deep dive — rename, shell/home dir, group membership, expiry   | Complete |
| Lab 07 | Mastering Linux File Permissions       | `umask`, `chmod`, `setfacl` — ACLs and principle of least privilege      | Complete |
| Lab 08 | Linux Performance Analysis             | `uptime`, `dmesg`, `vmstat` — monitoring CPU, memory, and I/O            | Complete |
| Lab 09 | System Logging and Monitoring          | `journalctl`, `syslog`, `/var/log` management, log rotation              | Complete |


## Module 2: Text Processing & Regular Expressions


| Lab    | Title                                        | Topic                                                                        | Status   |
| ------ | -------------------------------------------- | ---------------------------------------------------------------------------- | -------- |
| Lab 10 | Linux Pipes and I/O Redirection              | `\|`, `>`, `>>`, `<`, `2>`, `tee` — chaining commands and redirecting streams | Complete |
| Lab 11 | Text Processing with `grep`, `sed` and `awk` | Core syntax, common flags, and basic use cases for all three tools           | Complete |
| Lab 12 | Log Analysis with `awk` and `grep`           | Real-world log parsing, filtering, and reporting                             | Complete |
| Lab 13 | Bulk File Editing with `sed`                 | In-place substitution, deletion, multi-file editing                          | Complete |
| Lab 14 | Pattern Matching with Regular Expressions    | Regex syntax, character classes, anchors, groups across `grep`/`sed`/`awk`   | Complete |


## Module 3: Linux Networking & Security


| Lab    | Title                                              | Topic                                                                                       | Status      |
| ------ | -------------------------------------------------- | ------------------------------------------------------------------------------------------- | ----------- |
| Lab 15 | Network Interface & Routing Configuration          | `ip addr`, `ip link`, `ip route` — interface config and routing                             | Complete    |
| Lab 16 | Connection Monitoring with `netstat` and `ss`      | Active connections, listening ports, socket statistics                                      | Complete    |
| Lab 17 | Packet Capture and Traffic Analysis with `tcpdump` | Capturing on interfaces, filtering by host/port/protocol, reading and writing `.pcap` files | Complete    |
| Lab 18 | Firewall Management with `ufw`                     | Default policies, allow/deny rules, application profiles, logging                           | Complete    |
| Lab 19 | Advanced Firewall Rules with `iptables`            | Chains, rules, NAT, stateful filtering, persisting rules                                    | Complete    |


