from types import SimpleNamespace

from src.network_engine import NetworkEngine


class FakeConnection:
    def __init__(self, source, target, source_port, target_port):
        self.source = source
        self.target = target
        self.source_port = source_port
        self.target_port = target_port

    def neighbor_for(self, device):
        return self.target if device is self.source else self.source

    def port_for(self, device):
        if device is self.source:
            return self.source_port
        if device is self.target:
            return self.target_port
        return None


def make_pc(name, ip):
    return SimpleNamespace(
        name=name,
        device_type="PC",
        connections=[],
        network_config={
            "ip_address": ip,
            "subnet_mask": "255.255.255.0",
        },
    )


def make_switch(name):
    interfaces = {
        "FastEthernet0/1": {
            "switchport_mode": "access",
            "access_vlan": 10,
        },
        "FastEthernet0/2": {
            "switchport_mode": "access",
            "access_vlan": 20,
        },
        "GigabitEthernet0/1": {
            "switchport_mode": "trunk",
            "trunk_allowed_vlans": [10, 20],
        },
    }

    return SimpleNamespace(
        name=name,
        device_type="Switch",
        connections=[],
        cli_config=SimpleNamespace(
            interfaces=interfaces,
            vlans={1: "default", 10: "SALES", 20: "ADMIN"},
        ),
    )


def connect(a, b, port_a, port_b):
    connection = FakeConnection(a, b, port_a, port_b)
    a.connections.append(connection)
    b.connections.append(connection)


def test_trunk_carries_allowed_vlan_between_switches():
    pc1 = make_pc("PC1", "192.168.10.2")
    pc2 = make_pc("PC2", "192.168.10.3")
    sw1 = make_switch("SW1")
    sw2 = make_switch("SW2")

    connect(pc1, sw1, "Ethernet0", "FastEthernet0/1")
    connect(sw1, sw2, "GigabitEthernet0/1", "GigabitEthernet0/1")
    connect(sw2, pc2, "FastEthernet0/1", "Ethernet0")

    path = NetworkEngine()._find_l2_target(pc1, "192.168.10.3")

    assert path == [pc1, sw1, sw2, pc2]


def test_trunk_blocks_vlan_not_allowed_on_peer():
    pc1 = make_pc("PC1", "192.168.10.2")
    pc2 = make_pc("PC2", "192.168.10.3")
    sw1 = make_switch("SW1")
    sw2 = make_switch("SW2")

    sw2.cli_config.interfaces["GigabitEthernet0/1"][
        "trunk_allowed_vlans"
    ] = [20]

    connect(pc1, sw1, "Ethernet0", "FastEthernet0/1")
    connect(sw1, sw2, "GigabitEthernet0/1", "GigabitEthernet0/1")
    connect(sw2, pc2, "FastEthernet0/1", "Ethernet0")

    path = NetworkEngine()._find_l2_target(pc1, "192.168.10.3")

    assert path is None


def test_access_vlan_isolation_still_works():
    pc1 = make_pc("PC1", "192.168.10.2")
    pc2 = make_pc("PC2", "192.168.10.3")
    switch = make_switch("SW1")

    connect(pc1, switch, "Ethernet0", "FastEthernet0/1")
    connect(pc2, switch, "Ethernet0", "FastEthernet0/2")

    path = NetworkEngine()._find_l2_target(pc1, "192.168.10.3")

    assert path is None
