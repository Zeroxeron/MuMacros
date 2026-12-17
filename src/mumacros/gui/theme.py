"""Dark-theme palette fixes for native Qt popups and editable controls."""

from __future__ import annotations

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QComboBox


def apply_dark_widget_theme(application) -> None:
    """Set readable foreground/background colors for native Qt widgets.

    Several generated UI controls have local dark stylesheets, but the native
    combo popup and QMessageBox can still inherit black text from the platform
    palette. A palette plus narrowly scoped selectors fixes those popups
    without changing any generated files under ``ui/``.
    """
    palette = application.palette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#202020"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#eeeeee"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#292929"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#333333"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#eeeeee"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#414141"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#eeeeee"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#555555"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor("#999999"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor("#999999"))
    application.setPalette(palette)
    application.setStyleSheet(
        "QComboBox, QLineEdit, QSpinBox, QDoubleSpinBox { color: #eeeeee; }"
        "QComboBox QAbstractItemView, QAbstractItemView, QListView {"
        " background-color: #292929; color: #eeeeee;"
        " selection-background-color: #555555; selection-color: #ffffff; }"
        "QMenu { background-color: #292929; color: #eeeeee; border: 1px solid #555555; }"
        "QMenu::item:selected { background-color: #555555; color: #ffffff; }"
        "QMessageBox { background-color: #202020; color: #eeeeee; }"
        "QMessageBox QLabel { color: #eeeeee; }"
        "QMessageBox QPushButton { color: #eeeeee; background-color: #414141;"
        " border: 1px solid #666666; border-radius: 4px; padding: 5px 14px; }"
        "QMessageBox QPushButton:hover { background-color: #555555; }"
        "QToolTip { color: #eeeeee; background-color: #292929; border: 1px solid #666666; }"
    )


def apply_combo_popup_theme(root) -> None:
    """Force dark readable colors on combo-box popup views.

    Some generated widgets have local stylesheets that take precedence over
    the application-level palette. Setting the popup view directly ensures
    the item text and popup surface keep sufficient contrast.
    """
    for combo in root.findChildren(QComboBox):
        view = combo.view()
        view.setStyleSheet(
            "QListView { background-color: #292929; color: #eeeeee; "
            "selection-background-color: #555555; selection-color: #ffffff; }"
            "QListView::item { color: #eeeeee; padding: 3px 6px; }"
            "QListView::item:selected { background-color: #555555; color: #ffffff; }"
        )
        palette = view.palette()
        palette.setColor(QPalette.ColorRole.Base, QColor("#292929"))
        palette.setColor(QPalette.ColorRole.Text, QColor("#eeeeee"))
        palette.setColor(QPalette.ColorRole.Highlight, QColor("#555555"))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
        view.setPalette(palette)
