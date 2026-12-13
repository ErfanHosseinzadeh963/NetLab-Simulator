from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPen
from PySide6.QtWidgets import QGraphicsItem, QGraphicsLineItem, QMessageBox


class ConnectionItem(QGraphicsLineItem):

    def __init__(self, source, target, source_port=None, target_port=None):
        super().__init__()

        self.source = source
        self.target = target
        self.source_port = source_port
        self.target_port = target_port
        self.cable_type = "Ethernet (Copper)"

        self.setPen(
            QPen(
                QColor("#55d6a5"),
                3,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap
            )
        )

        self.setZValue(-1)

        self.setFlag(
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable,
            True
        )

        self.update_line()

    def port_for(self, device):
        if device is self.source:
            return self.source_port

        if device is self.target:
            return self.target_port

        return None

    def neighbor_for(self, device):
        if device is self.source:
            return self.target

        if device is self.target:
            return self.source

        return None

    def update_line(self):
        start = self.source.scenePos()
        end = self.target.scenePos()

        self.setLine(
            start.x(),
            start.y(),
            end.x(),
            end.y()
        )

    def disconnect(self):
        if self in self.source.connections:
            self.source.connections.remove(self)

        if self in self.target.connections:
            self.target.connections.remove(self)


    def mouseDoubleClickEvent(self, event):
        details = (
            f"Connection Details\\n\\n"
            f"Source Device: {self.source.name}\\n"
            f"Source Port: {self.source_port or 'Unknown'}\\n\\n"
            f"Destination Device: {self.target.name}\\n"
            f"Destination Port: {self.target_port or 'Unknown'}\\n\\n"
            f"Cable Type: {self.cable_type}\\n"
            f"Status: Connected"
        )

        QMessageBox.information(
            None,
            "Cable Information",
            details
        )

        super().mouseDoubleClickEvent(event)
