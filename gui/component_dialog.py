from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QSpinBox, QPushButton

class AddComponentDialog(QDialog):
    def __init__(self, title="Add Custom Object", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        
        layout = QVBoxLayout(self)
        
        # Name
        h1 = QHBoxLayout()
        h1.addWidget(QLabel("Component Name:"))
        self.name_edit = QLineEdit("Custom Module")
        h1.addWidget(self.name_edit)
        layout.addLayout(h1)
        
        # Width
        h2 = QHBoxLayout()
        h2.addWidget(QLabel("Width (Holes):"))
        self.width_spin = QSpinBox()
        self.width_spin.setRange(1, 100)
        self.width_spin.setValue(4)
        h2.addWidget(self.width_spin)
        layout.addLayout(h2)
        
        # Height
        h3 = QHBoxLayout()
        h3.addWidget(QLabel("Height (Holes):"))
        self.height_spin = QSpinBox()
        self.height_spin.setRange(1, 100)
        self.height_spin.setValue(2)
        h3.addWidget(self.height_spin)
        layout.addLayout(h3)
        
        # Terminals
        h4 = QHBoxLayout()
        h4.addWidget(QLabel("Number of Terminals:"))
        self.terminals_spin = QSpinBox()
        self.terminals_spin.setRange(0, 100)
        self.terminals_spin.setValue(2)
        h4.addWidget(self.terminals_spin)
        layout.addLayout(h4)
        
        # Buttons
        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("Add")
        ok_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        
        layout.addLayout(btn_layout)
        
    def get_data(self):
        return {
            "name": self.name_edit.text(),
            "width": self.width_spin.value(),
            "height": self.height_spin.value(),
            "terminals": self.terminals_spin.value()
        }
        
    def set_data(self, data):
        self.name_edit.setText(data.get("name", "Custom Module"))
        self.width_spin.setValue(data.get("width", 4))
        self.height_spin.setValue(data.get("height", 2))
        self.terminals_spin.setValue(data.get("terminals", 2))
