from types import SimpleNamespace

from src.cli.cli_parser import CLIParser
from src.network_engine import NetworkEngine


class FakeConnection:
    def __init__(self, source, target, source_port, target_port):
        self.source = source
        self.target = target
        self.source_port = source_port
        self.target_port = target_port

    def neighbor_for(self, device):
        if device is self.source:
            return self.target
        if device is self.target:
            return self.source
        return None

    def port_for(self, device):
        if device is self.source:
            return self.source_port
        if device is self.target:
            return self.target_port
        return None


class FakeRouter(SimpleNamespace):
    __hash__ = object.__hash__


def make_router(name, interfaces, networks):
    configured_interfaces = {}

    for interface_name, ip, mask in interfaces:
        configured_interfaces[interface_name] = {
            "ip_address": ip,
            "subnet_mask": mask,
            "enabled": True,
            "mac_address": "02:00:00:00:00:01",
        }

    return FakeRouter(
        name=name,
        device_type="Router",
        connections=[],
        cli_config=SimpleNamespace(
            interfaces=configured_interfaces,
            rip={
                "enabled": True,
                "version": 2,
                "networks": networks,
                "auto_summary": False,
            },
            static_routes=[],
        ),
    )


def connect(a, b, port_a, port_b):
    connection = FakeConnection(a, b, port_a, port_b)
    a.connections.append(connection)
    b.connections.append(connection)


def make_two_router_topology():
    r1 = make_router(
        "R1",
        [
            ("GigabitEthernet0/0", "192.168.10.1", "255.255.255.0"),
            ("GigabitEthernet0/1", "10.0.0.1", "255.255.255.252"),
        ],
        ["192.168.10.0/24", "10.0.0.0/30"],
    )

    r2 = make_router(
        "R2",
        [
            ("GigabitEthernet0/0", "10.0.0.2", "255.255.255.252"),
            ("GigabitEthernet0/1", "192.168.20.1", "255.255.255.0"),
        ],
        ["10.0.0.0/30", "192.168.20.0/24"],
    )

    connect(
        r1,
        r2,
        "GigabitEthernet0/1",
        "GigabitEthernet0/0",
    )

    return r1, r2


def test_rip_discovers_directly_connected_neighbor():
    r1, r2 = make_two_router_topology()
    engine = NetworkEngine()

    neighbors = engine._rip_neighbors(r1, {r1, r2})

    assert len(neighbors) == 1
    assert neighbors[0][0] is r2
    assert str(neighbors[0][1]) == "10.0.0.2"


def test_rip_learns_remote_lan_network():
    r1, _ = make_two_router_topology()
    engine = NetworkEngine()

    routes = engine._rip_routes(r1)

    learned = [
        route
        for route in routes
        if str(route["network"]) == "192.168.20.0/24"
    ]

    assert len(learned) == 1
    assert learned[0]["type"] == "rip"
    assert str(learned[0]["next_hop"]) == "10.0.0.2"
    assert learned[0]["metric"] == 1
    assert learned[0]["administrative_distance"] == 120


def test_rip_does_not_learn_from_disabled_neighbor():
    r1, r2 = make_two_router_topology()
    r2.cli_config.rip["enabled"] = False

    routes = NetworkEngine()._rip_routes(r1)

    assert not any(
        str(route["network"]) == "192.168.20.0/24"
        for route in routes
    )


def test_rip_does_not_discover_neighbor_on_different_subnet():
    r1, r2 = make_two_router_topology()

    r2.cli_config.interfaces["GigabitEthernet0/0"][
        "ip_address"
    ] = "10.0.1.2"

    neighbors = NetworkEngine()._rip_neighbors(r1, {r1, r2})

    assert neighbors == []



def test_show_ip_route_displays_learned_rip_route():
    r1, _ = make_two_router_topology()
    parser = CLIParser(r1.cli_config)
    parser.device = r1
    parser.network_engine = NetworkEngine()

    output = parser.show_ip_route()

    assert "Codes: C - Connected, S - Static, R - RIP" in output
    assert "R    192.168.20.0/24 [120/1] via 10.0.0.2" in output
    assert "\\n" not in output


def test_show_running_config_displays_rip_configuration():
    config = SimpleNamespace(
        hostname="R1",
        enable_secret=None,
        default_gateway=None,
        domain_name=None,
        local_users=[],
        ssh_rsa_bits=None,
        static_routes=[],
        rip={
            "enabled": True,
            "version": 2,
            "networks": ["192.168.10.0/24", "10.0.0.0/30"],
            "auto_summary": False,
        },
        interfaces={},
        console={"password": None, "login": False},
        vty={
            "password": None,
            "secret_hash": None,
            "login": False,
            "transport_input": "telnet",
        },
    )

    parser = CLIParser(config)
    output = parser.show_running_config()

    assert "router rip" in output
    assert " version 2" in output
    assert " network 192.168.10.0/24" in output
    assert " network 10.0.0.0/30" in output
    assert " no auto-summary" in output


def make_three_router_topology():
    r1 = make_router(
        "R1",
        [
            ("GigabitEthernet0/0", "192.168.10.1", "255.255.255.0"),
            ("GigabitEthernet0/1", "10.0.12.1", "255.255.255.252"),
        ],
        ["192.168.10.0/24", "10.0.12.0/30"],
    )

    r2 = make_router(
        "R2",
        [
            ("GigabitEthernet0/0", "10.0.12.2", "255.255.255.252"),
            ("GigabitEthernet0/1", "10.0.23.1", "255.255.255.252"),
            ("GigabitEthernet0/2", "192.168.20.1", "255.255.255.0"),
        ],
        [
            "10.0.12.0/30",
            "10.0.23.0/30",
            "192.168.20.0/24",
        ],
    )

    r3 = make_router(
        "R3",
        [
            ("GigabitEthernet0/0", "10.0.23.2", "255.255.255.252"),
            ("GigabitEthernet0/1", "192.168.30.1", "255.255.255.0"),
        ],
        ["10.0.23.0/30", "192.168.30.0/24"],
    )

    connect(
        r1,
        r2,
        "GigabitEthernet0/1",
        "GigabitEthernet0/0",
    )

    connect(
        r2,
        r3,
        "GigabitEthernet0/1",
        "GigabitEthernet0/0",
    )

    return r1, r2, r3


def test_rip_learns_remote_network_through_multiple_routers():
    r1, _, _ = make_three_router_topology()
    engine = NetworkEngine()

    routes = engine._rip_routes(r1)

    learned = [
        route
        for route in routes
        if str(route["network"]) == "192.168.30.0/24"
    ]

    assert len(learned) == 1
    assert learned[0]["type"] == "rip"
    assert str(learned[0]["next_hop"]) == "10.0.12.2"
    assert learned[0]["metric"] == 2
    assert learned[0]["administrative_distance"] == 120
