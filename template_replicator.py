import os
import sys
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QLineEdit, QPushButton, QFileDialog, QMessageBox
)
from PyQt5.QtCore import Qt


class DragDropLineEdit(QLineEdit):
    """Custom QLineEdit that accepts folder drag-and-drop events."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            if os.path.isdir(path):
                self.setText(path)
            else:
                QMessageBox.warning(self, "Invalid Input", "Please drop a folder, not a file.")


class TemplateReplicatorApp(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Template Structure Replicator")
        self.resize(600, 260)

        layout = QVBoxLayout()

        # --- Header ---
        header = QLabel("Recreate a template folder structure inside an existing project folder.")
        header.setWordWrap(True)
        layout.addWidget(header)
        layout.addSpacing(10)

        # --- Section 1: Template Folder Drop Zone ---
        tpl_label = QLabel("<b>1. Template Folder:</b> (Drag & drop folder or browse)")
        layout.addWidget(tpl_label)

        tpl_hbox = QHBoxLayout()
        self.template_input = DragDropLineEdit()
        self.template_input.setPlaceholderText("Drag & drop template folder here...")
        tpl_btn = QPushButton("Open Folder...")
        tpl_btn.clicked.connect(self.browse_template)
        tpl_hbox.addWidget(self.template_input)
        tpl_hbox.addWidget(tpl_btn)
        layout.addLayout(tpl_hbox)

        layout.addSpacing(15)

        # --- Section 2: Project Folder Drop Zone ---
        prj_label = QLabel("<b>2. Target Project Folder:</b> (Drag & drop folder or browse)")
        layout.addWidget(prj_label)

        prj_hbox = QHBoxLayout()
        self.project_input = DragDropLineEdit()
        self.project_input.setPlaceholderText("Drag & drop target project folder here...")
        prj_btn = QPushButton("Open Folder...")
        prj_btn.clicked.connect(self.browse_project)
        prj_hbox.addWidget(self.project_input)
        prj_hbox.addWidget(prj_btn)
        layout.addLayout(prj_hbox)

        layout.addSpacing(20)

        # --- Action Button ---
        self.run_btn = QPushButton("Recreate Folder Structure")
        self.run_btn.setStyleSheet("font-weight: bold; padding: 10px; font-size: 13px;")
        self.run_btn.clicked.connect(self.recreate_structure)
        layout.addWidget(self.run_btn)

        self.setLayout(layout)

    def browse_template(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Template Folder")
        if folder:
            self.template_input.setText(folder)

    def browse_project(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Target Project Folder")
        if folder:
            self.project_input.setText(folder)

    def recreate_structure(self):
        template_dir = self.template_input.text().strip()
        project_dir = self.project_input.text().strip()

        # Validation checks
        if not template_dir or not os.path.exists(template_dir):
            QMessageBox.critical(self, "Error", "Please select a valid template folder.")
            return

        if not project_dir or not os.path.exists(project_dir):
            QMessageBox.critical(self, "Error", "Please select a valid project folder.")
            return

        created_count = 0
        try:
            # Walk through all directories in the template path
            for root, dirs, _ in os.walk(template_dir):
                rel_path = os.path.relpath(root, template_dir)
                target_path = os.path.normpath(os.path.join(project_dir, rel_path))

                if not os.path.exists(target_path):
                    os.makedirs(target_path, exist_ok=True)
                    created_count += 1

            QMessageBox.information(
                self,
                "Success",
                f"Directory structure successfully replicated!\n\nNew directories created: {created_count}"
            )
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to replicate structure:\n{str(e)}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TemplateReplicatorApp()
    window.show()
    sys.exit(app.exec_())