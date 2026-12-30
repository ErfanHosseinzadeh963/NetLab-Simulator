from collections import deque
from ipaddress import IPv4Address, IPv4Interface, IPv4Network


class NetworkEngine:
    MAX_HOPS = 16

    def _get_ip_configs(self, device):
        configs = []

        if device.device_type == "PC":
            network = getattr(device, "network_config", {})
            ip = network.get("ip_address") or getattr(
                device, "ip_address", None
            )
            mask = network.get("subnet_mask") or getattr(
                device, "subnet_mask", None
            )

            if ip and mask:
                try:
                    configs.append(IPv4Interface(f"{ip}/{mask}"))
                except ValueError:
                    pass

            return configs

        cli = getattr(device, "cli_config", None)
        if not cli:
            return configs

        for data in cli.interfaces.values():
            ip = data.get("ip_address")
            mask = data.get("subnet_mask")

            if not ip or not mask or not data.get("enabled"):
                continue

            try:
                configs.append(IPv4Interface(f"{ip}/{mask}"))
            except ValueError:
                continue

        return configs

    def _get_gateway(self, device):
        if device.device_type == "PC":
            return getattr(device, "network_config", {}).get("gateway")

        cli = getattr(device, "cli_config", None)
        return cli.default_gateway if cli else None

    def _get_mac_for_ip(self, device, ip):
        ip = IPv4Address(ip)

        if device.device_type == "PC":
            configs = self._get_ip_configs(device)
            if any(interface.ip == ip for interface in configs):
                mac = getattr(device, "mac_address", None)
                if mac:
                    return mac.lower()

        cli = getattr(device, "cli_config", None)
        if cli:
            for data in cli.interfaces.values():
                if data.get("ip_address") == str(ip):
                    mac = data.get("mac_address")
                    if mac:
                        return mac.lower()

        raise ValueError(
            f"No MAC address found for {device.name} ({ip})."
        )

    def _resolve_arp(self, sender, target_ip, egress_interface=None):
        target_ip = IPv4Address(target_ip)

        cache = getattr(sender, "arp_cache", None)
        if cache is None:
            sender.arp_cache = {}
            cache = sender.arp_cache

        cache_key = str(target_ip)
        if cache_key in cache:
            return cache[cache_key]

        path = self._find_l2_target(
            sender,
            target_ip,
            egress_interface,
        )
        if not path:
            raise ValueError(
                f"ARP failed: {target_ip} is unreachable from {sender.name}."
            )

        target = path[-1]
        target_mac = self._get_mac_for_ip(target, target_ip)

        source_interface = None
        cli = getattr(sender, "cli_config", None)

        if egress_interface and cli:
            data = cli.interfaces.get(egress_interface, {})
            ip = data.get("ip_address")
            mask = data.get("subnet_mask")
            if ip and mask:
                source_interface = IPv4Interface(f"{ip}/{mask}")

        if source_interface is None:
            source_interface = next(
                (
                    interface
                    for interface in self._get_ip_configs(sender)
                    if target_ip in interface.network
                ),
                None,
            )

        if source_interface is None:
            raise ValueError(
                f"No source interface for ARP on {sender.name}."
            )

        source_mac = self._get_mac_for_ip(
            sender,
            source_interface.ip,
        )

        request = {
            "protocol": "ARP",
            "type": "request",
            "sender_ip": str(source_interface.ip),
            "sender_mac": source_mac,
            "target_ip": str(target_ip),
        }

        sender.last_arp_packet = request
        sender.arp_requests_sent = getattr(
            sender, "arp_requests_sent", 0
        ) + 1

        target.arp_cache = getattr(target, "arp_cache", {})
        target.arp_cache[str(source_interface.ip)] = source_mac

        reply = {
            "protocol": "ARP",
            "type": "reply",
            "sender_ip": str(target_ip),
            "sender_mac": target_mac,
            "target_ip": str(source_interface.ip),
            "target_mac": source_mac,
        }

        target.last_arp_packet = reply
        target.arp_replies_sent = getattr(
            target, "arp_replies_sent", 0
        ) + 1

        cache[cache_key] = target_mac
        return target_mac

    def _perform_arp_for_path(
        self, path, destination_ip, source_interface
    ):
        destination_ip = IPv4Address(destination_ip)

        for device in path[:-1]:
            if device.device_type == "PC":
                if destination_ip in source_interface.network:
                    target_ip = destination_ip
                else:
                    gateway = self._get_gateway(device)
                    if not gateway:
                        raise ValueError(
                            "Default gateway is not configured."
                        )
                    target_ip = IPv4Address(gateway)

                self._resolve_arp(device, target_ip)
                continue

            if device.device_type != "Router":
                continue

            route = self._best_route(device, destination_ip)
            if route is None:
                raise ValueError(
                    f"No route to {destination_ip} on {device.name}."
                )

            if route["type"] == "connected":
                target_ip = destination_ip
            else:
                target_ip = IPv4Address(route["next_hop"])

            interface_name = None
            cli = getattr(device, "cli_config", None)

            if cli:
                for name, data in cli.interfaces.items():
                    if (
                        data.get("ip_address")
                        == str(route["interface"].ip)
                    ):
                        interface_name = name
                        break

            self._resolve_arp(
                device,
                target_ip,
                interface_name,
            )

    @staticmethod
    def _neighbor(connection, device):
        return connection.neighbor_for(device)

    @staticmethod
    def _get_port_vlans(device, port):
        """Return VLANs permitted on a switch port."""
        if device.device_type != "Switch":
            return None

        cli = getattr(device, "cli_config", None)
        interfaces = getattr(cli, "interfaces", {}) if cli else {}
        data = interfaces.get(port, {}) if port else {}

        mode = data.get("switchport_mode", "access")

        if mode == "access":
            try:
                vlan_id = int(data.get("access_vlan", 1))
            except (TypeError, ValueError):
                return set()

            if not 1 <= vlan_id <= 4094:
                return set()

            return {vlan_id}

        if mode == "trunk":
            allowed = data.get("trunk_allowed_vlans", [])

            if not allowed:
                vlans = getattr(cli, "vlans", {1: "default"})
                return {
                    int(vlan_id)
                    for vlan_id in vlans
                    if 1 <= int(vlan_id) <= 4094
                }

            try:
                return {
                    int(vlan_id)
                    for vlan_id in allowed
                    if 1 <= int(vlan_id) <= 4094
                }
            except (TypeError, ValueError):
                return set()

        return set()

    def _find_l2_target(self, start, target_ip, egress_interface=None):
        """Find a Layer 2 path while enforcing access and trunk VLANs."""
        target_ip = IPv4Address(target_ip)
        queue = deque([(start, [start], None)])
        visited = {(id(start), None)}

        while queue:
            current, path, vlan_context = queue.popleft()

            for connection in current.connections:
                if current is start and egress_interface:
                    port = connection.port_for(current)
                    if port and port != egress_interface:
                        continue

                neighbor = self._neighbor(connection, current)

                if neighbor.device_type not in ("PC", "Switch", "Router"):
                    continue

                possible_vlans = None

                if current.device_type == "Switch":
                    current_port = connection.port_for(current)
                    possible_vlans = self._get_port_vlans(
                        current, current_port
                    )

                    if vlan_context is not None:
                        possible_vlans = (
                            possible_vlans & {vlan_context}
                        )

                    if not possible_vlans:
                        continue

                if neighbor.device_type == "Switch":
                    neighbor_port = connection.port_for(neighbor)
                    neighbor_vlans = self._get_port_vlans(
                        neighbor, neighbor_port
                    )

                    if possible_vlans is not None:
                        candidate_vlans = (
                            possible_vlans & neighbor_vlans
                        )
                    else:
                        candidate_vlans = neighbor_vlans

                    if vlan_context is not None:
                        candidate_vlans &= {vlan_context}

                    for vlan_id in sorted(candidate_vlans):
                        state = (id(neighbor), vlan_id)

                        if state in visited:
                            continue

                        visited.add(state)
                        queue.append((
                            neighbor,
                            path + [neighbor],
                            vlan_id,
                        ))

                    continue

                if (
                    current.device_type == "Switch"
                    and vlan_context is not None
                    and possible_vlans is not None
                    and vlan_context not in possible_vlans
                ):
                    continue

                new_path = path + [neighbor]

                for interface in self._get_ip_configs(neighbor):
                    if interface.ip == target_ip:
                        return new_path

        return None

    def _find_device(self, source, destination_ip):
        """Locate a configured IP in the physical topology."""
        queue = deque([source])
        visited = {source}

        while queue:
            current = queue.popleft()

            if current is not source:
                for interface in self._get_ip_configs(current):
                    if interface.ip == destination_ip:
                        return current

            for connection in current.connections:
                neighbor = self._neighbor(connection, current)

                if neighbor in visited:
                    continue

                if neighbor.device_type not in ("PC", "Switch", "Router"):
                    continue

                visited.add(neighbor)
                queue.append(neighbor)

        return None

    def _connected_route(self, router, destination_ip):
        for interface in self._get_ip_configs(router):
            if destination_ip in interface.network:
                return {
                    "type": "connected",
                    "network": interface.network,
                    "interface": interface,
                    "next_hop": None,
                }

        return None

    def _topology_devices(self, start):
        """Return all devices reachable through physical connections."""
        queue = deque([start])
        visited = {start}
        devices = []

        while queue:
            current = queue.popleft()
            devices.append(current)

            for connection in current.connections:
                neighbor = self._neighbor(connection, current)

                if neighbor in visited:
                    continue

                if neighbor.device_type not in ("PC", "Switch", "Router"):
                    continue

                visited.add(neighbor)
                queue.append(neighbor)

        return devices

    def _rip_enabled(self, router):
        cli = getattr(router, "cli_config", None)
        rip = getattr(cli, "rip", {}) if cli else {}
        return bool(rip.get("enabled"))

    def _rip_advertised_networks(self, router):
        """Return connected networks enabled for RIP advertisement."""
        cli = getattr(router, "cli_config", None)
        rip = getattr(cli, "rip", {}) if cli else {}

        if not rip.get("enabled"):
            return []

        configured = []

        for item in rip.get("networks", []):
            try:
                configured.append(IPv4Network(item, strict=False))
            except (ValueError, TypeError):
                continue

        advertised = []

        for interface in self._get_ip_configs(router):
            if any(interface.ip in network for network in configured):
                advertised.append(interface.network)

        return list(dict.fromkeys(advertised))

    def _rip_neighbors(self, router, routers):
        """Find directly connected RIP routers and their next-hop addresses."""
        neighbors = []

        for connection in router.connections:
            neighbor = self._neighbor(connection, router)

            if neighbor not in routers or not self._rip_enabled(neighbor):
                continue

            port = connection.port_for(router)
            cli = getattr(router, "cli_config", None)
            interface_name = port if cli and port in cli.interfaces else None

            for local_interface in self._get_ip_configs(router):
                if interface_name and cli.interfaces[interface_name].get(
                    "ip_address"
                ) != str(local_interface.ip):
                    continue

                for remote_interface in self._get_ip_configs(neighbor):
                    if remote_interface.ip not in local_interface.network:
                        continue

                    path = self._find_l2_target(
                        router,
                        remote_interface.ip,
                        interface_name,
                    )

                    if path and path[-1] is neighbor:
                        neighbors.append((
                            neighbor,
                            remote_interface.ip,
                            local_interface,
                        ))
                        break

        return neighbors

    def _rip_routes(self, router):
        """Calculate RIP routes using shortest-path propagation."""
        if not self._rip_enabled(router):
            return []

        routers = {
            device
            for device in self._topology_devices(router)
            if device.device_type == "Router"
            and self._rip_enabled(device)
        }

        if router not in routers:
            return []

        # Each state contains router, metric, first next hop and egress.
        queue = deque([(router, 0, None, None)])
        best = {router: 0}
        routes = []

        while queue:
            current, metric, first_hop, first_egress = queue.popleft()

            for network in self._rip_advertised_networks(current):
                if current is router:
                    continue

                if metric <= 15:
                    routes.append({
                        "type": "rip",
                        "network": network,
                        "interface": first_egress,
                        "next_hop": first_hop,
                        "metric": metric,
                        "administrative_distance": 120,
                    })

            for neighbor, neighbor_ip, local_interface in (
                self._rip_neighbors(current, routers)
            ):
                new_metric = metric + 1

                if new_metric > 15:
                    continue

                if new_metric >= best.get(neighbor, 16):
                    continue

                best[neighbor] = new_metric

                queue.append((
                    neighbor,
                    new_metric,
                    neighbor_ip if current is router else first_hop,
                    local_interface if current is router else first_egress,
                ))

        return routes

    def _best_route(self, router, destination_ip):
        """Return the best matching connected, static or RIP route."""
        candidates = []

        for interface in self._get_ip_configs(router):
            if destination_ip in interface.network:
                candidates.append({
                    "type": "connected",
                    "network": interface.network,
                    "interface": interface,
                    "next_hop": None,
                    "administrative_distance": 0,
                    "metric": 0,
                })

        cli = getattr(router, "cli_config", None)

        if cli:
            for route in cli.static_routes:
                try:
                    network = IPv4Network(
                        f"{route['network']}/{route['mask']}",
                        strict=False,
                    )
                    next_hop = IPv4Address(route["next_hop"])
                except (ValueError, KeyError, TypeError):
                    continue

                if destination_ip not in network:
                    continue

                egress = next(
                    (
                        interface
                        for interface in self._get_ip_configs(router)
                        if next_hop in interface.network
                    ),
                    None,
                )

                if egress is None:
                    continue

                candidates.append({
                    "type": "static",
                    "network": network,
                    "interface": egress,
                    "next_hop": next_hop,
                    "administrative_distance": 1,
                    "metric": 0,
                })

        for route in self._rip_routes(router):
            if destination_ip in route["network"]:
                candidates.append(route)

        if not candidates:
            return None

        return min(
            candidates,
            key=lambda item: (
                -item["network"].prefixlen,
                item["administrative_distance"],
                item["metric"],
            ),
        )

    def _route_from_router(self, router, destination_ip, visited):
        if router in visited:
            raise ValueError("Routing loop detected.")

        if len(visited) >= self.MAX_HOPS:
            raise ValueError("Maximum routing hop count exceeded.")

        visited = set(visited)
        visited.add(router)

        # A router can be the destination through one of its own interfaces.
        if any(
            interface.ip == destination_ip
            for interface in self._get_ip_configs(router)
        ):
            return [router]

        route = self._best_route(router, destination_ip)

        if route is None:
            raise ValueError(
                f"No route to {destination_ip} on {router.name}."
            )

        interface_name = None

        cli = getattr(router, "cli_config", None)
        if cli:
            for name, data in cli.interfaces.items():
                if (
                    data.get("ip_address") == str(route["interface"].ip)
                    and data.get("subnet_mask")
                ):
                    interface_name = name
                    break

        if route["type"] == "connected":
            path = self._find_l2_target(
                router,
                destination_ip,
                interface_name,
            )

            if path is None:
                raise ValueError(
                    f"Destination {destination_ip} is not reachable "
                    f"on {router.name}'s connected network."
                )

            return path

        next_hop = route["next_hop"]
        path = self._find_l2_target(
            router,
            next_hop,
            interface_name,
        )

        if not path:
            raise ValueError(
                f"Next-hop {next_hop} is not reachable from {router.name}."
            )

        next_router = path[-1]

        if next_router.device_type != "Router":
            raise ValueError(
                f"Next-hop {next_hop} is not a router."
            )

        remaining = self._route_from_router(
            next_router,
            destination_ip,
            visited,
        )

        return path + remaining[1:]

    def _build_path(self, source, destination_ip, source_interface):
        if destination_ip in source_interface.network:
            path = self._find_l2_target(source, destination_ip)
            if path is None:
                raise ValueError("No direct network path to destination.")
            return path

        if source.device_type == "Router":
            return self._route_from_router(
                source,
                destination_ip,
                set(),
            )

        gateway = self._get_gateway(source)

        if not gateway:
            raise ValueError("Default gateway is not configured.")

        try:
            gateway_ip = IPv4Address(gateway)
        except ValueError:
            raise ValueError("Invalid default gateway.")

        if gateway_ip not in source_interface.network:
            raise ValueError("Default gateway is outside the source subnet.")

        first_hop = self._find_l2_target(source, gateway_ip)

        if not first_hop:
            raise ValueError("Default gateway is not reachable.")

        router = first_hop[-1]

        if router.device_type != "Router":
            raise ValueError("Default gateway does not belong to a router.")

        router_interface = next(
            (
                interface
                for interface in self._get_ip_configs(router)
                if interface.ip == gateway_ip
            ),
            None,
        )

        if router_interface is None:
            raise ValueError("Gateway interface is not active.")

        remaining = self._route_from_router(
            router,
            destination_ip,
            set(),
        )

        return first_hop + remaining[1:]

    def ping(self, source, destination_ip, count=4):
        try:
            destination_ip = IPv4Address(destination_ip)
        except ValueError:
            raise ValueError("Invalid destination IPv4 address.")

        if count < 1:
            raise ValueError("Ping count must be at least 1.")

        source_interfaces = self._get_ip_configs(source)

        if not source_interfaces:
            raise ValueError("Source device has no active IP interface.")

        for interface in source_interfaces:
            if interface.ip == destination_ip:
                return {
                    "destination": str(destination_ip),
                    "results": [
                        {"success": True, "time_ms": 0.01}
                        for _ in range(count)
                    ],
                }

        destination = self._find_device(source, destination_ip)

        if destination is None:
            raise ValueError("Destination host is unreachable.")

        destination_interface = next(
            (
                interface
                for interface in self._get_ip_configs(destination)
                if interface.ip == destination_ip
            ),
            None,
        )

        if destination_interface is None:
            raise ValueError("Destination has no active IP interface.")

        source_interface = next(
            (
                interface
                for interface in source_interfaces
                if destination_ip in interface.network
            ),
            None,
        )

        if source_interface is None:
            gateway = self._get_gateway(source)

            if source.device_type != "Router":
                if not gateway:
                    raise ValueError("Default gateway is not configured.")

                try:
                    gateway_ip = IPv4Address(gateway)
                except ValueError:
                    raise ValueError("Invalid default gateway.")

                source_interface = next(
                    (
                        interface
                        for interface in source_interfaces
                        if gateway_ip in interface.network
                    ),
                    None,
                )

                if source_interface is None:
                    raise ValueError(
                        "No source interface can reach the default gateway."
                    )
            else:
                source_interface = source_interfaces[0]

        path = self._build_path(
            source,
            destination_ip,
            source_interface,
        )

        self._perform_arp_for_path(
            path,
            destination_ip,
            source_interface,
        )

        results = []

        for sequence in range(1, count + 1):
            packet = {
                "protocol": "ICMP",
                "type": "echo-request",
                "source_ip": str(source_interface.ip),
                "destination_ip": str(destination_ip),
                "sequence": sequence,
            }

            destination.last_received_packet = packet
            destination.received_packets += 1

            for hop in path[1:-1]:
                hop.last_forwarded_packet = packet

            reply = {
                "protocol": "ICMP",
                "type": "echo-reply",
                "source_ip": str(destination_ip),
                "destination_ip": str(source_interface.ip),
                "sequence": sequence,
            }

            source.last_received_packet = reply
            source.received_packets += 1

            results.append({
                "success": True,
                "time_ms": 1.0,
            })

        return {
            "destination": str(destination_ip),
            "results": results,
        }
