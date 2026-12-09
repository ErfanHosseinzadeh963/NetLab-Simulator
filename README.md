# NetLab-Simulator

<p align="center">
  <strong>A GUI-Based Network Simulator for Learning and Experimentation</strong>
</p>

<p align="center">
  An educational network simulator built with Python and PySide6, designed to make networking concepts easier to understand through visualization and hands-on practice.
</p>

<p align="center">
  <a href="README_FA.md">نسخه فارسی</a>
</p>

---

## Overview

**NetLab-Simulator** is an educational network simulation project designed to help students and networking enthusiasts learn computer networking in an interactive environment.

The application provides a graphical workspace where users can build network topologies, connect devices, configure network interfaces, and practice Cisco-inspired command-line operations.

The project focuses on networking fundamentals, practical experimentation, and CCNA-related learning.

## Screenshots

### Network Topology

![Network Topology](screenshots/topology-overview.png)

### Router CLI

![Router CLI](screenshots/router-cli.png)

### PC IP Configuration

![PC IP Configuration](screenshots/pc-ip-configuration.png)

### PC Desktop and Command Prompt

![PC Desktop](screenshots/pc-desktop-command-prompt.png)

---

## Features

### Graphical Network Environment

- Interactive graphical workspace.
- Visual placement of network devices.
- Support for PCs, switches, and routers.
- Visual connections between network devices.
- Device-specific windows and terminals.

### Cisco-Inspired CLI

- Cisco-style command-line interface.
- Command abbreviations and command resolution.
- User EXEC, Privileged EXEC, Global Configuration, and Interface Configuration modes.
- Device hostname configuration.
- Enable password and secret configuration.
- Interface IP address configuration.
- Interface administrative state management.
- Running and startup configuration support.
- Configuration saving and loading.

### Network Simulation

- Simulated ICMP connectivity testing.
- Network interface status management.
- CDP and LLDP neighbor discovery simulation.
- Simulated Telnet sessions.
- VTY line configuration and password authentication.

> **Note:** Network protocols and device behavior are simulated internally. The application does not run Cisco IOS and does not provide a complete production networking stack.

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
│   ├── topology-overview.png
│   ├── router-cli.png
│   ├── pc-ip-configuration.png
│   └── pc-desktop-command-prompt.png
├── src/
│   ├── cli/
│   │   ├── cli_parser.py
│   │   ├── command_resolver.py
│   │   ├── device_config.py
│   │   └── terminal.py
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

- Linux (Ubuntu recommended)
- Python 3.11 or newer
- Python version below 3.16
- Poetry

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

### 3. Run