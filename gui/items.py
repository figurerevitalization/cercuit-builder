from PySide6.QtWidgets import QGraphicsRectItem, QGraphicsItem, QGraphicsTextItem, QGraphicsEllipseItem, QGraphicsDropShadowEffect, QStyle
from PySide6.QtGui import QPen, QBrush, QColor, QFont
from PySide6.QtCore import Qt, QRectF, QPointF

class ComponentItem(QGraphicsRectItem):
    def __init__(self, component, grid_size, canvas, parent=None):
        # Calculate width and height in pixels
        width_px = component.width * grid_size
        height_px = component.height * grid_size
        super().__init__(0, 0, width_px, height_px, parent)
        
        self.component = component
        self.grid_size = grid_size
        self.canvas = canvas
        self._drag_start_pos = None
        
        self.setFlag(QGraphicsItem.ItemIsMovable)
        self.setFlag(QGraphicsItem.ItemIsSelectable)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges)
        
        # Set transform origin to top-left (0, 0) so visual rotation matches the underlying math model perfectly.
        self.setTransformOriginPoint(0, 0)
        
        # Ensure component appears above wires
        self.setZValue(10)
        
        # Styling - Make the body completely transparent as requested by user
        self.setBrush(QBrush(QColor(0, 0, 0, 0))) # Transparent
        self.setPen(QPen(Qt.NoPen)) # No border
        
        # Label
        self.label = QGraphicsTextItem(self.component.name, self)
        self.label.setDefaultTextColor(Qt.white)
        self.label.setFont(QFont("Arial", 10, QFont.Bold))
        self.label.setPos(5, 5)
        self.label.setZValue(20) # Keep strictly on top
        self.label.setFlag(QGraphicsItem.ItemIgnoresTransformations)
        
        effect = QGraphicsDropShadowEffect()
        effect.setBlurRadius(2)
        effect.setColor(Qt.black)
        effect.setOffset(1, 1)
        self.label.setGraphicsEffect(effect)
        
        if self.component.name == "Raspberry Pi 4":
            self.label.hide()
        
        self.terminal_items = []
        self.terminal_ellipses = {} # Mapping of term.name -> QGraphicsEllipseItem
        self._draw_terminals()
        
    def paint(self, painter, option, widget):
        # Suppress the massive dashed selection border that Qt draws by default
        option.state &= ~QStyle.State_Selected
        super().paint(painter, option, widget)
        
    def _draw_terminals(self):
        # Clear existing
        for t_item in self.terminal_items:
            self.scene().removeItem(t_item)
        self.terminal_items.clear()
        self.terminal_ellipses.clear()
        
        term_radius = self.grid_size * 0.3
        import math
        rad_fwd = math.radians(self.component.rotation)
        rad_inv = math.radians(-self.component.rotation)
        
        for term in self.component.terminals:
            # Calculate grid-snapped relative coordinates
            rx = int(round(term.rel_x * math.cos(rad_fwd) - term.rel_y * math.sin(rad_fwd)))
            ry = int(round(term.rel_x * math.sin(rad_fwd) + term.rel_y * math.cos(rad_fwd)))
            
            # Inverse rotate the grid-snapped offset back into local visual coordinates
            local_x = rx * math.cos(rad_inv) - ry * math.sin(rad_inv)
            local_y = rx * math.sin(rad_inv) + ry * math.cos(rad_inv)
            
            # Convert to local pixel coordinates
            tx = local_x * self.grid_size + self.grid_size / 2
            ty = local_y * self.grid_size + self.grid_size / 2
            
            term_item = QGraphicsEllipseItem(tx - term_radius, ty - term_radius, term_radius * 2, term_radius * 2, self)
            term_item.setBrush(QBrush(QColor("gold")))
            term_item.setPen(QPen(Qt.black, 1))
            self.terminal_items.append(term_item)
            self.terminal_ellipses[term.name] = term_item
            
            # Smart Silkscreen Labeling
            t_label = QGraphicsTextItem(term.name, self)
            t_label.setDefaultTextColor(Qt.white)
            t_label.setFont(QFont("Arial", 6, QFont.Bold))
            t_label.setZValue(20) # Keep strictly on top
            t_label.setTextInteractionFlags(Qt.NoTextInteraction)
            
            t_effect = QGraphicsDropShadowEffect()
            t_effect.setBlurRadius(2)
            t_effect.setColor(Qt.black)
            t_effect.setOffset(1, 1)
            t_label.setGraphicsEffect(t_effect)
            
            # Determine if we should point UP or DOWN to avoid overlaps
            has_above = any(t.rel_x == term.rel_x and t.rel_y < term.rel_y for t in self.component.terminals)
            has_below = any(t.rel_x == term.rel_x and t.rel_y > term.rel_y for t in self.component.terminals)
            
            points_up = True
            if has_above and not has_below:
                points_up = False
            elif has_below and not has_above:
                points_up = True
            else:
                points_up = (term.rel_y < self.component.height / 2)
                
            rect = t_label.boundingRect()
            
            if points_up:
                t_label.setRotation(-90)
                # Position it so it starts above the pin and flows UP
                t_label.setPos(tx - rect.height() / 2, ty - term_radius - 2)
            else:
                t_label.setRotation(90)
                # Position it so it starts below the pin and flows DOWN
                t_label.setPos(tx + rect.height() / 2, ty + term_radius + 2)
                
            self.terminal_items.append(t_label) # keep track to remove later

    def highlight_terminals(self, search_text: str):
        for term in self.component.terminals:
            ellipse = self.terminal_ellipses.get(term.name)
            if ellipse:
                normalized_name = term.name.lower().replace(" ", "")
                if search_text and search_text in normalized_name:
                    ellipse.setBrush(QBrush(QColor("cyan")))
                    ellipse.setPen(QPen(Qt.red, 2))
                else:
                    ellipse.setBrush(QBrush(QColor("gold")))
                    ellipse.setPen(QPen(Qt.black, 1))

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.canvas.component_double_clicked_signal.emit(self)
        super().mouseDoubleClickEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_start_pos = self.pos()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        if event.button() == Qt.LeftButton and self._drag_start_pos is not None:
            new_pos = self.pos()
            if self._drag_start_pos != new_pos:
                self.canvas.component_moved(self, self._drag_start_pos, new_pos)
            self._drag_start_pos = None

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionChange and self.scene():
            new_pos = value
            x_grid = round(new_pos.x() / self.grid_size)
            y_grid = round(new_pos.y() / self.grid_size)
            
            new_snapped_pos = QPointF(x_grid * self.grid_size, y_grid * self.grid_size)
            
            if self.pos() != new_snapped_pos:
                self.component.set_position(int(x_grid), int(y_grid))
                if hasattr(self, 'canvas') and self.canvas:
                    self.canvas.component_live_moved_signal.emit(self)
            
            return super().itemChange(change, new_snapped_pos)
        return super().itemChange(change, value)
        
    def shape(self):
        from PySide6.QtGui import QPainterPath
        path = QPainterPath()
        
        # Only the terminal ellipses are selectable
        for t_item in self.terminal_ellipses.values():
            path.addEllipse(t_item.rect())
            
        return path
        
    def update_model_position(self, pos: QPointF):
        # Update underlying component model
        x = pos.x()
        y = pos.y()
        self.component.set_position(int(x / self.grid_size), int(y / self.grid_size))

    def apply_rotation(self, angle_delta):
        # Ensure model rotation stays between 0-359
        self.component.rotation = (self.component.rotation + angle_delta) % 360
        # Visually rotate item
        self.setRotation(self.component.rotation)

    def get_data(self):
        return {
            "name": self.component.name,
            "width": self.component.width,
            "height": self.component.height,
            "terminals": len(self.component.terminals),
            "is_flipped_x": getattr(self.component, 'is_flipped_x', False),
            "is_flipped_y": getattr(self.component, 'is_flipped_y', False)
        }

    def apply_data(self, data):
        self.prepareGeometryChange()
        
        self.component.name = data["name"]
        self.component.width = data["width"]
        self.component.height = data["height"]
        
        # Re-build terminals layout
        self.component.terminals.clear()
        num_terminals = data["terminals"]
        terminal_count = 0
        from core.components import Terminal
        for x in range(self.component.width):
            for y in range(self.component.height):
                if terminal_count < num_terminals:
                    t_name = str(terminal_count + 1)
                    self.component.add_terminal(Terminal(t_name, x, y))
                    terminal_count += 1
                    
        if data.get("is_flipped_x", False):
            self.component.flip_x()
        if data.get("is_flipped_y", False):
            self.component.flip_y()
            
        # Update Visuals
        width_px = self.component.width * self.grid_size
        height_px = self.component.height * self.grid_size
        self.setRect(0, 0, width_px, height_px)
        self.setTransformOriginPoint(0, 0)
        self.label.setPlainText(self.component.name)
        self._draw_terminals()


from PySide6.QtWidgets import QGraphicsPathItem
from PySide6.QtGui import QPainterPath

class WireNodeItem(QGraphicsEllipseItem):
    def __init__(self, radius, wire_item, index, parent=None):
        super().__init__(-radius, -radius, radius * 2, radius * 2, parent)
        self.wire_item = wire_item
        self.index = index
        
        self.setFlag(QGraphicsItem.ItemIsMovable)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges)
        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.PointingHandCursor)
        
        self.setBrush(QBrush(QColor("yellow")))
        self.setPen(QPen(QColor("black")))
        self.setZValue(25) # Above text labels (which are 20)
        
        self.hide()
        
    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionChange and self.scene():
            gs = self.wire_item.canvas.grid_size
            
            # Snap to grid centers
            gx = round((value.x() - gs/2) / gs)
            gy = round((value.y() - gs/2) / gs)
            
            # Clamp to board
            gx = max(0, min(self.wire_item.canvas.board_config.width_holes - 1, gx))
            gy = max(0, min(self.wire_item.canvas.board_config.height_holes - 1, gy))
            
            snapped_x = gx * gs + gs/2
            snapped_y = gy * gs + gs/2
            
            self.wire_item.update_node_position(self.index, gx, gy)
            return QPointF(snapped_x, snapped_y)
            
        return super().itemChange(change, value)
        
    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self.wire_item.remove_node(self.index)
        else:
            super().mousePressEvent(event)
            
    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        if hasattr(self.wire_item.canvas, 'wire_modified_signal'):
            self.wire_item.canvas.wire_modified_signal.emit()

class WireItem(QGraphicsPathItem):
    def __init__(self, path_coords, color_str, net_conn, canvas, parent=None):
        super().__init__(parent)
        self.full_path_coords = list(path_coords)
        self.path_coords = list(path_coords)
        self.net_conn = net_conn
        self.canvas = canvas
        self.color_str = color_str
        self.setZValue(1)
        self.setAcceptHoverEvents(True)
        self.setFlag(QGraphicsItem.ItemSendsScenePositionChanges)
        
        # Compress collinear points
        compressed = []
        if path_coords and len(path_coords) > 2:
            compressed.append(path_coords[0])
            for i in range(1, len(path_coords)-1):
                p0 = path_coords[i-1]
                p1 = path_coords[i]
                p2 = path_coords[i+1]
                dx1 = p1[0] - p0[0]
                dy1 = p1[1] - p0[1]
                dx2 = p2[0] - p1[0]
                dy2 = p2[1] - p1[1]
                if not (dx1 * dy2 == dx2 * dy1 and (dx1*dx2 >= 0) and (dy1*dy2 >= 0)):
                    compressed.append(p1)
            compressed.append(path_coords[-1])
            self.path_coords = compressed
        else:
            self.path_coords = list(path_coords)
            
        self.pen = QPen(QColor(color_str) if color_str else QColor(0, 150, 255))
        self.pen.setWidth(4)
        self.pen.setCapStyle(Qt.RoundCap)
        self.pen.setJoinStyle(Qt.RoundJoin)
        self.setPen(self.pen)
        
        self.is_short_circuited = False
        
        self.nodes = []
        self._rebuild_nodes()
        self._update_path()
        
    def set_short_circuited(self, state: bool):
        self.is_short_circuited = state
        if state:
            self.pen.setCapStyle(Qt.FlatCap)
            self.pen.setStyle(Qt.DashLine)
        else:
            self.pen.setCapStyle(Qt.RoundCap)
            self.pen.setStyle(Qt.SolidLine)
        self.setPen(self.pen)
        self.update()
        
    def hoverEnterEvent(self, event):
        self.setZValue(30) # Bring the entire wire and its nodes to the top!
        self.pen.setWidth(6)
        self.setPen(self.pen)
        for node in self.nodes: node.show()
        super().hoverEnterEvent(event)
        
    def hoverLeaveEvent(self, event):
        self.setZValue(1) # Send back below components
        self.pen.setWidth(4)
        self.setPen(self.pen)
        for node in self.nodes: node.hide()
        super().hoverLeaveEvent(event)
        
    def mouseDoubleClickEvent(self, event):
        pos = event.pos()
        gs = self.canvas.grid_size
        gx = round((pos.x() - gs/2) / gs)
        gy = round((pos.y() - gs/2) / gs)
        
        best_idx = 1
        for i in range(1, len(self.path_coords)):
            p1 = self.path_coords[i-1]
            p2 = self.path_coords[i]
            min_x, max_x = min(p1[0], p2[0]), max(p1[0], p2[0])
            min_y, max_y = min(p1[1], p2[1]), max(p1[1], p2[1])
            if min_x <= gx <= max_x and min_y <= gy <= max_y:
                best_idx = i
                break
                
        self.path_coords.insert(best_idx, (gx, gy))
        self.net_conn.custom_path = list(self.path_coords)
        self._rebuild_nodes()
        self._update_path()
        if hasattr(self.canvas, 'wire_modified_signal'):
            self.canvas.wire_modified_signal.emit()
        
    def update_node_position(self, index, gx, gy):
        if self.path_coords[index] != (gx, gy):
            self.path_coords[index] = (gx, gy)
            self.net_conn.custom_path = list(self.path_coords)
            self._update_path()
        
    def remove_node(self, index):
        if len(self.path_coords) > 2:
            self.path_coords.pop(index)
            if len(self.path_coords) == 2:
                self.net_conn.custom_path = None
            else:
                self.net_conn.custom_path = list(self.path_coords)
            self._rebuild_nodes()
            self._update_path()
            if hasattr(self.canvas, 'wire_modified_signal'):
                self.canvas.wire_modified_signal.emit()
                
    def itemChange(self, change, value):
        return super().itemChange(change, value)
            
    def remove_all_nodes(self):
        for node in self.nodes:
            if node.scene():
                node.scene().removeItem(node)
        self.nodes.clear()
            
    def _rebuild_nodes(self):
        self.remove_all_nodes()
        
        radius = self.canvas.grid_size * 0.3
        for i, (gx, gy) in enumerate(self.path_coords):
            node = WireNodeItem(radius, self, i)
            node.setParentItem(self) # Make it a child again
            node.setPos(gx * self.canvas.grid_size + self.canvas.grid_size/2, gy * self.canvas.grid_size + self.canvas.grid_size/2)
            
            # Disable movement for the first and last nodes
            if i == 0 or i == len(self.path_coords) - 1:
                node.setFlag(QGraphicsItem.ItemIsMovable, False)
                node.setFlag(QGraphicsItem.ItemSendsGeometryChanges, False)
                node.setCursor(Qt.ArrowCursor)
                
            self.nodes.append(node)
            
    def _update_path(self):
        path = QPainterPath()
        gs = self.canvas.grid_size
        for i, (gx, gy) in enumerate(self.path_coords):
            px = gx * gs + gs/2
            py = gy * gs + gs/2
            if i == 0:
                path.moveTo(px, py)
            else:
                path.lineTo(px, py)
        self.setPath(path)

