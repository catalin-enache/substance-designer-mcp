"""Runs inside Designer: shows Designer's Home screen through Help > "Home screen...", as a person can, the Help menu
filled first (GUIDE.md, Designer UI: menus fill lazily). open_graph closes it again (leave_home_screen)."""

from typing import cast

from PySide6.QtWidgets import QApplication, QMenu

app = cast(QApplication, QApplication.instance())
help_menu = next(w for w in app.allWidgets() if isinstance(w, QMenu) and w.title() == '&Help')
help_menu.aboutToShow.emit()
next(a for a in help_menu.actions() if a.text().startswith('Home screen')).trigger()
app.processEvents()
