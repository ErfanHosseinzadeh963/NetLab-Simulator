from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QPainter, QPen
from PySide6.QtWidgets import QGraphicsItem


class DeviceItem(QGraphicsItem):
    def __init__(self, device_type, name):
        super().__init__()

        self.device_type = device_type
        self.name = name
        self.connections = []
        import secrets
        self.mac_address = '02:' + ':'.join(
            f'{secrets.randbelow(256):02x}' for _ in range(5)
        )
        self.arp_cache = {}


        self.open_terminal_callback = None

        # Network configuration
        self.network_config = {
            "mode": "Static",
            "ip_address": "",
            "subnet_mask": "",
            "gateway": "",
            "dns": "",
        }

        self.ip_address = ""
        self.subnet_mask = ""
        self.default_gateway = ""
        self.dns_server = ""

        # Packet simulation state
        self.last_received_packet = None
        self.last_forwarded_packet = None
        self.received_packets = 0
        self.sent_packets = 0

        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )

        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def boundingRect(self):
        return QRectF(-55, -45, 110, 90)

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        if self.isSelected():
            painter.setPen(QPen(QColor("#00a8ff"), 3))
        else:
            painter.setPen(QPen(QColor("#303846"), 2))

        painter.setBrush(QBrush(QColor("#263445")))

        if self.device_type == "PC":
            painter.drawRoundedRect(-35, -28, 70, 45, 5, 5)
            painter.drawLine(0, 17, 0, 25)
            painter.drawLine(-15, 25, 15, 25)

        elif self.device_type == "Switch":
            painter.drawRoundedRect(-45, -20, 90, 40, 7, 7)
            painter.setPen(QPen(QColor("#55d6a5"), 2))

            for x in [-28, -10, 10, 28]:
                painter.drawLine(x - 4, 0, x + 4, 0)

        elif self.device_type == "Router":
            painter.drawEllipse(-30, -30, 60, 60)
            painter.setPen(QPen(QColor("#55d6a5"), 2))
            painter.drawLine(-17, 0, 17, 0)
            painter.drawLine(0, -17, 0, 17)

        painter.setPen(QColor("#ffffff"))
        painter.drawText(
            QRectF(-55, 30, 110, 20),
            Qt.AlignmentFlag.AlignCenter,
            self.name
        )

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            for connection in self.connections:
                connection.update_line()

        return super().itemChange(change, value)

    def mousePressEvent(self, event):
        self.setCursor(Qt.CursorShape.ClosedHandCursor)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if self.open_terminal_callback:
            self.open_terminal_callback(self)

        super().mouseDoubleClickEvent(event)

    def receive_packet(self, packet):
        """
        Receive and process a simulated network packet.
        Supports ICMP Echo Request and Echo Reply.
        """

        if not isinstance(packet, dict):
            return None

        self.last_received_packet = packet
        self.received_packets += 1

        if packet.get("protocol") != "ICMP":
            return None

        packet_type = packet.get("type")

        if packet_type == "echo-request":

            if self.device_type != "PC":
                return None

            own_ip = (
                self.network_config.get("ip_address")
                or self.ip_address
            )

            if not own_ip:
                return None

            if own_ip != packet.get("destination_ip"):
                return None

            reply = {
                "protocol": "ICMP",
                "type": "echo-reply",
                "source_ip": own_ip,
                "destination_ip": packet.get("source_ip"),
                "sequence": packet.get("sequence"),
                "payload": packet.get("payload"),
            }

            self.sent_packets += 1

            return reply

        if packet_type == "echo-reply":

            if self.device_type != "PC":
                return None

            own_ip = (
                self.network_config.get("ip_address")
                or self.ip_address
            )

            return own_ip == packet.get("destination_ip")

        return None
