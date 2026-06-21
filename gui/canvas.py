import math
from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsItem, QGraphicsRectItem, QGraphicsEllipseItem, QGraphicsTextItem
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QKeyEvent, QFont
from PySide6.QtCore import Qt, QRectF, Signal, QPointF
from gui.items import ComponentItem

class BoardCanvas(QGraphicsView):
    component_moved_signal = Signal(object, object, object) # item, old_pos, new_pos
    component_deleted_signal = Signal(object) # item
    component_rotated_signal = Signal(object, int) # item, angle_delta
    component_flipped_x_signal = Signal(object) # item
    component_flipped_y_signal = Signal(object) # item
    component_double_clicked_signal = Signal(object) # item
    component_live_moved_signal = Signal(object) # item
    component_pasted_signal = Signal(object, object) # clipboard_list, mouse_pos
    wire_modified_signal = Signal()
    def __init__(self, board_config, parent=None):
        super().__init__(parent)
        self.board_config = board_config
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        
        self.bg_items = []
        
        # Rendering configuration
        self.grid_size = 20 # pixels per grid unit
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)
        
        self._draw_grid()

    def _draw_grid(self):
        for item in self.bg_items:
            self.scene.removeItem(item)
        self.bg_items.clear()
            
        width_px = self.board_config.width_holes * self.grid_size
        height_px = self.board_config.height_holes * self.grid_size
        
        # Board background
        board_rect = QGraphicsRectItem(0, 0, width_px, height_px)
        board_rect.setBrush(QBrush(QColor("#E2C792"))) # Veroboard color
        board_rect.setPen(QPen(Qt.NoPen))
        board_rect.setZValue(-1) # push to back
        self.scene.addItem(board_rect)
        self.bg_items.append(board_rect)
        
        # Add Watermark
        watermark = QGraphicsTextItem("ANIRBAN ROY")
        watermark.setDefaultTextColor(QColor(0, 0, 0, 50)) # Subtle transparent black
        watermark.setFont(QFont("Arial", max(24, int(width_px / 10)), QFont.Bold)) # Dynamic size based on board width
        w_rect = watermark.boundingRect()
        watermark.setPos(width_px / 2 - w_rect.width() / 2, height_px / 2 - w_rect.height() / 2)
        watermark.setZValue(0.5) # Above board and holes, but below active components
        self.scene.addItem(watermark)
        self.bg_items.append(watermark)
        
        # Add labels to the outside of the board (Top and Left)
        
        # Top edge (horizontal numbering 1, 2, 3...)
        for x in range(self.board_config.width_holes):
            label = QGraphicsTextItem(str(x + 1))
            label.setDefaultTextColor(Qt.white)
            label.setFont(QFont("Arial", 8, QFont.Bold))
            rect = label.boundingRect()
            label.setPos(x * self.grid_size + (self.grid_size - rect.width()) / 2, -rect.height())
            label.setZValue(20) # Keep labels strictly on top
            self.bg_items.append(label)
            self.scene.addItem(label)
            
        # Left edge (vertical numbering 1, 2, 3...)
        for y in range(self.board_config.height_holes):
            label = QGraphicsTextItem(str(y + 1))
            label.setDefaultTextColor(Qt.white)
            label.setFont(QFont("Arial", 8, QFont.Bold))
            rect = label.boundingRect()
            label.setPos(-rect.width() - 2, y * self.grid_size + (self.grid_size - rect.height()) / 2)
            label.setZValue(20) # Keep labels strictly on top
            self.bg_items.append(label)
            self.scene.addItem(label)
        
        # Draw holes
        hole_radius = self.grid_size * 0.25
        hole_pen = QPen(QColor("#B8860B")) # Copper color ring
        hole_pen.setWidth(2)
        hole_brush = QBrush(QColor("#333333")) # Hole dark interior
        
        for x in range(self.board_config.width_holes):
            for y in range(self.board_config.height_holes):
                cx = x * self.grid_size + self.grid_size / 2
                cy = y * self.grid_size + self.grid_size / 2
                hole = QGraphicsEllipseItem(cx - hole_radius, cy - hole_radius, hole_radius * 2, hole_radius * 2)
                hole.setPen(hole_pen)
                hole.setBrush(hole_brush)
                hole.setZValue(-1)
                self.scene.addItem(hole)
                self.bg_items.append(hole)
                
        # Set scene rect with some margin
        margin = self.grid_size * 2
        self.scene.setSceneRect(-margin, -margin, width_px + margin*2, height_px + margin*2)

    def redraw_board(self):
        self._draw_grid()

    def add_component(self, component):
        item = ComponentItem(component, self.grid_size, self)
        # default position
        item.setPos(component.x * self.grid_size, component.y * self.grid_size)
        self.scene.addItem(item)
        return item
        
    def add_existing_item(self, item):
        self.scene.addItem(item)
        item.update_model_position(item.pos())
        
    def remove_component_item(self, item):
        self.scene.removeItem(item)
        
    def component_moved(self, item, old_pos, new_pos):
        self.component_moved_signal.emit(item, old_pos, new_pos)
        
    def clear_routes(self):
        # Remove all wires
        from gui.items import WireItem
        for item in self.scene.items():
            if isinstance(item, WireItem):
                self.scene.removeItem(item)

    def keyPressEvent(self, event: QKeyEvent):
        if event.modifiers() & Qt.ControlModifier and event.key() == Qt.Key_C:
            self._clipboard = []
            for item in self.scene.selectedItems():
                if isinstance(item, ComponentItem) and item.component.name != "Raspberry Pi 4":
                    self._clipboard.append({
                        'data': item.get_data(),
                        'rotation': item.component.rotation,
                        'x': item.component.x,
                        'y': item.component.y
                    })
        elif event.modifiers() & Qt.ControlModifier and event.key() == Qt.Key_V:
            if hasattr(self, '_clipboard') and self._clipboard:
                from PySide6.QtGui import QCursor
                mouse_pos = self.mapToScene(self.mapFromGlobal(QCursor.pos()))
                self.component_pasted_signal.emit(self._clipboard, mouse_pos)
                
        elif event.key() == Qt.Key_Delete or event.key() == Qt.Key_Backspace:
            for item in self.scene.selectedItems():
                if isinstance(item, ComponentItem):
                    self.component_deleted_signal.emit(item)
        elif event.key() == Qt.Key_R:
            for item in self.scene.selectedItems():
                if isinstance(item, ComponentItem):
                    # Rotate by 90 degrees
                    self.component_rotated_signal.emit(item, 90)
        elif event.key() == Qt.Key_F:
            for item in self.scene.selectedItems():
                if isinstance(item, ComponentItem):
                    if item.component.rotation in (90, 270):
                        self.component_flipped_y_signal.emit(item)
                    else:
                        self.component_flipped_x_signal.emit(item)
        elif event.key() == Qt.Key_V:
            for item in self.scene.selectedItems():
                if isinstance(item, ComponentItem):
                    if item.component.rotation in (90, 270):
                        self.component_flipped_x_signal.emit(item)
                    else:
                        self.component_flipped_y_signal.emit(item)
        super().keyPressEvent(event)
        
    def draw_route(self, path, color_str=None, net_conn=None):
        if not path or len(path) < 2:
            return
            
        from gui.items import WireItem
        wire_item = WireItem(path, color_str, net_conn, self)
        self.scene.addItem(wire_item)
            
    def wheelEvent(self, event):
        zoom_in_factor = 1.15
        zoom_out_factor = 1 / zoom_in_factor
        
        if event.angleDelta().y() > 0:
            zoom_factor = zoom_in_factor
        else:
            zoom_factor = zoom_out_factor
            
        self.scale(zoom_factor, zoom_factor)
        
    def mousePressEvent(self, event):
        if event.button() == Qt.MiddleButton:
            self.setDragMode(QGraphicsView.ScrollHandDrag)
            fake_event = event.clone()
            fake_event.setButton(Qt.LeftButton)
            super().mousePressEvent(fake_event)
        else:
            super().mousePressEvent(event)
            
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MiddleButton:
            self.setDragMode(QGraphicsView.NoDrag)
            fake_event = event.clone()
            fake_event.setButton(Qt.LeftButton)
            super().mouseReleaseEvent(fake_event)
        else:
            super().mouseReleaseEvent(event)

    def highlight_terminals(self, search_text: str):
        search_text = search_text.lower().replace(" ", "")
        for item in self.scene.items():
            from gui.items import ComponentItem
            if isinstance(item, ComponentItem):
                item.highlight_terminals(search_text)
