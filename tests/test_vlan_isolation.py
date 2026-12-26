from types import SimpleNamespace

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
        return self.source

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


def make_switch(name, port_vlans):
    interfaces = {
        port: {
            "switchport_mode": "access",
            "access_vlan": vlan,
        }
        for port, vlan in port_vlans.items()
    }

    return SimpleNamespace(
        name=name,
        device_type="Switch",
        connections=[],
        cli_config=SimpleNamespace(interfaces=interfaces),
    )


def connect(a, b, port_a, port_b):
    connection = FakeConnection(a, b, port_a, port_b)
    a.connections.append(connection)
    b.connections.append(connection)


def test_same_vlan_devices_can_communicate():
    pc1 = make_pc("PC1", "192.168.1.10")
    pc2 = make_pc("PC2", "192.168.1.20")
    switch = make_switch(
        "SW1",
        {"FastEthernet0/1": 10, "FastEthernet0/2": 10},
    )

    connect(pc1, switch, "Ethernet0", "FastEthernet0/1")
    connect(pc2, switch, "Ethernet0", "FastEthernet0/2")

    path = NetworkEngine()._find_l2_target(
        pc1, "192.168.1.20"
    )

    assert path == [pc1, switch, pc2]


def test_different_vlans_are_isolated():
    pc1 = make_pc("PC1", "192.168.1.10")
    pc2 = make_pc("PC2", "192.168.1.20")
    switch = make_switch(
        "SW1",
        {"FastEthernet0/1": 10, "FastEthernet0/2": 20},
    )

    connect(pc1, switch, "Ethernet0", "FastEthernet0/1")
    connect(pc2, switch, "Ethernet0", "FastEthernet0/2")

    path = NetworkEngine()._find_l2_target(
        pc1, "192.168.1.20"
    )

    assert path is None


def test_same_vlan_works_across_two_switches():
    pc1 = make_pc("PC1", "192.168.1.10")
    pc2 = make_pc("PC2", "192.168.1.20")

    sw1 = make_switch(
        "SW1",
        {"FastEthernet0/1": 10, "GigabitEthernet0/1": 10},
    )
    sw2 = make_switch(
        "SW2",
        {"GigabitEthernet0/1": 10, "FastEthernet0/1": 10},
    )

    connect(pc1, sw1, "Ethernet0", "FastEthernet0/1")
    connect(sw1, sw2, "GigabitEthernet0/1", "GigabitEthernet0/1")
    connect(sw2, pc2, "FastEthernet0/1", "Ethernet0")

    path = NetworkEngine()._find_l2_target(
        pc1, "192.168.1.20"
    )

    assert path == [pc1, sw1, sw2, pc2]
