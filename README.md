# NetLab-Simulator

<p align="center">
  <strong>A GUI-Based Network Simulator for Learning and Experimentation</strong>
</p>

<p align="center">
  An educational network simulator built with Python and PySide6, designed to help students understand networking concepts through interactive topology building, device configuration, and Cisco-inspired CLI commands.
</p>

<p align="center">
  <a href="README_FA.md">نسخه فارسی</a> |
  <a href="https://github.com/ErfanHosseinzadeh963/NetLab-Simulator">GitHub Repository</a>
</p>

---

## Overview

**NetLab-Simulator** is an educational network simulation application developed with Python and PySide6.

It provides a graphical environment where users can build network topologies, connect PCs, switches, and routers, configure network interfaces, and experiment with networking concepts through a Cisco-inspired command-line interface.

The project focuses on networking fundamentals, practical experimentation, and CCNA-related learning.

## Screenshots

### Network Topology

![Network Topology](screenshots/topology-overview.png)

### Router CLI

![Router CLI](screenshots/router-cli.png)

### PC IP Configuration

![PC IP Configuration](screenshots/pc-ip-configuration.png)

### PC Desktop and Command Prompt

![PC Desktop and Command Prompt](screenshots/pc-desktop-command-prompt.png)

---

## Features

### 1. Graphical Network Environment

- Interactive graphical workspace.
- Visual placement of network devices.
- PC, Switch, and Router support.
- Visual connections between devices.
- Device-specific configuration windows.
- PC desktop and network configuration interface.

### 2. Cisco-Inspired Command-Line Interface

- Cisco-style CLI with command abbreviations.
- Command resolution.
- User EXEC and Privileged EXEC modes.
- Global and Interface Configuration modes.
- Hostname configuration.
- Enable password and secret configuration.
- Console and VTY authentication.
- Interface IP configuration.
- Interface administrative state management.
- Running and startup configuration.
- Configuration saving and loading.

### 3. Switching and VLAN

- VLAN creation and deletion.
- VLAN name configuration.
- Access port configuration.
- Access VLAN assignment.
- Trunk port configuration.
- Allowed VLAN configuration.
- VLAN-aware forwarding and traffic isolation.
- Trunk status inspection.

### 4. Routing and Network Connectivity

- Static routing.
- Multi-router network connectivity.
- Simulated ICMP ping.
- Default gateway configuration.
- Network interface status management.
- Logical ARP request and reply simulation.
- ARP cache management.
- ARP table inspection.

### 5. Network Discovery and Remote Access

- CDP neighbor discovery simulation.
- LLDP neighbor discovery simulation.
- Simulated Telnet sessions.
- Educational SSH session simulation.
- VTY line configuration.
- Local username and password authentication.

### 6. Security

- PBKDF2-HMAC-SHA256 password hashing.
- Unique random salts.
- Console and VTY authentication.
- Protected password input.
- Sensitive credential redaction in configuration output.
- Backward compatibility with legacy password formats.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11+ | Main programming language |
| PySide6 | Graphical user interface |
| Qt Graphics View | Network topology workspace |
| Poetry | Dependency management |
| pytest | Automated testing |
| Ruff | Code quality and linting |

---

## Project Structure

```text
NetLab-Simulator/
├── assets/
├── configs/
├── projects/
├── screenshots/
├── src/
│   ├── cli/
│   │   ├── cli_parser.py
│   │   ├── command_resolver.py
│   │   ├── device_config.py
│   │   └── terminal.py
│   ├── security/
│   │   └── passwords.py
│   ├── connections.py
│   ├── device_panel.py
│   ├── devices.py
│   ├── main_window.py
│   ├── network_engine.py
│   ├── pc_window.py
│   ├── project_manager.py
│   └── workspace.py
├── tests/
├── main.py
├── pyproject.toml
├── poetry.lock
├── README.md
└── README_FA.md
```

---

## Requirements

- Linux (Ubuntu recommended).
- Python 3.11 or newer.
- Python version below 3.16.
- Poetry.

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/ErfanHosseinzadeh963/NetLab-Simulator.git
cd NetLab-Simulator
```

### 2. Install Dependencies

```bash
poetry install
```

### 3. Run the Application

```bash
poetry run python main.py
```

---

## Getting Started

1. Launch NetLab-Simulator.
2. Add PCs, switches, and routers to the workspace.
3. Connect devices using the connection tool.
4. Open a device window or terminal.
5. Configure network interfaces.
6. Configure VLANs and routing when needed.
7. Use CLI commands to inspect device configurations.
8. Test connectivity with `ping`.

---

## CLI Examples

### Basic Router Configuration

```text
Router> enable
Router# configure terminal

Router(config)# hostname R1

R1(config)# interface GigabitEthernet0/0
R1(config-if)# ip address 192.168.1.1 255.255.255.0
R1(config-if)# no shutdown

R1(config-if)# exit
R1(config)# end

R1# show ip interface brief
R1# show running-config
R1# write memory
```

### VLAN Configuration

```text
SW1> enable
SW1# configure terminal

SW1(config)# vlan 10
SW1(config-vlan)# name SALES
SW1(config-vlan)# exit

SW1(config)# interface FastEthernet0/1
SW1(config-if)# switchport mode access
SW1(config-if)# switchport access vlan 10

SW1(config-if)# end
SW1# show vlan brief
```

### Trunk Configuration

```text
SW1# configure terminal

SW1(config)# interface GigabitEthernet0/1
SW1(config-if)# switchport mode trunk
SW1(config-if)# switchport trunk allowed vlan all

SW1(config-if)# end
SW1# show interfaces trunk
```

### ARP Inspection

```text
R1# show ip arp
R1# clear arp-cache
```

Available commands depend on the device type and the features currently implemented in the simulator.

---

## Testing

Run the automated test suite:

```bash
poetry run python -m pytest -v
```

Run Ruff:

```bash
poetry run ruff check src tests
```

Check Python compilation:

```bash
poetry run python -m compileall -q src tests
```

### Latest Validation

| Check | Result |
|---|---|
| Automated tests | 12 passed |
| Ruff | All checks passed |
| Python compilation | Passed |

---

## Roadmap

Planned improvements include:

- Dynamic routing protocols.
- DHCP implementation.
- More complete ARP and switching behavior.
- MAC address table learning and inspection.
- Expanded network protocol support.
- Improved packet visualization.
- Additional Cisco-inspired CLI commands.
- More automated tests.
- Structured networking labs and exercises.

---

## Current Limitations

NetLab-Simulator is an educational project and is not intended to replace Cisco Packet Tracer, GNS3, or real networking equipment.

Some networking features are simplified simulations:

- SSH and Telnet are educational simulations, not real network services.
- ARP request and reply behavior is logically simulated inside the network engine.
- VLAN trunking models VLAN-aware forwarding and does not implement full Ethernet 802.1Q frame tagging.
- The simulator does not currently implement every Cisco IOS command or networking protocol.

---

## Project Goals

The main goals of this project are:

- Making networking concepts easier to understand.
- Providing a practical environment for CCNA-related exercises.
- Learning network simulation and protocol implementation.
- Developing Python programming and software engineering skills.

---

## License

See the repository for license information.