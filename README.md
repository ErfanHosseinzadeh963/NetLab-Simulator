# NetLab-Simulator

<p align="center">   <strong>A GUI-Based Network Simulator for Learning and Experimentation</strong> </p>

<p align="center">   An educational network simulator built with Python and PySide6, designed to make networking concepts easier to understand through visualization and hands-on practice. </p>

<p align="center">   <a href="README_FA.md">نسخه فارسی</a> |   <a href="https://github.com/ErfanHosseinzadeh963/NetLab-Simulator/releases/tag/v0.2.0">Latest Release: v0.2.0</a> </p>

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

![PC Desktop and Command Prompt](screenshots/pc-desktop-command-prompt.png)



---

## Features

### Graphical Network Environment

- Interactive graphical workspace.
- Visual placement of network devices.
- Support for PCs, switches, and routers.
- Visual connections between network devices.
- Device-specific windows and terminals.
- PC desktop and network configuration interface.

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
- Common commands such as `show`, `configure terminal`, `interface`, `write memory`, and `ping`.

### Network Simulation

- Simulated ICMP connectivity testing.
- Network interface status management.
- CDP and LLDP neighbor discovery simulation.
- Simulated Telnet sessions.
- VTY line configuration and password authentication.
- Simulated communication between connected devices.

### Security Improvements

Version 0.2.0 introduces improvements to password storage and authentication:

- PBKDF2-HMAC-SHA256 password hashing.
- Unique random salts for password hashes.
- Improved Console and VTY password authentication.
- Masked password input in Enable mode.
- Sensitive credentials and password hashes are redacted from configuration output.
- Backward compatibility with legacy password formats.

---

## Technology Stack

| Technology       | Purpose                    |
| ---------------- | -------------------------- |
| Python 3.11+     | Main programming language  |
| PySide6          | Graphical user interface   |
| Qt Graphics View | Network topology workspace |
| Poetry           | Dependency management      |
| pytest           | Automated testing          |
| Ruff             | Code quality and linting   |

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
│   └── test_passwords.py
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
5. Configure network interfaces using the CLI.
6. Review device configurations.
7. Use `ping` to test simulated network connectivity.

---

## CLI Examples

The following example demonstrates common Cisco-inspired configuration commands:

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

Available commands depend on the device type and the features currently implemented in the simulator.

---

## Testing

Run the automated tests:

```bash
poetry run python -m pytest -v
```

Run Ruff:

```bash
poetry run ruff check .
```

Check Python compilation:

```bash
poetry run python -m compileall -q src tests
```

### Version 0.2.0 Validation

| Check              | Result            |
| ------------------ | ----------------- |
| Automated tests    | 6 passed          |
| Ruff               | All checks passed |
| Python compilation | Passed            |

---

## Roadmap

Planned improvements for future releases include:

- More complete routing and switching simulation.
- DHCP implementation.
- SSH session simulation.
- Expanded network protocol support.
- Improved packet visualization.
- Additional Cisco-inspired CLI commands.
- More automated tests.
- Structured networking labs and exercises.

---

## Current Limitations

NetLab-Simulator is an educational project and is not intended to replace Cisco Packet Tracer, GNS3, or real networking equipment.

- Device behavior is simulated internally using Python.
- The application does not run actual Cisco IOS.
- Network protocols and device behavior are simplified.
- Telnet sessions are internally simulated and do not use real TCP Telnet connections.
- Not all networking protocols and commands are implemented.
- Some features are still under development.

---

## Contributing

Contributions, suggestions, and bug reports are welcome.

If you encounter an issue or have an idea for improving the project, please open an issue or submit a pull request.

[Report an Issue](https://github.com/ErfanHosseinzadeh963/NetLab-Simulator/issues)

---

## Developer

**Erfan Hosseinzadeh**

GitHub: [@ErfanHosseinzadeh963](https://github.com/ErfanHosseinzadeh963)

---

**NetLab-Simulator**

Built for learning, experimenting, and teaching networking concepts.
