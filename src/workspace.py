from PySide6.QtWidgets import QGraphicsView, QGraphicsScene
from PySide6.QtGui import QColor, QPen, QPainter
from PySide6.QtCore import Qt

from src.devices import DeviceItem


class Workspace(QGraphicsView):

    def __init__(self):
        super().__init__()

        # Graphics scene
        self.scene = QGraphicsScene(self)
        self.scene.setSceneRect(-1000, -600, 2000, 1200)

        self.setScene(self.scene)

        # Background
        self.setBackgroundBrush(QColor("#17212f"))

        # Graphics settings
        self.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        self.setDragMode(
            QGraphicsView.DragMode.RubberBandDrag
        )

        self.setTransformationAnchor(
            QGraphicsView.ViewportAnchor.AnchorUnderMouse
        )

        self.setViewportUpdateMode(
            QGraphicsView.ViewportUpdateMode.FullViewportUpdate
        )

        # Device counters
        self.device_counts = {
            "PC": 0,
            "Switch": 0,
            "Router": 0
        }

    # ---------------------------------
    # Draw background grid
    # ---------------------------------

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
                x,
                rect.top(),
                x,
                rect.bottom()
            )

            x += grid_size

        y = top

        while y < rect.bottom():

            painter.drawLine(
                rect.left(),
                y,
                rect.right(),
                y
            )

            y += grid_size

    # ---------------------------------
    # Add network device
    # ---------------------------------

    def add_device(self, device_type):

        if device_type not in self.device_counts:
            return

        self.device_counts[device_type] += 1

        number = self.device_counts[device_type]

        name = f"{device_type}{number}"

        device = DeviceItem(
            device_type,
            name
        )

        center = self.mapToScene(
            self.viewport().rect().center()
        )

        device.setPos(center)

        self.scene.addItem(device)

        device.setSelected(True)

        return device

    # ---------------------------------
    # Delete selected devices
    # ---------------------------------

    def delete_selected(self):

        for item in self.scene.selectedItems():

            self.scene.removeItem(item)

    # ---------------------------------
    # Clear workspace
    # ---------------------------------

    def clear_workspace(self):

        self.scene.clear()

        self.device_counts = {
            "PC": 0,
            "Switch": 0,
            "Router": 0
        }

    # ---------------------------------
    # Keyboard events
    # ---------------------------------

    def keyPressEvent(self, event):

        if event.key() == Qt.Key.Key_Delete:

            self.delete_selected()

        else:

            super().keyPressEvent(event)