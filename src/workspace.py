from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QGraphicsScene, QGraphicsView, QInputDialog

from src.connections import ConnectionItem
from src.devices import DeviceItem


class Workspace(QGraphicsView):
    status_message = Signal(str)
    device_open_requested = Signal(object)

    def __init__(self):
        super().__init__()

        self.scene = QGraphicsScene(self)
        self.scene.setSceneRect(-1000, -600, 2000, 1200)

        self.setScene(self.scene)
        self.setBackgroundBrush(QColor("#17212f"))

        self.setRenderHint(QPainter.RenderHint.Antialiasing)

        self.setDragMode(
            QGraphicsView.DragMode.RubberBandDrag
        )

        self.setTransformationAnchor(
            QGraphicsView.ViewportAnchor.AnchorUnderMouse
        )

        self.setViewportUpdateMode(
            QGraphicsView.ViewportUpdateMode.FullViewportUpdate
        )

        self.device_counts = {
            "PC": 0,
            "Switch": 0,
            "Router": 0
        }

        self.cable_mode = False
        self.pending_device = None

    def drawBackground(self, painter, rect):
        super().drawBackground(painter, rect)

        grid_size = 25

        left = int(rect.left()) - (
            int(rect.left()) % grid_size
        )

        top = int(rect.top()) - (
            int(rect.top()) % grid_size
        )

        painter.setPen(
            QPen(QColor("#263445"), 0.7)
        )

        x = left

        while x < rect.right():
            painter.drawLine(
                x, rect.top(),
                x, rect.bottom()
            )
            x += grid_size

        y = top

        while y < rect.bottom():
            painter.drawLine(
                rect.left(), y,
                rect.right(), y
            )
            y += grid_size

    def add_device(self, device_type):
        if device_type not in self.device_counts:
            return

        self.device_counts[device_type] += 1

        number = self.device_counts[device_type]
        name = f"{device_type}{number}"

        device = DeviceItem(device_type, name)

        device.open_terminal_callback = (
            self.device_open_requested.emit
        )

        center = self.mapToScene(
            self.viewport().rect().center()
        )

        device.setPos(center)

        self.scene.addItem(device)
        device.setSelected(True)

        self.status_message.emit(
            f"{name} added successfully"
        )

        return device

    def set_cable_mode(self, enabled):
        self.cable_mode = enabled
        self.pending_device = None

        if enabled:
            self.setCursor(Qt.CursorShape.CrossCursor)
            self.status_message.emit(
                "Cable mode: Select the first device"
            )
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.status_message.emit("Selection mode")

    def mousePressEvent(self, event):
        if (
            self.cable_mode
            and event.button() == Qt.MouseButton.LeftButton
        ):
            clicked_item = self.itemAt(
                event.position().toPoint()
            )

            if isinstance(clicked_item, DeviceItem):
                self.handle_cable_selection(clicked_item)
            else:
                self.pending_device = None
                self.status_message.emit(
                    "Select a network device"
                )

            event.accept()
            return

        super().mousePressEvent(event)

    def get_device_ports(self, device):
        if device.device_type == "Router":
            return [
                "GigabitEthernet0/0",
                "GigabitEthernet0/1",
                "GigabitEthernet0/0/0",
                "GigabitEthernet0/0/1",
            ]

        if device.device_type == "Switch":
            return [
                *(f"FastEthernet0/{i}" for i in range(1, 9)),
                "GigabitEthernet0/1",
                "GigabitEthernet0/2",
            ]

        return ["Ethernet0"]

    def get_free_port(self, device):
        used_ports = {
            connection.port_for(device)
            for connection in device.connections
        }

        for port in self.get_device_ports(device):
            if port not in used_ports:
                return port

        return None

    def select_device_port(self, device):
        used_ports = {
            connection.port_for(device)
            for connection in device.connections
        }

        free_ports = [
            port for port in self.get_device_ports(device)
            if port not in used_ports
        ]

        if not free_ports:
            self.status_message.emit(
                f"No free interfaces on {device.name}"
            )
            return None

        port, accepted = QInputDialog.getItem(
            self,
            "Select Interface",
            f"Choose interface for {device.name}:",
            free_ports,
            0,
            False
        )

        if not accepted:
            return None

        return port

    def handle_cable_selection(self, device):
        if self.pending_device is None:
            self.pending_device = device

            self.status_message.emit(
                f"First device: {device.name}. Select second device."
            )
            return

        source = self.pending_device
        target = device

        if source is target:
            self.status_message.emit(
                "You cannot connect a device to itself"
            )
            return

        for connection in source.connections:
            if (
                connection.target is target
                or connection.source is target
            ):
                self.status_message.emit(
                    "These devices are already connected"
                )
                self.pending_device = None
                return

        source_port = self.select_device_port(source)
        if source_port is None:
            self.pending_device = None
            return

        target_port = self.select_device_port(target)
        if target_port is None:
            self.pending_device = None
            return

        connection = ConnectionItem(
            source,
            target,
            source_port,
            target_port
        )

        source.connections.append(connection)
        target.connections.append(connection)

        self.scene.addItem(connection)
        connection.update_line()

        self.pending_device = None

        self.status_message.emit(
            f"Cable connected: {source.name} <-> {target.name}"
        )

    def delete_selected(self):
        selected_items = self.scene.selectedItems()

        for item in selected_items:
            if isinstance(item, DeviceItem):
                for connection in list(item.connections):
                    connection.disconnect()
                    self.scene.removeItem(connection)

                item.connections.clear()

            elif isinstance(item, ConnectionItem):
                item.disconnect()

            self.scene.removeItem(item)

        self.status_message.emit(
            "Selected items deleted"
        )

    def clear_workspace(self):
        self.pending_device = None
        self.scene.clear()

        self.device_counts = {
            "PC": 0,
            "Switch": 0,
            "Router": 0
        }

        self.status_message.emit(
            "Workspace cleared"
        )

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Delete:
            self.delete_selected()

        elif event.key() == Qt.Key.Key_Escape:
            self.pending_device = None
            self.set_cable_mode(False)

        else:
            super().keyPressEvent(event)