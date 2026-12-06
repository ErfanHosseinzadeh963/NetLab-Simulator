from PySide6.QtWidgets import QGraphicsLineItem, QGraphicsItem
from PySide6.QtGui import QPen, QColor
from PySide6.QtCore import Qt


class ConnectionItem(QGraphicsLineItem):

    def __init__(self, source, target):
        super().__init__()

        self.source = source
        self.target = target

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

    def update_line(self):
        """Update cable position when devices move."""

        start = self.source.scenePos()
        end = self.target.scenePos()

        self.setLine(
            start.x(),
            start.y(),
            end.x(),
            end.y()
        )

    def disconnect(self):
        """Remove connection references from devices."""

        if self in self.source.connections:
            self.source.connections.remove(self)

        if self in self.target.connections:
            self.target.connections.remove(self)