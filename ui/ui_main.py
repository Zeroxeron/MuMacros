# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'ui_main.ui'
##
## Created by: Qt User Interface Compiler version 6.8.0
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QComboBox, QFormLayout,
    QFrame, QHBoxLayout, QHeaderView, QLabel,
    QLayout, QLineEdit, QMainWindow, QPushButton,
    QRadioButton, QSizePolicy, QSpacerItem, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget)
import resources_rc

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(800, 600)
        MainWindow.setStyleSheet(u"background-color: qlineargradient(spread:pad, x1:1, y1:1, x2:0, y2:0, stop:0\n"
"rgba(12,0,0, 255), stop:0.427447 rgba(16, 8, 8, 255), stop:1 rgba(4, 4, 4, 255));\n"
"font-family: Deledda Open;")
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.verticalLayout_2 = QVBoxLayout(self.centralwidget)
        self.verticalLayout_2.setObjectName(u"verticalLayout_2")
        self.btns_scenario = QFrame(self.centralwidget)
        self.btns_scenario.setObjectName(u"btns_scenario")
        self.btns_scenario.setStyleSheet(u"background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, stop:0 rgba(63, 0, 0, 70), stop:1 rgba(92, 92, 92, 70));\n"
"border-radius: 8px;")
        self.horizontalLayout_2 = QHBoxLayout(self.btns_scenario)
        self.horizontalLayout_2.setObjectName(u"horizontalLayout_2")
        self.horizontalLayout_2.setContentsMargins(0, 0, 0, 0)
        self.verticalWidget = QWidget(self.btns_scenario)
        self.verticalWidget.setObjectName(u"verticalWidget")
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.verticalWidget.sizePolicy().hasHeightForWidth())
        self.verticalWidget.setSizePolicy(sizePolicy)
        self.verticalWidget.setStyleSheet(u"border-radius: 8px;\n"
"background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, stop:0 rgba(183, 120, 120, 155), stop:1 rgba(92, 92, 92, 155));")
        self.verticalLayout = QVBoxLayout(self.verticalWidget)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setSizeConstraint(QLayout.SizeConstraint.SetDefaultConstraint)
        self.verticalLayout.setContentsMargins(6, 6, 6, 6)
        self.horizontalLayout_4 = QHBoxLayout()
        self.horizontalLayout_4.setObjectName(u"horizontalLayout_4")
        self.horizontalLayout_7 = QHBoxLayout()
        self.horizontalLayout_7.setObjectName(u"horizontalLayout_7")
        self.btn_macro_save = QPushButton(self.verticalWidget)
        self.btn_macro_save.setObjectName(u"btn_macro_save")
        sizePolicy.setHeightForWidth(self.btn_macro_save.sizePolicy().hasHeightForWidth())
        self.btn_macro_save.setSizePolicy(sizePolicy)
        self.btn_macro_save.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.btn_macro_save.setStyleSheet(u"QPushButton {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}\n"
"\n"
"QPushButton:hover {\n"
"background-color: rgba(255, 255, 212,100);\n"
"}\n"
"\n"
"QPushButton:pressed {\n"
"background-color: rgba(255, 255, 255,140);\n"
"}")
        icon = QIcon()
        icon.addFile(u":/icons/icons/save.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.btn_macro_save.setIcon(icon)
        self.btn_macro_save.setIconSize(QSize(32, 32))

        self.horizontalLayout_7.addWidget(self.btn_macro_save)

        self.btn_macro_new = QPushButton(self.verticalWidget)
        self.btn_macro_new.setObjectName(u"btn_macro_new")
        sizePolicy.setHeightForWidth(self.btn_macro_new.sizePolicy().hasHeightForWidth())
        self.btn_macro_new.setSizePolicy(sizePolicy)
        self.btn_macro_new.setStyleSheet(u"QPushButton {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}\n"
"\n"
"QPushButton:hover {\n"
"background-color: rgba(255, 255, 212,100);\n"
"}\n"
"\n"
"QPushButton:pressed {\n"
"background-color: rgba(255, 255, 255,140);\n"
"}")
        icon1 = QIcon()
        icon1.addFile(u":/icons/icons/note_add.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.btn_macro_new.setIcon(icon1)
        self.btn_macro_new.setIconSize(QSize(32, 32))

        self.horizontalLayout_7.addWidget(self.btn_macro_new)

        self.btn_macro_delete = QPushButton(self.verticalWidget)
        self.btn_macro_delete.setObjectName(u"btn_macro_delete")
        sizePolicy.setHeightForWidth(self.btn_macro_delete.sizePolicy().hasHeightForWidth())
        self.btn_macro_delete.setSizePolicy(sizePolicy)
        self.btn_macro_delete.setStyleSheet(u"QPushButton {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}\n"
"\n"
"QPushButton:hover {\n"
"background-color: rgba(255, 255, 212,100);\n"
"}\n"
"\n"
"QPushButton:pressed {\n"
"background-color: rgba(255, 255, 255,140);\n"
"}")
        icon2 = QIcon()
        icon2.addFile(u":/icons/icons/note_delete.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.btn_macro_delete.setIcon(icon2)
        self.btn_macro_delete.setIconSize(QSize(32, 32))

        self.horizontalLayout_7.addWidget(self.btn_macro_delete)

        self.btn_open_folder = QPushButton(self.verticalWidget)
        self.btn_open_folder.setObjectName(u"btn_open_folder")
        self.btn_open_folder.setStyleSheet(u"QPushButton {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}\n"
"\n"
"QPushButton:hover {\n"
"background-color: rgba(255, 255, 212,100);\n"
"}\n"
"\n"
"QPushButton:pressed {\n"
"background-color: rgba(255, 255, 255,140);\n"
"}")
        icon3 = QIcon()
        icon3.addFile(u":/icons/icons/folder.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.btn_open_folder.setIcon(icon3)
        self.btn_open_folder.setIconSize(QSize(32, 32))

        self.horizontalLayout_7.addWidget(self.btn_open_folder)

        self.btn_settings = QPushButton(self.verticalWidget)
        self.btn_settings.setObjectName(u"btn_settings")
        sizePolicy.setHeightForWidth(self.btn_settings.sizePolicy().hasHeightForWidth())
        self.btn_settings.setSizePolicy(sizePolicy)
        self.btn_settings.setStyleSheet(u"QPushButton {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}\n"
"\n"
"QPushButton:hover {\n"
"background-color: rgba(255, 255, 212,100);\n"
"}\n"
"\n"
"QPushButton:pressed {\n"
"background-color: rgba(255, 255, 255,140);\n"
"}")
        icon4 = QIcon()
        icon4.addFile(u":/icons/icons/settings.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.btn_settings.setIcon(icon4)
        self.btn_settings.setIconSize(QSize(32, 32))

        self.horizontalLayout_7.addWidget(self.btn_settings)


        self.horizontalLayout_4.addLayout(self.horizontalLayout_7)

        self.btn_dev = QPushButton(self.verticalWidget)
        self.btn_dev.setObjectName(u"btn_dev")
        self.btn_dev.setEnabled(True)
        sizePolicy.setHeightForWidth(self.btn_dev.sizePolicy().hasHeightForWidth())
        self.btn_dev.setSizePolicy(sizePolicy)
        self.btn_dev.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.btn_dev.setStyleSheet(u"QPushButton {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}\n"
"\n"
"QPushButton:hover {\n"
"background-color: rgba(255, 255, 212,100);\n"
"}\n"
"\n"
"QPushButton:pressed {\n"
"background-color: rgba(255, 255, 255,140);\n"
"}")
        icon5 = QIcon()
        icon5.addFile(u":/icons/icons/dev.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.btn_dev.setIcon(icon5)
        self.btn_dev.setIconSize(QSize(32, 32))

        self.horizontalLayout_4.addWidget(self.btn_dev)


        self.verticalLayout.addLayout(self.horizontalLayout_4)


        self.horizontalLayout_2.addWidget(self.verticalWidget)

        self.horizontalSpacer_2 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_2.addItem(self.horizontalSpacer_2)

        self.label_logo = QLabel(self.btns_scenario)
        self.label_logo.setObjectName(u"label_logo")
        self.label_logo.setEnabled(True)
        sizePolicy.setHeightForWidth(self.label_logo.sizePolicy().hasHeightForWidth())
        self.label_logo.setSizePolicy(sizePolicy)
        self.label_logo.setMinimumSize(QSize(50, 50))
        self.label_logo.setMaximumSize(QSize(50, 50))
        self.label_logo.setBaseSize(QSize(0, 0))
        self.label_logo.setStyleSheet(u"border-radius: 8px;\n"
"background-color: rgba(0, 0, 0 ,0);")
        self.label_logo.setPixmap(QPixmap(u":/icons/icons/logo.png"))
        self.label_logo.setScaledContents(True)
        self.label_logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label_logo.setWordWrap(False)

        self.horizontalLayout_2.addWidget(self.label_logo)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_2.addItem(self.horizontalSpacer)

        self.horizontalWidget = QWidget(self.btns_scenario)
        self.horizontalWidget.setObjectName(u"horizontalWidget")
        sizePolicy.setHeightForWidth(self.horizontalWidget.sizePolicy().hasHeightForWidth())
        self.horizontalWidget.setSizePolicy(sizePolicy)
        self.horizontalWidget.setStyleSheet(u"border-radius: 8px;\n"
"\n"
"background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, stop:0 rgba(183, 120, 120, 155), stop:1 rgba(92, 92, 92, 155));")
        self.horizontalLayout = QHBoxLayout(self.horizontalWidget)
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.horizontalLayout.setContentsMargins(6, 6, 6, 6)
        self.btn_keyboard = QPushButton(self.horizontalWidget)
        self.btn_keyboard.setObjectName(u"btn_keyboard")
        sizePolicy.setHeightForWidth(self.btn_keyboard.sizePolicy().hasHeightForWidth())
        self.btn_keyboard.setSizePolicy(sizePolicy)
        self.btn_keyboard.setStyleSheet(u"QPushButton {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}\n"
"\n"
"QPushButton:hover {\n"
"background-color: rgba(255, 255, 212,100);\n"
"}\n"
"\n"
"QPushButton:pressed {\n"
"background-color: rgba(255, 255, 255,140);\n"
"}\n"
"\n"
"QPushButton:checked {\n"
"background-color: rgba(255, 255, 255,10);\n"
"border: 2px solid rgba(99, 99, 99, 255);\n"
"}\n"
"\n"
"QPushButton:unchecked {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}")
        icon6 = QIcon()
        icon6.addFile(u":/icons/icons/keyboard.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.btn_keyboard.setIcon(icon6)
        self.btn_keyboard.setIconSize(QSize(32, 32))
        self.btn_keyboard.setCheckable(True)

        self.horizontalLayout.addWidget(self.btn_keyboard)

        self.btn_mouse = QPushButton(self.horizontalWidget)
        self.btn_mouse.setObjectName(u"btn_mouse")
        sizePolicy.setHeightForWidth(self.btn_mouse.sizePolicy().hasHeightForWidth())
        self.btn_mouse.setSizePolicy(sizePolicy)
        self.btn_mouse.setStyleSheet(u"QPushButton {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}\n"
"\n"
"QPushButton:hover {\n"
"background-color: rgba(255, 255, 212,100);\n"
"}\n"
"\n"
"QPushButton:pressed {\n"
"background-color: rgba(255, 255, 255,140);\n"
"}\n"
"\n"
"QPushButton:checked {\n"
"background-color: rgba(255, 255, 255,10);\n"
"border: 2px solid rgba(99, 99, 99, 255);\n"
"}\n"
"\n"
"QPushButton:unchecked {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}")
        icon7 = QIcon()
        icon7.addFile(u":/icons/icons/mouse.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.btn_mouse.setIcon(icon7)
        self.btn_mouse.setIconSize(QSize(32, 32))
        self.btn_mouse.setCheckable(True)
        self.btn_mouse.setChecked(False)

        self.horizontalLayout.addWidget(self.btn_mouse)

        self.btn_record = QPushButton(self.horizontalWidget)
        self.btn_record.setObjectName(u"btn_record")
        sizePolicy.setHeightForWidth(self.btn_record.sizePolicy().hasHeightForWidth())
        self.btn_record.setSizePolicy(sizePolicy)
        self.btn_record.setMinimumSize(QSize(86, 0))
        self.btn_record.setStyleSheet(u"QPushButton {\n"
"background-color: rgba(255, 0, 0,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}\n"
"\n"
"QPushButton:hover {\n"
"background-color: rgba(255, 90, 90,100);\n"
"}\n"
"\n"
"QPushButton:pressed {\n"
"background-color: rgba(255, 30, 30,140);\n"
"}\n"
"\n"
"QPushButton:checked {\n"
"background-color: rgba(255, 30, 30,120);\n"
"border: 2px solid rgba(255, 0, 0, 255);\n"
"icon: url(\":/icons/icons/stop.svg\");\n"
"}\n"
"\n"
"QPushButton:unchecked {\n"
"background-color: rgba(255, 0, 0,90);\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}")
        icon8 = QIcon()
        icon8.addFile(u":/icons/icons/target.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.btn_record.setIcon(icon8)
        self.btn_record.setIconSize(QSize(32, 32))
        self.btn_record.setCheckable(True)

        self.horizontalLayout.addWidget(self.btn_record)


        self.horizontalLayout_2.addWidget(self.horizontalWidget)

        self.horizontalWidget_8 = QWidget(self.btns_scenario)
        self.horizontalWidget_8.setObjectName(u"horizontalWidget_8")
        sizePolicy.setHeightForWidth(self.horizontalWidget_8.sizePolicy().hasHeightForWidth())
        self.horizontalWidget_8.setSizePolicy(sizePolicy)
        self.horizontalWidget_8.setStyleSheet(u"border-radius: 8px;\n"
"\n"
"background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, stop:0 rgba(183, 120, 120, 155), stop:1 rgba(92, 92, 92, 155));")
        self.horizontalLayout_11 = QHBoxLayout(self.horizontalWidget_8)
        self.horizontalLayout_11.setObjectName(u"horizontalLayout_11")
        self.horizontalLayout_11.setContentsMargins(6, 6, 6, 6)
        self.btn_game = QPushButton(self.horizontalWidget_8)
        self.btn_game.setObjectName(u"btn_game")
        sizePolicy.setHeightForWidth(self.btn_game.sizePolicy().hasHeightForWidth())
        self.btn_game.setSizePolicy(sizePolicy)
        self.btn_game.setStyleSheet(u"QPushButton {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}\n"
"\n"
"QPushButton:hover {\n"
"background-color: rgba(255, 255, 212,100);\n"
"}\n"
"\n"
"QPushButton:pressed {\n"
"background-color: rgba(255, 255, 255,140);\n"
"}\n"
"\n"
"QPushButton:checked {\n"
"background-color: rgba(255, 255, 255,10);\n"
"border: 2px solid rgba(99, 99, 99, 255);\n"
"}\n"
"\n"
"QPushButton:unchecked {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}")
        icon9 = QIcon()
        icon9.addFile(u":/icons/icons/game.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.btn_game.setIcon(icon9)
        self.btn_game.setIconSize(QSize(32, 32))
        self.btn_game.setCheckable(True)
        self.btn_game.setChecked(True)

        self.horizontalLayout_11.addWidget(self.btn_game)

        self.btn_screen = QPushButton(self.horizontalWidget_8)
        self.btn_screen.setObjectName(u"btn_screen")
        self.btn_screen.setEnabled(True)
        sizePolicy.setHeightForWidth(self.btn_screen.sizePolicy().hasHeightForWidth())
        self.btn_screen.setSizePolicy(sizePolicy)
        self.btn_screen.setStyleSheet(u"QPushButton {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}\n"
"\n"
"QPushButton:hover {\n"
"background-color: rgba(255, 255, 212,100);\n"
"}\n"
"\n"
"QPushButton:pressed {\n"
"background-color: rgba(255, 255, 255,140);\n"
"}\n"
"\n"
"QPushButton:checked {\n"
"background-color: rgba(255, 255, 255,10);\n"
"border: 2px solid rgba(99, 99, 99, 255);\n"
"}\n"
"\n"
"QPushButton:unchecked {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}")
        icon10 = QIcon()
        icon10.addFile(u":/icons/icons/screen.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.btn_screen.setIcon(icon10)
        self.btn_screen.setIconSize(QSize(32, 32))
        self.btn_screen.setCheckable(True)
        self.btn_screen.setChecked(False)

        self.horizontalLayout_11.addWidget(self.btn_screen)

        self.btn_macro_run = QPushButton(self.horizontalWidget_8)
        self.btn_macro_run.setObjectName(u"btn_macro_run")
        sizePolicy.setHeightForWidth(self.btn_macro_run.sizePolicy().hasHeightForWidth())
        self.btn_macro_run.setSizePolicy(sizePolicy)
        self.btn_macro_run.setMinimumSize(QSize(86, 0))
        self.btn_macro_run.setStyleSheet(u"QPushButton {\n"
"background-color: rgba(0, 255, 0,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}\n"
"\n"
"QPushButton:hover {\n"
"background-color: rgba(30, 255, 30,100);\n"
"}\n"
"\n"
"QPushButton:pressed {\n"
"background-color: rgba(0, 255, 0,140);\n"
"}\n"
"\n"
"QPushButton:checked {\n"
"background-color: rgba(255, 255, 0,120);\n"
"border: 2px solid rgba(255, 255, 0, 255);\n"
"icon: url(\":/icons/icons/pause.svg\");\n"
"}\n"
"\n"
"QPushButton:unchecked {\n"
"background-color: rgba(255, 255, 0,90);\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}")
        icon11 = QIcon()
        icon11.addFile(u":/icons/icons/play.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.btn_macro_run.setIcon(icon11)
        self.btn_macro_run.setIconSize(QSize(32, 32))
        self.btn_macro_run.setCheckable(True)

        self.horizontalLayout_11.addWidget(self.btn_macro_run)


        self.horizontalLayout_2.addWidget(self.horizontalWidget_8)


        self.verticalLayout_2.addWidget(self.btns_scenario)

        self.horizontalLayout_8 = QHBoxLayout()
        self.horizontalLayout_8.setObjectName(u"horizontalLayout_8")
        self.le_macro = QLineEdit(self.centralwidget)
        self.le_macro.setObjectName(u"le_macro")
        sizePolicy.setHeightForWidth(self.le_macro.sizePolicy().hasHeightForWidth())
        self.le_macro.setSizePolicy(sizePolicy)
        self.le_macro.setMinimumSize(QSize(236, 25))
        self.le_macro.setMaximumSize(QSize(236, 16777215))
        self.le_macro.setStyleSheet(u"QLineEdit {\n"
"background-color: rgba(92, 92, 92, 155);\n"
"color: rgb(232, 234, 237);\n"
"font-size: 20px;\n"
"border-radius: 8px;\n"
"}")
        self.le_macro.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.horizontalLayout_8.addWidget(self.le_macro)

        self.label_macro_title = QLabel(self.centralwidget)
        self.label_macro_title.setObjectName(u"label_macro_title")
        font = QFont()
        font.setFamilies([u"Deledda Open"])
        font.setBold(False)
        font.setItalic(False)
        self.label_macro_title.setFont(font)
        self.label_macro_title.setStyleSheet(u"border-radius: 8px;\n"
"background-color: rgba(0, 0, 0, 0);\n"
"color: rgba(255, 255, 255,140);\n"
"font-size: 20px;")

        self.horizontalLayout_8.addWidget(self.label_macro_title)

        self.horizontalSpacer_4 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_8.addItem(self.horizontalSpacer_4)

        self.widget_repeats = QWidget(self.centralwidget)
        self.widget_repeats.setObjectName(u"widget_repeats")
        sizePolicy1 = QSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        sizePolicy1.setHorizontalStretch(0)
        sizePolicy1.setVerticalStretch(0)
        sizePolicy1.setHeightForWidth(self.widget_repeats.sizePolicy().hasHeightForWidth())
        self.widget_repeats.setSizePolicy(sizePolicy1)
        self.widget_repeats.setMinimumSize(QSize(86, 25))
        self.widget_repeats.setMaximumSize(QSize(86, 25))
        self.widget_repeats.setStyleSheet(u"QWidget {\n"
"border-radius: 8px;\n"
"background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, stop:0 rgba(183, 120, 120, 155), stop:1 rgba(92, 92, 92, 155));\n"
"}\n"
"\n"
"QWidget > QLabel {\n"
"background-color: rgba(0, 0, 0, 0);\n"
"}")
        self.horizontalLayout_6 = QHBoxLayout(self.widget_repeats)
        self.horizontalLayout_6.setSpacing(3)
        self.horizontalLayout_6.setObjectName(u"horizontalLayout_6")
        self.horizontalLayout_6.setContentsMargins(2, 2, 2, 2)
        self.label_repeats_icon = QLabel(self.widget_repeats)
        self.label_repeats_icon.setObjectName(u"label_repeats_icon")
        sizePolicy2 = QSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Maximum)
        sizePolicy2.setHorizontalStretch(0)
        sizePolicy2.setVerticalStretch(0)
        sizePolicy2.setHeightForWidth(self.label_repeats_icon.sizePolicy().hasHeightForWidth())
        self.label_repeats_icon.setSizePolicy(sizePolicy2)
        self.label_repeats_icon.setMinimumSize(QSize(8, 8))
        self.label_repeats_icon.setMaximumSize(QSize(99999, 99999))
        font1 = QFont()
        font1.setFamilies([u"Deledda Open"])
        font1.setPointSize(9)
        self.label_repeats_icon.setFont(font1)
        self.label_repeats_icon.setStyleSheet(u"")
        self.label_repeats_icon.setPixmap(QPixmap(u":/icons/icons/replay.svg"))
        self.label_repeats_icon.setScaledContents(False)
        self.label_repeats_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label_repeats_icon.setMargin(0)

        self.horizontalLayout_6.addWidget(self.label_repeats_icon)

        self.le_repeats = QLineEdit(self.widget_repeats)
        self.le_repeats.setObjectName(u"le_repeats")
        sizePolicy.setHeightForWidth(self.le_repeats.sizePolicy().hasHeightForWidth())
        self.le_repeats.setSizePolicy(sizePolicy)
        self.le_repeats.setMinimumSize(QSize(50, 16))
        self.le_repeats.setMaximumSize(QSize(50, 16777215))
        font2 = QFont()
        font2.setFamilies([u"Deledda Open"])
        self.le_repeats.setFont(font2)
        self.le_repeats.setStyleSheet(u"QLineEdit {\n"
"background-color: rgba(92, 92, 92, 155);\n"
"color: rgb(232, 234, 237);\n"
"font-size: 18px;\n"
"border-radius: 8px;\n"
"}")
        self.le_repeats.setInputMethodHints(Qt.InputMethodHint.ImhDigitsOnly)
        self.le_repeats.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTrailing|Qt.AlignmentFlag.AlignVCenter)

        self.horizontalLayout_6.addWidget(self.le_repeats)


        self.horizontalLayout_8.addWidget(self.widget_repeats)

        self.frame_repeat = QWidget(self.centralwidget)
        self.frame_repeat.setObjectName(u"frame_repeat")
        sizePolicy1.setHeightForWidth(self.frame_repeat.sizePolicy().hasHeightForWidth())
        self.frame_repeat.setSizePolicy(sizePolicy1)
        self.frame_repeat.setMinimumSize(QSize(46, 0))
        self.frame_repeat.setBaseSize(QSize(0, 0))
        self.frame_repeat.setStyleSheet(u"border-radius: 8px;\n"
"\n"
"background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, stop:0 rgba(183, 120, 120, 155), stop:1 rgba(92, 92, 92, 155));")
        self.verticalLayout_5 = QVBoxLayout(self.frame_repeat)
        self.verticalLayout_5.setObjectName(u"verticalLayout_5")
        self.verticalLayout_5.setContentsMargins(6, 6, 6, 6)
        self.o_repeat = QRadioButton(self.frame_repeat)
        self.o_repeat.setObjectName(u"o_repeat")
        sizePolicy.setHeightForWidth(self.o_repeat.sizePolicy().hasHeightForWidth())
        self.o_repeat.setSizePolicy(sizePolicy)
        font3 = QFont()
        font3.setFamilies([u"Deledda Open"])
        font3.setPointSize(10)
        self.o_repeat.setFont(font3)
        self.o_repeat.setStyleSheet(u"background-color: rgba(0,0,0,0);\n"
"color: rgba(255, 255, 255,140);")
        icon12 = QIcon()
        icon12.addFile(u":/icons/icons/infinity.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.o_repeat.setIcon(icon12)
        self.o_repeat.setIconSize(QSize(12, 12))

        self.verticalLayout_5.addWidget(self.o_repeat)


        self.horizontalLayout_8.addWidget(self.frame_repeat)


        self.verticalLayout_2.addLayout(self.horizontalLayout_8)

        self.horizontalLayout_3 = QHBoxLayout()
        self.horizontalLayout_3.setObjectName(u"horizontalLayout_3")
        self.verticalLayout_9 = QVBoxLayout()
        self.verticalLayout_9.setObjectName(u"verticalLayout_9")
        self.tableWidget = QTableWidget(self.centralwidget)
        if (self.tableWidget.columnCount() < 2):
            self.tableWidget.setColumnCount(2)
        __qtablewidgetitem = QTableWidgetItem()
        __qtablewidgetitem.setFont(font2);
        self.tableWidget.setHorizontalHeaderItem(0, __qtablewidgetitem)
        __qtablewidgetitem1 = QTableWidgetItem()
        __qtablewidgetitem1.setFont(font2);
        self.tableWidget.setHorizontalHeaderItem(1, __qtablewidgetitem1)
        self.tableWidget.setObjectName(u"tableWidget")
        self.tableWidget.setMinimumSize(QSize(526, 0))
        self.tableWidget.setStyleSheet(u"QTableWidget {\n"
"border-radius: 8px;\n"
"border: none;\n"
"background-color: rgba(0, 0, 0, 0);\n"
"color: rgb(237, 237, 237);\n"
"outline:none;\n"
"}\n"
"\n"
"QTableWidget::item {\n"
"background-color: rgba(30, 30, 30, 150);\n"
"border: none;\n"
"border-radius: 8px;\n"
"padding: 6px;\n"
"color: rgb(237, 237, 237);\n"
"margin-right: 6px;\n"
"}\n"
"\n"
"QTableWidget::item::selected {\n"
"background-color: rgba(55, 55, 0, 255);\n"
"color: rgb(255, 255, 0);\n"
"margin-left: 8px;\n"
"}\n"
"\n"
"QTableWidget::item:hover {\n"
"background-color: rgba(60, 60, 0, 255);\n"
"border: 1px solid #bfcde4;\n"
"border: none;\n"
"}\n"
"\n"
"QHeaderView::section{\n"
"background-color: rgba(92, 92, 92, 155);\n"
"color: rgb(237, 0, 0);\n"
"border-radius: 8px ;\n"
"border: none;\n"
"margin-right: 6px;\n"
"}\n"
"\n"
"QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical\n"
"{\n"
"background: rgba(30, 30, 30, 0);\n"
"color: rgba(0, 0, 0, 0);\n"
"border: none;\n"
"border-radius: 8px;\n"
"}\n"
"\n"
"QScrollBar::sub-line, QScrol"
                        "lBar::add-line {\n"
"background: rgba(92, 92, 92, 155);\n"
"border: none;\n"
"border-radius: 8px;\n"
"}\n"
"\n"
"QScrollBar::handle:vertical\n"
"{\n"
"background: rgba(92, 92, 92, 155);\n"
"border: none;\n"
"border-radius: 8px;\n"
"}")
        self.tableWidget.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tableWidget.setDragEnabled(True)
        self.tableWidget.setAlternatingRowColors(False)
        self.tableWidget.setShowGrid(False)
        self.tableWidget.setCornerButtonEnabled(True)
        self.tableWidget.setRowCount(0)
        self.tableWidget.horizontalHeader().setVisible(True)
        self.tableWidget.horizontalHeader().setMinimumSectionSize(120)
        self.tableWidget.horizontalHeader().setDefaultSectionSize(120)
        self.tableWidget.horizontalHeader().setProperty(u"showSortIndicator", False)
        self.tableWidget.horizontalHeader().setStretchLastSection(True)
        self.tableWidget.verticalHeader().setVisible(False)
        self.tableWidget.verticalHeader().setMinimumSectionSize(16)
        self.tableWidget.verticalHeader().setDefaultSectionSize(16)
        self.tableWidget.verticalHeader().setProperty(u"showSortIndicator", False)

        self.verticalLayout_9.addWidget(self.tableWidget)


        self.horizontalLayout_3.addLayout(self.verticalLayout_9)

        self.verticalLayout_8 = QVBoxLayout()
        self.verticalLayout_8.setObjectName(u"verticalLayout_8")
        self.verticalWidget_2 = QWidget(self.centralwidget)
        self.verticalWidget_2.setObjectName(u"verticalWidget_2")
        sizePolicy.setHeightForWidth(self.verticalWidget_2.sizePolicy().hasHeightForWidth())
        self.verticalWidget_2.setSizePolicy(sizePolicy)
        self.verticalWidget_2.setMaximumSize(QSize(16777215, 16777215))
        self.verticalWidget_2.setStyleSheet(u".QWidget {\n"
"background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, stop:0 rgba(123, 106, 106, 120), stop:1 rgba(90, 90, 90, 120));\n"
"border-radius: 8px;\n"
"}")
        self.verticalLayout_11 = QVBoxLayout(self.verticalWidget_2)
        self.verticalLayout_11.setObjectName(u"verticalLayout_11")
        self.verticalLayout_11.setContentsMargins(6, 6, 6, 6)
        self.box_actions = QComboBox(self.verticalWidget_2)
        self.box_actions.addItem("")
        self.box_actions.addItem("")
        self.box_actions.addItem("")
        self.box_actions.addItem("")
        self.box_actions.addItem("")
        self.box_actions.addItem("")
        self.box_actions.addItem("")
        self.box_actions.addItem("")
        self.box_actions.setObjectName(u"box_actions")
        sizePolicy.setHeightForWidth(self.box_actions.sizePolicy().hasHeightForWidth())
        self.box_actions.setSizePolicy(sizePolicy)
        self.box_actions.setMinimumSize(QSize(232, 32))
        self.box_actions.setMaximumSize(QSize(232, 32))
        self.box_actions.setBaseSize(QSize(250, 32))
        font4 = QFont()
        font4.setFamilies([u"Deledda Open"])
        font4.setKerning(True)
        self.box_actions.setFont(font4)
        self.box_actions.setContextMenuPolicy(Qt.ContextMenuPolicy.DefaultContextMenu)
        self.box_actions.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.box_actions.setStyleSheet(u"QComboBox {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"color: rgba(232, 234, 237, 255);\n"
"font-size: 20px;\n"
"}\n"
"\n"
"QComboBox:hover {\n"
"background-color: rgba(255, 255, 212,100);\n"
"}\n"
"\n"
"QComboBox:pressed {\n"
"background-color: rgba(255, 255, 255,140);\n"
"}\n"
"\n"
"/* Input Text */\n"
"QComboBox:editable {\n"
"color: rgba(232, 234, 237, 255);\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"}\n"
"\n"
"/* Items List */\n"
"QListView{\n"
"color: rgba(232, 234, 237, 255);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(111, 111, 111, 255);\n"
"background-color: rgba(255, 255, 255,90);\n"
"}\n"
"\n"
"/* Arrow Zone */\n"
"QComboBox::drop-down{\n"
"background-color:   rgba(255, 255, 255,100);\n"
"border-radius: 8px;\n"
"}\n"
"\n"
"QListView::item:hover{\n"
"background-color:   rgba(255, 255, 212,100);\n"
"border-radius: 8px;\n"
"}")
        self.box_actions.setIconSize(QSize(32, 32))
        self.box_actions.setFrame(True)

        self.verticalLayout_11.addWidget(self.box_actions)

        self.horizontalLayout_15 = QHBoxLayout()
        self.horizontalLayout_15.setObjectName(u"horizontalLayout_15")
        self.btn_action_add = QPushButton(self.verticalWidget_2)
        self.btn_action_add.setObjectName(u"btn_action_add")
        self.btn_action_add.setStyleSheet(u"QPushButton {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}\n"
"\n"
"QPushButton:hover {\n"
"background-color: rgba(255, 255, 212,100);\n"
"}\n"
"\n"
"QPushButton:pressed {\n"
"background-color: rgba(255, 255, 255,140);\n"
"}")
        icon13 = QIcon()
        icon13.addFile(u":/icons/icons/add.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.btn_action_add.setIcon(icon13)
        self.btn_action_add.setIconSize(QSize(32, 32))

        self.horizontalLayout_15.addWidget(self.btn_action_add)

        self.btn_action_remove = QPushButton(self.verticalWidget_2)
        self.btn_action_remove.setObjectName(u"btn_action_remove")
        self.btn_action_remove.setStyleSheet(u"QPushButton {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"}\n"
"\n"
"QPushButton:hover {\n"
"background-color: rgba(255, 255, 212,100);\n"
"}\n"
"\n"
"QPushButton:pressed {\n"
"background-color: rgba(255, 255, 255,140);\n"
"}")
        icon14 = QIcon()
        icon14.addFile(u":/icons/icons/remove.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        self.btn_action_remove.setIcon(icon14)
        self.btn_action_remove.setIconSize(QSize(32, 32))

        self.horizontalLayout_15.addWidget(self.btn_action_remove)


        self.verticalLayout_11.addLayout(self.horizontalLayout_15)


        self.verticalLayout_8.addWidget(self.verticalWidget_2)

        self.verticallayout_action_properties = QWidget(self.centralwidget)
        self.verticallayout_action_properties.setObjectName(u"verticallayout_action_properties")
        sizePolicy3 = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Preferred)
        sizePolicy3.setHorizontalStretch(0)
        sizePolicy3.setVerticalStretch(0)
        sizePolicy3.setHeightForWidth(self.verticallayout_action_properties.sizePolicy().hasHeightForWidth())
        self.verticallayout_action_properties.setSizePolicy(sizePolicy3)
        self.verticallayout_action_properties.setMinimumSize(QSize(244, 0))
        self.verticallayout_action_properties.setMaximumSize(QSize(244, 16777215))
        self.verticallayout_action_properties.setStyleSheet(u".QWidget {\n"
"background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, stop:0 rgba(123, 106, 106, 120), stop:1 rgba(90, 90, 90, 120));\n"
"border-radius: 8px;\n"
"}\n"
"/* https://doc.qt.io/qt-5/stylesheet-syntax.html */\n"
"QWidget > QLabel {\n"
"font-size: 18px;\n"
"color: rgb(232, 234, 237);\n"
"background-color: rgba(0, 0, 0, 0);\n"
"}\n"
"\n"
"QWidget > QLineEdit {\n"
"font-size: 16px;\n"
"color: rgba(255, 255, 255,140);\n"
"background-color: rgba(0, 0, 0, 140);\n"
"border-radius: 8px;\n"
"}\n"
"\n"
"")
        self.verticalLayout_4 = QVBoxLayout(self.verticallayout_action_properties)
        self.verticalLayout_4.setObjectName(u"verticalLayout_4")
        self.label_action_info = QLabel(self.verticallayout_action_properties)
        self.label_action_info.setObjectName(u"label_action_info")
        self.label_action_info.setFont(font2)
        self.label_action_info.setStyleSheet(u"background-color: rgba(0,0,0,0);\n"
"color: rgba(255, 255, 255,140);")
        self.label_action_info.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.verticalLayout_4.addWidget(self.label_action_info)

        self.layout_action = QFormLayout()
        self.layout_action.setObjectName(u"layout_action")
        self.layout_action.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        self.layout_action.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.layout_action.setRowWrapPolicy(QFormLayout.RowWrapPolicy.DontWrapRows)
        self.layout_action.setLabelAlignment(Qt.AlignmentFlag.AlignLeading|Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignTop)
        self.layout_action.setFormAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignTop|Qt.AlignmentFlag.AlignTrailing)
        self.layout_action.setHorizontalSpacing(6)
        self.layout_action.setVerticalSpacing(6)
        self.layout_action.setContentsMargins(0, 6, 0, 6)

        self.verticalLayout_4.addLayout(self.layout_action)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout_4.addItem(self.verticalSpacer)


        self.verticalLayout_8.addWidget(self.verticallayout_action_properties)


        self.horizontalLayout_3.addLayout(self.verticalLayout_8)


        self.verticalLayout_2.addLayout(self.horizontalLayout_3)

        self.verticalLayout_7 = QVBoxLayout()
        self.verticalLayout_7.setSpacing(0)
        self.verticalLayout_7.setObjectName(u"verticalLayout_7")
        self.horizontalLayout_14 = QHBoxLayout()
        self.horizontalLayout_14.setObjectName(u"horizontalLayout_14")
        self.label_target_title = QLabel(self.centralwidget)
        self.label_target_title.setObjectName(u"label_target_title")
        sizePolicy.setHeightForWidth(self.label_target_title.sizePolicy().hasHeightForWidth())
        self.label_target_title.setSizePolicy(sizePolicy)
        font5 = QFont()
        font5.setFamilies([u"Deledda Open"])
        font5.setPointSize(12)
        font5.setBold(True)
        self.label_target_title.setFont(font5)
        self.label_target_title.setStyleSheet(u"background-color: rgba(0,0,0,0);\n"
"color: rgba(255, 255, 255,255);")

        self.horizontalLayout_14.addWidget(self.label_target_title)

        self.label_target = QLabel(self.centralwidget)
        self.label_target.setObjectName(u"label_target")
        font6 = QFont()
        font6.setFamilies([u"Deledda Open"])
        font6.setPointSize(12)
        self.label_target.setFont(font6)
        self.label_target.setStyleSheet(u"background-color: rgba(0,0,0,0);\n"
"color: rgba(255, 255, 255,140);")

        self.horizontalLayout_14.addWidget(self.label_target)


        self.verticalLayout_7.addLayout(self.horizontalLayout_14)

        self.horizontalLayout_12 = QHBoxLayout()
        self.horizontalLayout_12.setObjectName(u"horizontalLayout_12")
        self.label_status_title = QLabel(self.centralwidget)
        self.label_status_title.setObjectName(u"label_status_title")
        sizePolicy.setHeightForWidth(self.label_status_title.sizePolicy().hasHeightForWidth())
        self.label_status_title.setSizePolicy(sizePolicy)
        self.label_status_title.setFont(font5)
        self.label_status_title.setStyleSheet(u"background-color: rgba(0,0,0,0);\n"
"color: rgba(255, 255, 255,255);")
        self.label_status_title.setTextFormat(Qt.TextFormat.AutoText)

        self.horizontalLayout_12.addWidget(self.label_status_title)

        self.label_status = QLabel(self.centralwidget)
        self.label_status.setObjectName(u"label_status")
        sizePolicy4 = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        sizePolicy4.setHorizontalStretch(0)
        sizePolicy4.setVerticalStretch(0)
        sizePolicy4.setHeightForWidth(self.label_status.sizePolicy().hasHeightForWidth())
        self.label_status.setSizePolicy(sizePolicy4)
        self.label_status.setFont(font6)
        self.label_status.setStyleSheet(u"background-color: rgba(0,0,0,0);\n"
"color: rgba(255, 255, 255,140);")

        self.horizontalLayout_12.addWidget(self.label_status)


        self.verticalLayout_7.addLayout(self.horizontalLayout_12)


        self.verticalLayout_2.addLayout(self.verticalLayout_7)

        MainWindow.setCentralWidget(self.centralwidget)

        self.retranslateUi(MainWindow)

        self.box_actions.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"MuMacros", None))
        self.btn_macro_save.setText("")
        self.btn_macro_new.setText("")
        self.btn_macro_delete.setText("")
        self.btn_open_folder.setText("")
        self.btn_settings.setText("")
        self.btn_dev.setText("")
        self.label_logo.setText("")
        self.btn_keyboard.setText("")
        self.btn_mouse.setText("")
        self.btn_record.setText("")
        self.btn_game.setText("")
        self.btn_screen.setText("")
        self.btn_macro_run.setText("")
        self.le_macro.setText(QCoreApplication.translate("MainWindow", u"script", None))
        self.label_macro_title.setText(QCoreApplication.translate("MainWindow", u"Macro info", None))
        self.label_repeats_icon.setText("")
        self.le_repeats.setInputMask("")
        self.le_repeats.setText(QCoreApplication.translate("MainWindow", u"1", None))
        self.o_repeat.setText("")
        ___qtablewidgetitem = self.tableWidget.horizontalHeaderItem(0)
        ___qtablewidgetitem.setText(QCoreApplication.translate("MainWindow", u"delay", None));
        ___qtablewidgetitem1 = self.tableWidget.horizontalHeaderItem(1)
        ___qtablewidgetitem1.setText(QCoreApplication.translate("MainWindow", u"action", None));
        self.box_actions.setItemText(0, QCoreApplication.translate("MainWindow", u"wait", None))
        self.box_actions.setItemText(1, QCoreApplication.translate("MainWindow", u"key", None))
        self.box_actions.setItemText(2, QCoreApplication.translate("MainWindow", u"move", None))
        self.box_actions.setItemText(3, QCoreApplication.translate("MainWindow", u"click", None))
        self.box_actions.setItemText(4, QCoreApplication.translate("MainWindow", u"scroll", None))
        self.box_actions.setItemText(5, QCoreApplication.translate("MainWindow", u"screenshot", None))
        self.box_actions.setItemText(6, QCoreApplication.translate("MainWindow", u"temp_screenshot", None))
        self.box_actions.setItemText(7, QCoreApplication.translate("MainWindow", u"audio_notify", None))

        self.box_actions.setPlaceholderText(QCoreApplication.translate("MainWindow", u"... Action ...", None))
        self.btn_action_add.setText("")
        self.btn_action_remove.setText("")
        self.label_action_info.setText(QCoreApplication.translate("MainWindow", u"No actions selected", None))
        self.label_target_title.setText(QCoreApplication.translate("MainWindow", u"Target: ", None))
        self.label_target.setText(QCoreApplication.translate("MainWindow", u"Screen", None))
        self.label_status_title.setText(QCoreApplication.translate("MainWindow", u"Status: ", None))
        self.label_status.setText(QCoreApplication.translate("MainWindow", u"Idle...", None))
    # retranslateUi

