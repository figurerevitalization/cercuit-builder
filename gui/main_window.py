from PySide6.QtWidgets import QMainWindow, QVBoxLayout, QHBoxLayout, QWidget, QInputDialog, QDockWidget, QTableWidget, QTableWidgetItem, QHeaderView, QFileDialog, QMessageBox, QLineEdit, QLabel, QMenu, QToolButton
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QUndoStack, QCloseEvent
from core.board import BoardConfig, Board
from core.components import RaspberryPi4, RaspberryPiZero2W, Component, Terminal
from core.netlist import Netlist, NetConnection
from gui.canvas import BoardCanvas
from engine.router import Router
from gui.commands import AddComponentCommand, DeleteComponentCommand, MoveComponentCommand, RotateComponentCommand, EditComponentCommand, FlipComponentXCommand, FlipComponentYCommand
from gui.settings_dialog import BoardSettingsDialog
from gui.component_dialog import AddComponentDialog

class MainWindow(QMainWindow):
    def _on_state_changed(self, idx):
        self.is_modified = True
        
    def _init_menus(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("File")
        
        open_action = QAction("Open...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.action_open)
        file_menu.addAction(open_action)
        
        save_action = QAction("Save", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self.action_save)
        file_menu.addAction(save_action)
        
        save_as_action = QAction("Save As...", self)
        save_as_action.setShortcut("Ctrl+Shift+S")
        save_as_action.triggered.connect(self.action_save_as)
        file_menu.addAction(save_as_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
    def __init__(self):
        super().__init__()
        self._init_menus()
        self.setWindowTitle("VeroRoute AI - Licensed to ANIRBAN ROY")
        self.resize(1200, 800)
        
        self.board_config = BoardConfig()
        self.board = Board(self.board_config)
        self.netlist = Netlist()
        self.undo_stack = QUndoStack(self)
        self.undo_stack.indexChanged.connect(self._on_state_changed)
        
        self.current_file = None
        self.is_modified = False
        
        self.canvas = BoardCanvas(self.board_config)
        self.canvas.component_moved_signal.connect(self._on_component_moved)
        self.canvas.component_deleted_signal.connect(self._on_component_deleted)
        self.canvas.component_rotated_signal.connect(self._on_component_rotated)
        self.canvas.component_flipped_x_signal.connect(self._on_component_flipped_x)
        self.canvas.component_flipped_y_signal.connect(self._on_component_flipped_y)
        self.canvas.component_double_clicked_signal.connect(self._on_component_double_clicked)
        self.canvas.scene.selectionChanged.connect(self._on_selection_changed)
        self.canvas.component_live_moved_signal.connect(self._on_live_moved)
        self.canvas.component_pasted_signal.connect(self._on_components_pasted)
        self.canvas.wire_modified_signal.connect(self._on_wire_modified)
        
        # Add Properties Dock Widget
        self._init_properties_dock()
        

        # Load state if exists, otherwise start with blank board
        if not self.load_state("autosave.json"):
            self.is_modified = False
        
        central_widget = QWidget()
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.canvas)
        
        self.setCentralWidget(central_widget)
        
        # Setup Toolbar
        toolbar = self.addToolBar("Tools")
        
        undo_action = self.undo_stack.createUndoAction(self, "Undo")
        undo_action.setShortcut("Ctrl+Z")
        toolbar.addAction(undo_action)
        
        redo_action = self.undo_stack.createRedoAction(self, "Redo")
        redo_action.setShortcut("Ctrl+Y")
        toolbar.addAction(redo_action)
        
        toolbar.addSeparator()
        
        settings_action = QAction("Board Settings", self)
        settings_action.triggered.connect(self._open_settings)
        toolbar.addAction(settings_action)
        
        toolbar.addSeparator()
        
        controller_menu = QMenu("Controller", self)
        
        add_pi4_action = QAction("Raspberry Pi 4", self)
        add_pi4_action.triggered.connect(self._add_pi)
        controller_menu.addAction(add_pi4_action)
        
        add_pizero_action = QAction("Raspberry Pi Zero 2W", self)
        add_pizero_action.triggered.connect(self._add_pi_zero)
        controller_menu.addAction(add_pizero_action)
        
        controller_button = QToolButton()
        controller_button.setText("Add Controller")
        controller_button.setMenu(controller_menu)
        controller_button.setPopupMode(QToolButton.InstantPopup)
        toolbar.addWidget(controller_button)
        
        add_led_action = QAction("Add Custom Object", self)
        add_led_action.triggered.connect(self._add_custom_object)
        toolbar.addAction(add_led_action)
        
        # Add Clear Custom Routes action
        clear_custom_action = QAction("Clear Custom Routes", self)
        clear_custom_action.triggered.connect(self._clear_all_custom_routes)
        toolbar.addAction(clear_custom_action)
        
        toolbar.addSeparator()

        test_route_action = QAction("Test Route (Auto)", self)
        test_route_action.triggered.connect(self._test_route)
        toolbar.addAction(test_route_action)

    def _open_settings(self):
        dialog = BoardSettingsDialog(self.board_config, self)
        if dialog.exec():
            w, h = dialog.get_dimensions()
            self.board_config.width_holes = w
            self.board_config.height_holes = h
            self.canvas.redraw_board()
            self.canvas.clear_routes()

    def _init_properties_dock(self):
        self.dock = QDockWidget("Wiring Properties", self)
        self.dock.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        
        # Prevent the user from accidentally closing the panel forever
        self.dock.setFeatures(QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetFloatable)
        
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Terminal", "Connects To (Pi Pin #)"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.itemChanged.connect(self._on_table_item_changed)
        
        container = QWidget()
        layout = QVBoxLayout(container)
        
        search_layout = QHBoxLayout()
        search_label = QLabel("Search Pin:")
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("e.g. GPIO 4, GND...")
        self.search_input.textChanged.connect(self._on_search_changed)
        search_layout.addWidget(search_label)
        search_layout.addWidget(self.search_input)
        
        layout.addLayout(search_layout)
        layout.addWidget(self.table)
        
        self.dock.setWidget(container)
        self.addDockWidget(Qt.RightDockWidgetArea, self.dock)
        
        self.current_selected_component = None
        
    def _on_selection_changed(self):
        items = self.canvas.scene.selectedItems()
        from gui.items import ComponentItem
        selected_comps = [item for item in items if isinstance(item, ComponentItem)]
        
        if len(selected_comps) == 1 and not isinstance(selected_comps[0].component, (RaspberryPi4, RaspberryPiZero2W)):
            self._populate_table(selected_comps[0].component)
        else:
            self.table.setRowCount(0)
            self.current_selected_component = None
            
    def _populate_table(self, component):
        self.dock.show() # Ensure it's visible when a component is clicked
        self.current_selected_component = component
        self.table.blockSignals(True)
        self.table.setRowCount(len(component.terminals))
        
        for row, term in enumerate(component.terminals):
            name_item = QTableWidgetItem(term.name)
            name_item.setFlags(name_item.flags() & ~Qt.ItemIsEditable) # Read-only
            self.table.setItem(row, 0, name_item)
            
            # Default empty connection
            conn_item = QTableWidgetItem("")
            for conn in self.netlist.connections:
                if conn.source_comp == component.name and conn.source_term == term.name:
                    conn_item.setText(conn.dest_term)
            self.table.setItem(row, 1, conn_item)
            
        self.table.blockSignals(False)
        
    def _on_search_changed(self, text):
        self.canvas.highlight_terminals(text)

    def _clear_all_custom_routes(self):
        for conn in self.netlist.connections:
            if hasattr(conn, 'custom_path'):
                conn.custom_path = None
        self._test_route()
        self.canvas.update()

    def _on_table_item_changed(self, item):
        if not self.current_selected_component or item.column() != 1:
            return
            
        row = item.row()
        terminal_name = self.current_selected_component.terminals[row].name
        target_gpio = item.text().strip()
        
        # Update netlist
        self.netlist.connections = [c for c in self.netlist.connections if not (c.source_comp == self.current_selected_component.name and c.source_term == terminal_name)]
        if target_gpio:
            from core.components import RaspberryPi4, RaspberryPiZero2W
            from gui.items import ComponentItem
            dest_name = "Raspberry Pi 4" # Default fallback
            for item in self.canvas.scene.items():
                if isinstance(item, ComponentItem) and isinstance(item.component, (RaspberryPi4, RaspberryPiZero2W)):
                    dest_name = item.component.name
                    break
                    
            self.netlist.connections.append(NetConnection(self.current_selected_component.name, terminal_name, dest_name, target_gpio))
            
        # Trigger auto-routing
        self._test_route()
        
    def _on_live_moved(self, item):
        # We disabled live rerouting because it's too computationally expensive
        # Routing occurs on drop via _on_component_moved
        pass
        
    def _on_component_moved(self, item, old_pos, new_pos):
        self.canvas.clear_routes()
        cmd = MoveComponentCommand(item, old_pos, new_pos)
        self.undo_stack.push(cmd)
        self._test_route()
        
    def _on_component_deleted(self, item):
        self.canvas.clear_routes()
        cmd = DeleteComponentCommand(self.canvas, item)
        self.undo_stack.push(cmd)
        self._test_route()
        
    def _on_component_rotated(self, item, angle_delta):
        cmd = RotateComponentCommand(item, angle_delta)
        self.undo_stack.push(cmd)
        self._test_route()
        
    def _on_component_flipped_x(self, item):
        cmd = FlipComponentXCommand(item)
        self.undo_stack.push(cmd)
        self._test_route()
        
    def _on_component_flipped_y(self, item):
        cmd = FlipComponentYCommand(item)
        self.undo_stack.push(cmd)
        self._test_route()
        
    def _on_component_double_clicked(self, item):
        # Allow editing custom objects (not Raspberry Pi for now)
        if isinstance(item.component, (RaspberryPi4, RaspberryPiZero2W)):
            return
            
        dialog = AddComponentDialog("Edit Custom Object", self)
        old_data = item.get_data()
        dialog.set_data(old_data)
        
        if dialog.exec():
            new_data = dialog.get_data()
            if old_data != new_data:
                self.canvas.clear_routes()
                cmd = EditComponentCommand(item, old_data, new_data)
                self.undo_stack.push(cmd)
                self._test_route()
                
    def _on_components_pasted(self, clipboard_list, mouse_pos):
        if not clipboard_list: return
        self.undo_stack.beginMacro("Paste Components")
        
        min_x = min(c['x'] for c in clipboard_list)
        max_x = max(c['x'] for c in clipboard_list)
        min_y = min(c['y'] for c in clipboard_list)
        max_y = max(c['y'] for c in clipboard_list)
        center_x = (min_x + max_x) // 2
        center_y = (min_y + max_y) // 2
        
        x_grid_mouse = int(mouse_pos.x() / self.canvas.grid_size)
        y_grid_mouse = int(mouse_pos.y() / self.canvas.grid_size)
        
        from core.components import Component, Terminal
        import re
        
        # Gather all existing names to ensure uniqueness
        from gui.items import ComponentItem
        existing_names = set()
        for item in self.canvas.scene.items():
            if isinstance(item, ComponentItem):
                existing_names.add(item.component.name)
                
        def get_next_name(base_name):
            match = re.match(r"^(.*?)\s*(\d+)$", base_name)
            if match:
                prefix = match.group(1).strip()
            else:
                prefix = base_name.strip()
                
            counter = 2
            while True:
                new_name = f"{prefix}{counter}"
                if new_name not in existing_names:
                    existing_names.add(new_name)
                    return new_name
                counter += 1
        
        for clip in clipboard_list:
            data = clip['data']
            new_name = get_next_name(data['name'])
            comp = Component(new_name, data['width'], data['height'])
            
            num_terminals = data["terminals"]
            terminal_count = 0
            for x in range(comp.width):
                for y in range(comp.height):
                    if terminal_count < num_terminals:
                        t_name = str(terminal_count + 1)
                        comp.add_terminal(Terminal(t_name, x, y))
                        terminal_count += 1
                        
            comp.rotation = clip['rotation']
            new_x = x_grid_mouse + (clip['x'] - center_x)
            new_y = y_grid_mouse + (clip['y'] - center_y)
            comp.set_position(new_x, new_y)
            
            cmd = AddComponentCommand(self.canvas, comp)
            self.undo_stack.push(cmd)
            
        self.undo_stack.endMacro()
        self._test_route()
        
    def _do_save_to_file(self, filepath):
        import json
        components_data = []
        from gui.items import ComponentItem
        from core.components import RaspberryPi4
        for item in self.canvas.scene.items():
            if isinstance(item, ComponentItem):
                comp = item.component
                comp_type = "Custom"
                if isinstance(comp, RaspberryPi4): comp_type = "RaspberryPi4"
                elif isinstance(comp, RaspberryPiZero2W): comp_type = "RaspberryPiZero2W"
                components_data.append({
                    "type": comp_type,
                    "name": comp.name,
                    "width": comp.width,
                    "height": comp.height,
                    "x": comp.x,
                    "y": comp.y,
                    "rotation": comp.rotation,
                    "terminals": len(comp.terminals),
                    "is_flipped_x": getattr(comp, 'is_flipped_x', False),
                    "is_flipped_y": getattr(comp, 'is_flipped_y', False)
                })
                
        connections_data = []
        for conn in self.netlist.connections:
            connections_data.append({
                "source_comp": conn.source_comp,
                "source_term": conn.source_term,
                "dest_comp": conn.dest_comp,
                "dest_term": conn.dest_term,
                "custom_path": conn.custom_path
            })
            
        state = {
            "board": {
                "width_holes": self.canvas.board_config.width_holes,
                "height_holes": self.canvas.board_config.height_holes
            },
            "components": components_data,
            "connections": connections_data
        }
        with open(filepath, "w") as f:
            json.dump(state, f, indent=4)
            
    def save_state(self, filepath):
        self._do_save_to_file(filepath)
        self.current_file = filepath
        self.is_modified = False
            
    def load_state(self, filepath):
        import os, json
        if not os.path.exists(filepath):
            return False
            
        try:
            with open(filepath, "r") as f:
                state = json.load(f)
                
            from core.components import Component, Terminal, RaspberryPi4, RaspberryPiZero2W
            
            # Load board config if available
            if "board" in state:
                self.canvas.board_config.width_holes = state["board"].get("width_holes", 30)
                self.canvas.board_config.height_holes = state["board"].get("height_holes", 20)
            
            # Clear scene
            self.canvas.scene.clear()
            self.canvas.bg_items.clear()
            self.canvas.redraw_board()
            
            # Load components
            for cdata in state.get("components", []):
                if cdata["type"] == "RaspberryPi4":
                    comp = RaspberryPi4()
                elif cdata["type"] == "RaspberryPiZero2W":
                    comp = RaspberryPiZero2W()
                else:
                    comp = Component(cdata["name"], cdata["width"], cdata["height"])
                    num_terminals = cdata["terminals"]
                    terminal_count = 0
                    for x in range(comp.width):
                        for y in range(comp.height):
                            if terminal_count < num_terminals:
                                t_name = str(terminal_count + 1)
                                comp.add_terminal(Terminal(t_name, x, y))
                                terminal_count += 1
                                
                comp.set_position(cdata["x"], cdata["y"])
                comp.rotation = cdata["rotation"]
                if cdata.get("is_flipped_x"):
                    comp.flip_x()
                if cdata.get("is_flipped_y"):
                    comp.flip_y()
                item = self.canvas.add_component(comp)
                item.setRotation(comp.rotation)
                
            # Load connections
            from core.netlist import NetConnection
            self.netlist.connections.clear()
            for cdata in state.get("connections", []):
                # Ensure custom_path handles tuples correctly if parsed from JSON lists
                c_path = cdata.get("custom_path")
                if c_path:
                    c_path = [(p[0], p[1]) for p in c_path]
                self.netlist.connections.append(NetConnection(
                    cdata["source_comp"], cdata["source_term"],
                    cdata["dest_comp"], cdata["dest_term"],
                    c_path
                ))
                
            self._test_route()
            self.current_file = filepath
            self.undo_stack.clear()
            self.is_modified = False
            return True
        except Exception as e:
            print(f"Error loading {filepath}: {e}")
            return False
            
    def showEvent(self, event):
        super().showEvent(event)
        # Fit the entire scene in the view on startup
        rect = self.canvas.scene.itemsBoundingRect()
        # Add a little padding to the rect so the labels aren't strictly at the edge
        padding = self.canvas.grid_size * 2
        rect.adjust(-padding, -padding, padding, padding)
        self.canvas.fitInView(rect, Qt.KeepAspectRatio)
            
    def action_open(self):
        if self._check_unsaved():
            filepath, _ = QFileDialog.getOpenFileName(self, "Open Project", "", "JSON Files (*.json);;All Files (*)")
            if filepath:
                self.load_state(filepath)
                
    def action_save(self):
        if self.current_file and self.current_file != "autosave.json":
            self.save_state(self.current_file)
            return True
        else:
            return self.action_save_as()
            
    def action_save_as(self):
        filepath, _ = QFileDialog.getSaveFileName(self, "Save Project", "", "JSON Files (*.json);;All Files (*)")
        if filepath:
            self.save_state(filepath)
            return True
        return False
        
    def _check_unsaved(self):
        if self.is_modified:
            ret = QMessageBox.warning(self, "Unsaved Changes", 
                                      "You have unsaved changes. Do you want to save them?",
                                      QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
            if ret == QMessageBox.Save:
                return self.action_save()
            elif ret == QMessageBox.Cancel:
                return False
        return True
            
    def closeEvent(self, event: QCloseEvent):
        try:
            self._do_save_to_file("autosave.json")
        except:
            pass
            
        if self._check_unsaved():
            event.accept()
        else:
            event.ignore()
        
    def _add_pi(self):
        pi = RaspberryPi4()
        pi.set_position(5, 5)
        cmd = AddComponentCommand(self.canvas, pi, "Add Raspberry Pi 4")
        self.undo_stack.push(cmd)
        
    def _add_pi_zero(self):
        pi = RaspberryPiZero2W()
        pi.set_position(5, 5)
        cmd = AddComponentCommand(self.canvas, pi, "Add Pi Zero 2W")
        self.undo_stack.push(cmd)
        
    def _add_custom_object(self):
        dialog = AddComponentDialog("Add Custom Object", self)
        if dialog.exec():
            data = dialog.get_data()
            name = data["name"]
            w = data["width"]
            h = data["height"]
            num_terminals = data["terminals"]
            
            comp = Component(name, w, h)
            
            # Simple stagger to prevent perfectly overlapping items
            offset = (len(self.canvas.scene.items()) % 10) * 2
            comp.set_position(10 + offset, 10 + offset) # staggered drop location
            
            # Auto-place terminals
            terminal_count = 0
            for x in range(w):
                for y in range(h):
                    if terminal_count < num_terminals:
                        t_name = str(terminal_count + 1)
                        comp.add_terminal(Terminal(t_name, x, y))
                        terminal_count += 1
                        
            cmd = AddComponentCommand(self.canvas, comp, f"Add {name}")
            self.undo_stack.push(cmd)
            
    def _test_route(self):
        # Gather components from scene
        from gui.items import ComponentItem
        from engine.router import Router
        components = []
        for item in self.canvas.scene.items():
            if isinstance(item, ComponentItem):
                components.append(item.component)
                
        self.board.components = components
        router = Router(self.board)
        
        # Add component terminals as hard obstacles, so we NEVER route over pins unless it is the target destination!
        for comp in components:
            for term in comp.terminals:
                pos = comp.get_absolute_terminal_pos(term.name)
                if pos:
                    router.add_obstacle(pos[0], pos[1])
                
        self.canvas.clear_routes()
        
        # Route all connections using wire-to-wire tapping for shared destinations
        from collections import defaultdict
        dest_groups = defaultdict(list)
        for conn in self.netlist.connections:
            dest_key = (conn.dest_comp, conn.dest_term)
            dest_groups[dest_key].append(conn)
            
        # Global Shortest-Path First Routing Algorithm with PathFinder Negotiation
        net_colors = {}
        for (dest_comp_name, dest_term_name), conns in dest_groups.items():
            dest_comp = next((c for c in components if c.name == dest_comp_name), None)
            if not dest_comp: continue
            dest_key = (dest_comp_name, dest_term_name)
            
            full_dest_term_name = dest_comp.get_matching_terminal_name(dest_term_name) or dest_term_name
            dest_term_lower = full_dest_term_name.lower()
            if "gnd" in dest_term_lower or "ground" in dest_term_lower:
                net_colors[dest_key] = "black"
            elif "5v" in dest_term_lower or "3.3v" in dest_term_lower or "3v3" in dest_term_lower or "power" in dest_term_lower or "vcc" in dest_term_lower:
                net_colors[dest_key] = "red"
            else:
                net_colors[dest_key] = "purple"
                
        max_iterations = 20
        
        for iteration in range(max_iterations):
            self.canvas.clear_routes()
            present_cost = {}
            cell_occupancy = {}
            
            net_targets = {}
            unrouted = []
            
            for (dest_comp_name, dest_term_name), conns in dest_groups.items():
                dest_comp = next((c for c in components if c.name == dest_comp_name), None)
                if not dest_comp: continue
                dest_key = (dest_comp_name, dest_term_name)
                net_targets[dest_key] = set()
                
                full_dest_term_name = dest_comp.get_matching_terminal_name(dest_term_name) or dest_term_name
                dest_term_lower = full_dest_term_name.lower()
                
                # If target is GND, add ALL ground pins on that component to the target set
                # PathFinder A* will naturally route to the mathematically closest/cheapest one!
                if "gnd" in dest_term_lower or "ground" in dest_term_lower:
                    for term in dest_comp.terminals:
                        if "gnd" in term.name.lower() or "ground" in term.name.lower():
                            pos = dest_comp.get_absolute_terminal_pos(term.name)
                            if pos:
                                net_targets[dest_key].add(pos)
                else:
                    end_pos = dest_comp.get_absolute_terminal_pos(dest_term_name)
                    if end_pos:
                        net_targets[dest_key].add(end_pos)
                        
                if not net_targets[dest_key]: continue
                
                # Mark destination terminals as occupied by this net
                for pos in net_targets[dest_key]:
                    if pos not in cell_occupancy:
                        cell_occupancy[pos] = set()
                    cell_occupancy[pos].add(dest_key)
                
                for conn in conns:
                    source_comp = next((c for c in components if c.name == conn.source_comp), None)
                    if source_comp:
                        start_pos = source_comp.get_absolute_terminal_pos(conn.source_term)
                        if start_pos and start_pos not in net_targets[dest_key]:
                            if hasattr(conn, 'custom_path') and conn.custom_path:
                                # Pre-render user's custom layout
                                self.canvas.draw_route(conn.custom_path, net_colors[dest_key], conn)
                                
                                # Expand the path points to fill out the line between corners
                                expanded_pts = set()
                                for i in range(len(conn.custom_path) - 1):
                                    x1, y1 = conn.custom_path[i]
                                    x2, y2 = conn.custom_path[i+1]
                                    dx = abs(x2 - x1)
                                    dy = abs(y2 - y1)
                                    sx = 1 if x1 < x2 else -1
                                    sy = 1 if y1 < y2 else -1
                                    err = dx - dy
                                    while True:
                                        expanded_pts.add((x1, y1))
                                        if x1 == x2 and y1 == y2:
                                            break
                                        e2 = 2 * err
                                        if e2 > -dy:
                                            err -= dy
                                            x1 += sx
                                        if e2 < dx:
                                            err += dx
                                            y1 += sy
                                            
                                for pt in expanded_pts:
                                    net_targets[dest_key].add(pt)
                                    if pt not in cell_occupancy:
                                        cell_occupancy[pt] = set()
                                    cell_occupancy[pt].add(dest_key)
                                    router.add_obstacle(pt[0], pt[1])
                            else:
                                if not any(u[0] == start_pos and u[1] == dest_key for u in unrouted):
                                    unrouted.append((start_pos, dest_key, conn))
                                
            # Route globally by selecting the mathematically shortest available connection across ALL nets
            while unrouted:
                best_dist = float('inf')
                best_source = None
                
                for source_pos, dest_key, conn in unrouted:
                    for target_pt in net_targets[dest_key]:
                        dist = abs(source_pos[0] - target_pt[0]) + abs(source_pos[1] - target_pt[1])
                        if dist < best_dist:
                            best_dist = dist
                            best_source = (source_pos, dest_key, conn)
                            
                if not best_source: break
                unrouted.remove(best_source)
                
                start_pos, dest_key, conn = best_source
                
                route = router.route_net(start_pos, net_targets[dest_key], present_cost)
                if route:
                    self.canvas.draw_route(route, net_colors[dest_key], conn)
                    for pt in route:
                        net_targets[dest_key].add(pt)
                        if pt not in cell_occupancy:
                            cell_occupancy[pt] = set()
                        cell_occupancy[pt].add(dest_key)
                        # Present cost rises for everyone else if this cell is shared
                        present_cost[pt] = len(cell_occupancy[pt]) - 1
                else:
                    print(f"Iter {iteration+1}: Failed to route from {start_pos} to net {dest_key}")
            
            # Check for congestion
            congested_cells = 0
            for pt, nets in cell_occupancy.items():
                if len(nets) > 1:
                    # Ignore overlaps occurring at hard obstacles (like components overlapping)
                    if pt not in router.obstacles:
                        congested_cells += 1
                        if pt not in router.history_cost:
                            router.history_cost[pt] = 0.0
                        router.history_cost[pt] += 1.5 # Increase penalty for next iteration
                        
            if congested_cells == 0:
                print(f"Routing mathematically converged with 0 short circuits in {iteration + 1} iteration(s)!")
                break
            else:
                print(f"Iteration {iteration + 1}: {congested_cells} short-circuited cells detected. Negotiating new paths...")

        # Update visual styles for short circuits
        from gui.items import WireItem
        for item in self.canvas.scene.items():
            if isinstance(item, WireItem):
                is_short_circuited = False
                for pt in getattr(item, 'full_path_coords', item.path_coords):
                    if len(cell_occupancy.get(pt, set())) > 1:
                        # Ignore overlaps that occur on component terminals (hard obstacles)
                        # because multiple connections to the same pin might technically share the cell
                        if pt not in router.obstacles:
                            is_short_circuited = True
                            break
                
                if hasattr(item, 'set_short_circuited'):
                    item.set_short_circuited(is_short_circuited)

    def _on_wire_modified(self):
        self._test_route()
