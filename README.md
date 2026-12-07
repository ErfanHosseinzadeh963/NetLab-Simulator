# NetLab-Simulator

<p align="right">
  <a href="README_FA.md">نسخه فارسی</a>
</p>

<p align="center">
  <strong>A GUI-Based Network Simulator for Learning and Experimentation</strong>
</p>

---

## Overview

**NetLab-Simulator** is an educational network simulation project designed to make learning computer networking more interactive and accessible.

The project aims to provide a graphical environment where users can build network topologies, interact with network devices, and practice network configuration through a Cisco-inspired command-line interface.

It is being developed with a focus on networking education, CCNA preparation, and hands-on experimentation.

## Features

### Current Development

- Graphical network workspace.
- Visual placement of network devices.
- Support for routers, switches, and PCs.
- Device interaction through a graphical interface.
- Device-specific terminal windows.
- Cisco-inspired CLI environment.
- Python-based application architecture.
- Qt graphical interface using PySide6.

### Planned Features

- Interactive device connections and cable management.
- Extended Cisco-style CLI command support.
- Network configuration and topology persistence.
- Linux Network Namespaces integration.
- Open vSwitch integration.
- FRRouting integration.
- Network traffic visualization.
- Packet-flow animation.
- Built-in networking exercises and CCNA practice labs.

> Planned features are not necessarily available in the current version.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11 | Main programming language |
| PySide6 | Graphical user interface |
| Qt Graphics View | Network workspace |
| Poetry | Dependency management |
| pytest | Testing |
| Ruff | Code quality and linting |
| Open vSwitch | Virtual switching integration |
| Linux Network Namespaces | Network isolation |
| FRRouting | Routing functionality |

## Project Structure

```text
NetLab-Simulator/
├── assets/
│   ├── icons/
│   └── styles/
├── configs/
├── projects/
├── src/
│   ├── cli/
│   │   ├── __init__.py
│   │   ├── device_config.py
│   │   ├── cli_parser.py
│   │   └── terminal.py
│   ├── __init__.py
│   ├── main_window.py
│   ├── workspace.py
│   ├── device_panel.py
│   ├── devices.py
│   ├── connections.py
│   ├── network_engine.py
│   ├── cli.py
│   └── project_manager.py
├── tests/
├── main.py
├── pyproject.toml
├── requirements.txt
├── README.md
└── README_FA.md
```

## Installation

### Requirements

- Ubuntu or another compatible Linux distribution.
- Python 3.11.
- Poetry.
- Git.

Some networking features may require additional system packages and permissions.

### 1. Clone the Repository

```bash
git clone https://github.com/ErfanHosseinzadeh963/NetLab-Simulator.git
cd NetLab-Simulator
```

### 2. Install Poetry

If Poetry is not installed:

```bash
pipx install poetry
```

### 3. Select Python 3.11

```bash
poetry env use python3.11
```

### 4. Install Dependencies

```bash
poetry install
```

### 5. Run the Application

```bash
poetry run python main.py
```

## Usage

1. Launch NetLab-Simulator.
2. Open the network workspace.
3. Add a network device.
4. Interact with devices through the graphical interface.
5. Double-click a supported device to open its terminal.
6. Practice network configuration using the available CLI commands.

Available commands and device behavior may change as development continues.

## Project Goals

NetLab-Simulator aims to become an accessible educational platform for:

- Learning networking fundamentals.
- Practicing CCNA concepts.
- Understanding network device configuration.
- Experimenting with network topologies.
- Exploring routing and switching.
- Visualizing network operations.

## Limitations

NetLab-Simulator is an independent educational project.

Its Cisco-inspired CLI is an emulation and is **not Cisco IOS**. Command availability and device behavior may differ from real Cisco equipment.

Real Cisco operating system images are not included or distributed with this project.

## Contributing

Contributions, suggestions, bug reports, and feature requests are welcome.

To contribute:

1. Fork the repository.
2. Create a new branch.
3. Make your changes.
4. Test your changes.
5. Submit a Pull Request.

## License

This project is intended to be distributed under the **MIT License**.

See the [LICENSE](LICENSE) file for details.

## Disclaimer

NetLab-Simulator is an independent educational project and is not affiliated with, endorsed by, or sponsored by Cisco Systems, Inc.

Cisco and related trademarks belong to their respective owners.