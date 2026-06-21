from PySide6.QtGui import QUndoCommand

class AddComponentCommand(QUndoCommand):
    def __init__(self, canvas, component, description="Add Component"):
        super().__init__(description)
        self.canvas = canvas
        self.component = component
        self.item = None
        
    def redo(self):
        self.item = self.canvas.add_component(self.component)

    def undo(self):
        if self.item:
            self.canvas.remove_component_item(self.item)

class DeleteComponentCommand(QUndoCommand):
    def __init__(self, canvas, item, description="Delete Component"):
        super().__init__(description)
        self.canvas = canvas
        self.item = item
        self.component = item.component
        
    def redo(self):
        self.canvas.remove_component_item(self.item)
        
    def undo(self):
        self.canvas.add_existing_item(self.item)
        
class MoveComponentCommand(QUndoCommand):
    def __init__(self, item, old_pos, new_pos, description="Move Component"):
        super().__init__(description)
        self.item = item
        self.old_pos = old_pos
        self.new_pos = new_pos
        
    def redo(self):
        self.item.setPos(self.new_pos)
        self.item.update_model_position(self.new_pos)
        
    def undo(self):
        self.item.setPos(self.old_pos)
        self.item.update_model_position(self.old_pos)

class RotateComponentCommand(QUndoCommand):
    def __init__(self, item, angle_delta, description="Rotate Component"):
        super().__init__(description)
        self.item = item
        self.angle_delta = angle_delta
        
    def redo(self):
        self.item.apply_rotation(self.angle_delta)
        
    def undo(self):
        self.item.apply_rotation(-self.angle_delta)

class EditComponentCommand(QUndoCommand):
    def __init__(self, item, old_data, new_data, description="Edit Component"):
        super().__init__(description)
        self.item = item
        self.old_data = old_data
        self.new_data = new_data
        
    def redo(self):
        self.item.apply_data(self.new_data)
        
    def undo(self):
        self.item.apply_data(self.old_data)

class FlipComponentXCommand(QUndoCommand):
    def __init__(self, item, description="Flip Component Horizontally"):
        super().__init__(description)
        self.item = item
        
    def redo(self):
        self.item.component.flip_x()
        self.item._draw_terminals()
        
    def undo(self):
        self.item.component.flip_x()
        self.item._draw_terminals()

class FlipComponentYCommand(QUndoCommand):
    def __init__(self, item, description="Flip Component Vertically"):
        super().__init__(description)
        self.item = item
        
    def redo(self):
        self.item.component.flip_y()
        self.item._draw_terminals()
        
    def undo(self):
        self.item.component.flip_y()
        self.item._draw_terminals()
