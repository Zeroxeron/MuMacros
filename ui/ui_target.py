# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'ui_target.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QHBoxLayout,
    QLabel, QLayout, QLineEdit, QPushButton,
    QSizePolicy, QSpacerItem, QVBoxLayout, QWidget)
import resources_rc

class Ui_Dialog(object):
    def setupUi(self, Dialog):
        if not Dialog.objectName():
            Dialog.setObjectName(u"Dialog")
        Dialog.resize(660, 545)
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(Dialog.sizePolicy().hasHeightForWidth())
        Dialog.setSizePolicy(sizePolicy)
        Dialog.setMaximumSize(QSize(660, 545))
        Dialog.setStyleSheet(u"background-color: qlineargradient(spread:pad, x1:1, y1:1, x2:0, y2:0, stop:0\n"
"rgba(12,0,0, 255), stop:0.427447 rgba(16, 8, 8, 255), stop:1 rgba(4, 4, 4, 255));\n"
"font-family: Deledda Open;")
        self.verticalLayout_2 = QVBoxLayout(Dialog)
        self.verticalLayout_2.setObjectName(u"verticalLayout_2")
        self.verticalLayout = QVBoxLayout()
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.horizontalLayout.setSizeConstraint(QLayout.SizeConstraint.SetDefaultConstraint)
        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout.addItem(self.horizontalSpacer)

        self.label_target_title = QLabel(Dialog)
        self.label_target_title.setObjectName(u"label_target_title")
        sizePolicy1 = QSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        sizePolicy1.setHorizontalStretch(0)
        sizePolicy1.setVerticalStretch(0)
        sizePolicy1.setHeightForWidth(self.label_target_title.sizePolicy().hasHeightForWidth())
        self.label_target_title.setSizePolicy(sizePolicy1)
        font = QFont()
        font.setFamilies([u"Deledda Open"])
        font.setPointSize(20)
        self.label_target_title.setFont(font)
        self.label_target_title.setStyleSheet(u"color: rgba(255, 255, 255,255);")

        self.horizontalLayout.addWidget(self.label_target_title)

        self.horizontalSpacer_2 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout.addItem(self.horizontalSpacer_2)


        self.verticalLayout.addLayout(self.horizontalLayout)

        self.box_target_processes = QComboBox(Dialog)
        self.box_target_processes.setObjectName(u"box_target_processes")
        sizePolicy1.setHeightForWidth(self.box_target_processes.sizePolicy().hasHeightForWidth())
        self.box_target_processes.setSizePolicy(sizePolicy1)
        self.box_target_processes.setMaximumSize(QSize(640, 16777215))
        font1 = QFont()
        font1.setFamilies([u"Deledda Open"])
        font1.setPointSize(14)
        self.box_target_processes.setFont(font1)
        self.box_target_processes.setStyleSheet(u"QComboBox {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"color: rgba(232, 234, 237, 255);\n"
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

        self.verticalLayout.addWidget(self.box_target_processes)

        self.le_target_name = QLineEdit(Dialog)
        self.le_target_name.setObjectName(u"le_target_name")
        self.le_target_name.setMaximumSize(QSize(640, 16777215))
        self.le_target_name.setFont(font1)
        self.le_target_name.setStyleSheet(u"QLineEdit {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"color: rgba(232, 234, 237, 255);\n"
"}\n"
"\n"
"QLineEdit:hover {\n"
"background-color: rgba(255, 255, 212,100);\n"
"}\n"
"\n"
"QLineEdit:pressed {\n"
"background-color: rgba(255, 255, 255,140);\n"
"}\n"
"\n"
"/* Input Text */\n"
"QLineEdit:editable {\n"
"color: rgba(232, 234, 237, 255);\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"}")

        self.verticalLayout.addWidget(self.le_target_name)

        self.le_target_hwnd = QLineEdit(Dialog)
        self.le_target_hwnd.setObjectName(u"le_target_hwnd")
        self.le_target_hwnd.setMaximumSize(QSize(640, 16777215))
        self.le_target_hwnd.setFont(font1)
        self.le_target_hwnd.setStyleSheet(u"QLineEdit {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"color: rgba(232, 234, 237, 255);\n"
"}\n"
"\n"
"QLineEdit:hover {\n"
"background-color: rgba(255, 255, 212,100);\n"
"}\n"
"\n"
"QLineEdit:pressed {\n"
"background-color: rgba(255, 255, 255,140);\n"
"}\n"
"\n"
"/* Input Text */\n"
"QLineEdit:editable {\n"
"color: rgba(232, 234, 237, 255);\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"}")

        self.verticalLayout.addWidget(self.le_target_hwnd)

        self.pushButton = QPushButton(Dialog)
        self.pushButton.setObjectName(u"pushButton")
        font2 = QFont()
        font2.setFamilies([u"Deledda Open"])
        font2.setPointSize(16)
        self.pushButton.setFont(font2)
        self.pushButton.setStyleSheet(u"QPushButton {\n"
"background-color: rgba(255, 255, 255,90);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"color: rgba(232, 234, 237, 255);\n"
"}\n"
"\n"
"QPushButton:hover {\n"
"background-color: rgba(255, 255, 212,100);\n"
"}\n"
"\n"
"QPushButton:pressed {\n"
"background-color: rgba(0, 255, 0,140);\n"
"}")

        self.verticalLayout.addWidget(self.pushButton)

        self.label_target_preview = QLabel(Dialog)
        self.label_target_preview.setObjectName(u"label_target_preview")
        sizePolicy1.setHeightForWidth(self.label_target_preview.sizePolicy().hasHeightForWidth())
        self.label_target_preview.setSizePolicy(sizePolicy1)
        self.label_target_preview.setMinimumSize(QSize(640, 360))
        self.label_target_preview.setMaximumSize(QSize(640, 360))
        font3 = QFont()
        font3.setFamilies([u"Deledda Open"])
        font3.setPointSize(15)
        font3.setItalic(False)
        self.label_target_preview.setFont(font3)
        self.label_target_preview.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.label_target_preview.setStyleSheet(u"color: rgba(255, 255, 255,255);\n"
"\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(232, 234, 237, 255);\n"
"\n"
"background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, stop:0 rgba(183, 120, 120, 155), stop:1 rgba(92, 92, 92, 155));")
        self.label_target_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.verticalLayout.addWidget(self.label_target_preview)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.verticalLayout.addItem(self.verticalSpacer)


        self.verticalLayout_2.addLayout(self.verticalLayout)


        self.retranslateUi(Dialog)

        QMetaObject.connectSlotsByName(Dialog)
    # setupUi

    def retranslateUi(self, Dialog):
        Dialog.setWindowTitle(QCoreApplication.translate("Dialog", u"Target Selection", None))
        self.label_target_title.setText(QCoreApplication.translate("Dialog", u"Select Target:", None))
        self.pushButton.setText(QCoreApplication.translate("Dialog", u"Select", None))
        self.label_target_preview.setText(QCoreApplication.translate("Dialog", u"No Preview", None))
    # retranslateUi

