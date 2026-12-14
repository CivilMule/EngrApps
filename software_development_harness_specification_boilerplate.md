# Software Development Harness Specification

This document serves as the master specification and ruleset for the desktop AI client's software development harness, governing all generated civil engineering applications.

---

## 1. UI/UX & PySide6 Application Shell

Every generated desktop application must inherit from a standardized **PySide6** base window enforcing consistent branding, layout, and interaction patterns.

| Requirement | Implementation Standard |
| :--- | :--- |
| **Design Philosophy** | **Simple and utilitarian.** Prioritize functional clarity, direct access to engineering controls, and minimal visual clutter over decorative UI elements. |
| **Framework** | `PySide6` (Qt 6) exclusively. |
| **Brand Colors** | Loaded from a central `theme_config.json` (primary, secondary, accent, surface, and semantic status colors) and applied via Qt Style Sheets (QSS). |
| **Light / Dark Mode** | Automatically synced to the host OS/client display settings via `QGuiApplication.styleHints().colorScheme()`, with live reactivity on system theme changes. |
| **Startup & Maximized Geometry** | Configured to occupy the **right 70% of the computer screen horizontally** and 100% of the available vertical height (without overlapping the OS taskbar), calculated via `QGuiApplication.primaryScreen().availableGeometry()` (i.e., `x = width * 0.30`, `w = width * 0.70`). |
| **Lower-Left Control** | A small, circular green button (`QPushButton`, fixed size e.g. `16x16px`, `border-radius: 8px`) anchored to the bottom-left of the status bar. Clicking it opens the **Session Output Dialog** (logs, agent traces, calculation console). |
| **Lower-Right Control** | A read-only version indicator (e.g., `v1.0.3`) anchored to the bottom-right of the status bar. Auto-updates whenever the user saves or commits changes. |
| **Drag-and-Drop** | Enabled across all applicable inputs (CAD/DXF files, CSV load tables, JSON sessions, material libraries, and graphical canvas elements). |
| **Graphical & Readable I/O** | Prioritize visual representations (free-body diagrams, shear/moment plots, cross-sections, interactive schematics) using `QGraphicsView` or embedded `matplotlib`/`pyqtgraph`. Inputs and outputs must be grouped cleanly with clear units and human-readable labels. |
| **Smooth Calculus Plotting** | When graphing analyses derived from step functions modeled by calculus equations (e.g., integrating shear/load step functions to generate **moment diagrams**), plots must be rendered as **smooth, continuous curves** using high-resolution evaluation rather than coarse or jagged piecewise segments. |
| **Stress Heat Maps** | Where applicable (e.g., cross-section stress distributions, beam/plate stress contours, bearing pressure zones), stress outputs must be visually rendered as **heat maps** with clear colorbars and labeled peak values. |
| **Analysis vs. Design Mode** | When an application supports **Design Mode** in addition to **Analysis Mode**, the user must have the ability to manipulate **every variable** involved in the design—even if their chosen input is **not the most conservative**. The UI must not lock out non-conservative overrides; instead, it should evaluate the user's inputs transparently and flag any code limit violations. |

---

## 2. Agent Governance, MCP & Collaboration

The harness enforces strict operational rules on the desktop AI client before and during execution:

- **Pre-Build Python Library Discovery:** Before building an application, the client **must** search the web for existing Python libraries that facilitate the engineering build (e.g., structural analysis, section properties, geotechnical, or CAD parsing libraries) rather than reinventing complex solvers from scratch.
- **Automatic MCP Association:** On startup, the harness automatically discovers and binds to the desktop AI client's configured Model Context Protocol (MCP) servers.
- **Tool-First Mandate:** Before attempting any calculation, code lookup, or engineering answer from internal weights, the agent **must** enumerate and query all available MCP and local tools.
- **Zero Silent Assumptions (Strict Elicitation):** If required design parameters, boundary conditions, load cases, or code editions are missing, the agent must halt execution and prompt the user for the exact values. It is prohibited from silently assuming defaults.
- **Synchronous Human-AI Collaboration:** The UI and agent share a live state. Users can adjust inputs, approve intermediate engineering steps, or override parameters in real time while the agent recalculates and updates outputs synchronously.
- **Proactive Extension Suggestions:** If the client identifies practical ways the user could extend the functionality of the application (e.g., additional limit states, export formats, batch processing, or code checks), it may offer those suggestions to the user.

---

## 3. Civil Engineering Calculation & PDF Reporting Engine

Every application must include a built-in reporting module capable of exporting a publication-grade **PDF Engineering Calculation Package**.

- **Step-by-Step Transparency:** Every intermediate calculation performed by the app must be logged and rendered sequentially—no "black box" jumps from input to final result.
- **LaTeX Equations & Code References:** All formulas must be rendered in proper LaTeX mathematical notation (e.g., via `WeasyPrint` + `KaTeX`/`MathJax` or `LaTeX`/`ReportLab` pipeline) with explicit citations to governing standards (e.g., *ACI 318-19 §22.2.2*, *AISC 360-22 Eq. F2-1*, *ASCE 7-22*, *AASHTO LRFD*).
  - **Typography & Color:** All rendered LaTeX equations must use a **consistent font size** throughout the entire document and be rendered strictly in **black (`#000000`)**.
  - **Multi-Line Wrapping:** Long equations must wrap cleanly across **multiple lines** as necessary rather than shrinking to fit or overflowing page margins.
- **Report Spacing & Readability:** The report layout must enforce clear **blank space (vertical whitespace)** between every line of calculation and between each section to prevent cramped formatting.
- **Junior-Engineer Narrative:** Alongside the math, the report must generate a clear, plain-English narrative explaining *why* each check is performed, how the load path or failure mode behaves, and how the design decisions were reached—written so a junior engineer can follow and learn from the workflow.
- **Inputs & Assumptions Register:** Dedicated front-matter sections listing every user-supplied input (with units) and every explicitly approved engineering assumption.

---

## 4. Session Persistence, Versioning & Archiving

All project data and application builds follow a deterministic lifecycle inside the application and project directories.

- **JSON Session Export:** Users can export the complete state of any project session (inputs, assumptions, tool calls, calculation trees, and results) as a human-readable `.json` file directly into the active project folder.
- **Automated Revision Logging:** Every modification to the application appends a timestamped entry to `revisions.log` inside the application folder, recording the version bump, author/agent, and summary of changes.
- **Rolling 3-Version Archive:** Before overwriting the active application on an update, the harness copies the current build into an `archive/` directory. A retention hook automatically prunes older backups so that **the previous three versions** are always preserved.

### Recommended Folder Structure

```text
/my-civil-app/
├── app/
│   ├── main.py                  # PySide6 entry point (right-70% geometry, theme sync)
│   ├── theme_config.json        # Brand colors + Light/Dark palette tokens
│   ├── mcp_bridge.py            # Auto-association & tool-first discovery 
│   ├── ui/
│   │   ├── main_window.py       # Status bar (green output btn + version label)
│   │   ├── output_dialog.py     # Session output & live agent log viewer
│   │   └── drag_drop_widgets.py # Reusable DnD, heat maps & smooth plot canvases
│   └── reporting/
│       └── pdf_exporter.py      # Consistent black LaTeX renderer + junior-engineer narrative
├── archive/                     # Auto-pruned to keep only the last 3 versions
│   ├── v1.0.2/
│   ├── v1.0.1/
│   └── v1.0.0/
├── sessions/                    # Exported project sessions (.json)
│   └── bridge_pier_design_2026-12-11.json
├── VERSION                      # Single source of truth for bottom-right label
└── revisions.log                # Append-only revision history
```

---

## 5. PySide6 Base Window Boilerplate

### `app/theme_config.json`

```json
{
  "brand": {
    "primary": "#1E3A5F",
    "secondary": "#3B6998",
    "accent": "#2E8B57",
    "status_ok": "#22C55E",
    "status_warn": "#EAB308",
    "status_err": "#EF4444"
  },
  "light": {
    "background": "#F8FAFC",
    "surface": "#FFFFFF",
    "border": "#CBD5E1",
    "text": "#0F172A",
    "text_muted": "#475569"
  },
  "dark": {
    "background": "#0F172A",
    "surface": "#1E293B",
    "border": "#334155",
    "text": "#F8FAFC",
    "text_muted": "#94A3B8"
  }
}
```

### `app/ui/main_window.py`

```python
import json
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)


class SessionOutputDialog(QDialog):
    """Utilitarian viewer for session logs, agent traces, and calculation console."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Session Output & Agent Logs")
        self.resize(700, 450)

        layout = QVBoxLayout(self)
        self.console = QPlainTextEdit(self)
        self.console.setReadOnly(True)
        self.console.setPlaceholderText("Session logs and calculation traces will appear here...")
        layout.addWidget(self.console)

    def append_log(self, message: str) -> None:
        self.console.appendPlainText(message)


class BaseEngineeringWindow(QMainWindow):
    """Standardized PySide6 base window for generated civil engineering apps."""

    def __init__(
        self,
        title: str = "Civil Engineering Application",
        theme_path: Path | None = None,
        version_path: Path | None = None,
    ) -> None:
        super().__init__()
        self.setWindowTitle(title)

        base_dir = Path(__file__).resolve().parents[1]
        self.theme_path = theme_path or (base_dir / "theme_config.json")
        self.version_path = version_path or (base_dir.parent / "VERSION")
        self.theme_data = self._load_theme_config()

        self.output_dialog = SessionOutputDialog(self)

        # Utilitarian central placeholder (subclasses override or populate this)
        self.central_container = QWidget(self)
        self.central_layout = QVBoxLayout(self.central_container)
        self.setCentralWidget(self.central_container)

        self._setup_status_bar()
        self._apply_right_70_geometry()

        # Sync initial theme and listen for live OS theme changes
        style_hints = QGuiApplication.styleHints()
        self.apply_theme(style_hints.colorScheme())
        style_hints.colorSchemeChanged.connect(self.apply_theme)

    def _load_theme_config(self) -> dict:
        with self.theme_path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def _read_version(self) -> str:
        if self.version_path.exists():
            return self.version_path.read_text(encoding="utf-8").strip()
        return "v0.1.0"

    def _apply_right_70_geometry(self) -> None:
        """Occupies the right 70% of the primary screen horizontally and 100% available height."""
        screen = QGuiApplication.primaryScreen()
        if not screen:
            return

        avail = screen.availableGeometry()
        left_offset = int(avail.width() * 0.30)
        target_width = avail.width() - left_offset

        self.setGeometry(
            avail.x() + left_offset,
            avail.y(),
            target_width,
            avail.height(),
        )

    def _setup_status_bar(self) -> None:
        status_bar = QStatusBar(self)
        status_bar.setSizeGripEnabled(False)
        self.setStatusBar(status_bar)

        # Lower-left: 16x16 circular green button -> Session Output Dialog
        self.output_btn = QPushButton(self)
        self.output_btn.setObjectName("sessionOutputButton")
        self.output_btn.setFixedSize(16, 16)
        self.output_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.output_btn.setToolTip("Open Session Output & Logs")
        self.output_btn.clicked.connect(self._toggle_output_dialog)
        status_bar.addWidget(self.output_btn)

        # Lower-right: Read-only version indicator
        self.version_label = QLabel(self._read_version(), self)
        self.version_label.setObjectName("versionLabel")
        status_bar.addPermanentWidget(self.version_label)

    def refresh_version_label(self) -> None:
        """Call after saving/committing changes to update the bottom-right indicator."""
        self.version_label.setText(self._read_version())

    def _toggle_output_dialog(self) -> None:
        if self.output_dialog.isVisible():
            self.output_dialog.raise_()
            self.output_dialog.activateWindow()
        else:
            self.output_dialog.show()

    def apply_theme(self, scheme: Qt.ColorScheme) -> None:
        """Builds and applies utilitarian QSS from theme_config.json."""
        mode = "dark" if scheme == Qt.ColorScheme.Dark else "light"
        palette = self.theme_data[mode]
        brand = self.theme_data["brand"]

        qss = f"""
        QMainWindow, QDialog {{
            background-color: {palette["background"]};
            color: {palette["text"]};
        }}
        QWidget {{
            color: {palette["text"]};
            font-family: "Segoe UI", "Inter", sans-serif;
            font-size: 13px;
        }}
        QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QPlainTextEdit {{
            background-color: {palette["surface"]};
            border: 1px solid {palette["border"]};
            border-radius: 3px;
            padding: 4px 6px;
        }}
        QPushButton {{
            background-color: {brand["primary"]};
            color: #FFFFFF;
            border: none;
            border-radius: 3px;
            padding: 6px 12px;
        }}
        QPushButton:hover {{
            background-color: {brand["secondary"]};
        }}
        QStatusBar {{
            background-color: {palette["surface"]};
            border-top: 1px solid {palette["border"]};
            padding: 2px 6px;
        }}
        QPushButton#sessionOutputButton {{
            background-color: {brand["status_ok"]};
            border: none;
            border-radius: 8px;
            padding: 0px;
        }}
        QPushButton#sessionOutputButton:hover {{
            background-color: {brand["accent"]};
        }}
        QLabel#versionLabel {{
            color: {palette["text_muted"]};
            font-size: 11px;
            padding-right: 4px;
        }}
        """

        app = QApplication.instance()
        if app:
            app.setStyleSheet(qss)
```

### `app/main.py`

```python
import sys

from PySide6.QtWidgets import QApplication
from ui.main_window import BaseEngineeringWindow


def main() -> int:
    app = QApplication(sys.argv)
    window = BaseEngineeringWindow(title="Civil Engineering Harness")
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
```