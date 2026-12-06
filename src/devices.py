from PySide6.QtWidgets import QGraphicsItem
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import (
    QPainter,
    QPen,
    QBrush,
    QColor
)


class DeviceItem(QGraphicsItem):

    def __init__(self, device_type, name):
        super().__init__()

        self.device_type = device_type
        self.name = name

        # Connections attached to this device
        self.connections = []

        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )

        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def boundingRect(self):
        return QRectF(-55, -45, 110, 90)

    def paint(self, painter, option, widget=None):

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        if self.isSelected():
            painter.setPen(
                QPen(QColor("#00a8ff"), 3)
            )
        else:
            painter.setPen(
                QPen(QColor("#303846"), 2)
            )

        painter.setBrush(
            QBrush(QColor("#263445"))
        )

        if self.device_type == "PC":

            painter.drawRoundedRect(
                -35, -28, 70, 45, 5, 5
            )

            painter.drawLine(0, 17, 0, 25)
            painter.drawLine(-15, 25, 15, 25)

        elif self.device_type == "Switch":

            painter.drawRoundedRect(
                -45, -20, 90, 40, 7, 7
            )

            painter.setPen(
                QPen(QColor("#55d6a5"), 2)
            )

            for x in [-28, -10, 10, 28]:
                painter.drawLine(x - 4, 0, x + 4, 0)

        elif self.device_type == "Router":

            painter.drawEllipse(-30, -30, 60, 60)

            painter.setPen(
                QPen(QColor("#55d6a5"), 2)
            )

            painter.drawLine(-17, 0, 17, 0)
            painter.drawLine(0, -17, 0, 17)

        painter.setPen(QColor("#ffffff"))

        painter.drawText(
            QRectF(-55, 30, 110, 20),
            Qt.AlignmentFlag.AlignCenter,
            self.name
        )

    def itemChange(self, change, value):

        if (
            change
            == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged
        ):

            for connection in self.connections:
                connection.update_line()

        return super().itemChange(change, value)

    def mousePressEvent(self, event):

        self.setCursor(
            Qt.CursorShape.ClosedHandCursor
        )

        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):

        self.setCursor(
            Qt.CursorShape.OpenHandCursor
        )

        super().mouseReleaseEvent(event)