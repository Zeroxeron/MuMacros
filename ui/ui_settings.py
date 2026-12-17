# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'ui_settings.ui'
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
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QGridLayout,
    QHBoxLayout, QLabel, QPushButton, QRadioButton,
    QSizePolicy, QSpacerItem, QVBoxLayout, QWidget)
import resources_rc

class Ui_Dialog(object):
    def setupUi(self, Dialog):
        if not Dialog.objectName():
            Dialog.setObjectName(u"Dialog")
        Dialog.resize(313, 325)
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(Dialog.sizePolicy().hasHeightForWidth())
        Dialog.setSizePolicy(sizePolicy)
        Dialog.setMaximumSize(QSize(313, 325))
        Dialog.setStyleSheet(u"background-color: qlineargradient(spread:pad, x1:1, y1:1, x2:0, y2:0, stop:0\n"
"rgba(12,0,0, 255), stop:0.427447 rgba(16, 8, 8, 255), stop:1 rgba(4, 4, 4, 255));\n"
"font-family: Deledda Open;")
        self.verticalLayout = QVBoxLayout(Dialog)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout.addItem(self.horizontalSpacer)

        self.label_group_keybinds = QLabel(Dialog)
        self.label_group_keybinds.setObjectName(u"label_group_keybinds")
        sizePolicy.setHeightForWidth(self.label_group_keybinds.sizePolicy().hasHeightForWidth())
        self.label_group_keybinds.setSizePolicy(sizePolicy)
        font = QFont()
        font.setFamilies([u"Deledda Open"])
        font.setPointSize(20)
        self.label_group_keybinds.setFont(font)
        self.label_group_keybinds.setStyleSheet(u"color: rgba(195, 195, 195,255);\n"
"color-background: rgba(0, 0, 0, 0);")

        self.horizontalLayout.addWidget(self.label_group_keybinds)

        self.horizontalSpacer_2 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout.addItem(self.horizontalSpacer_2)


        self.verticalLayout.addLayout(self.horizontalLayout)

        self.gridLayout = QGridLayout()
        self.gridLayout.setObjectName(u"gridLayout")
        self.label_settings_capture = QLabel(Dialog)
        self.label_settings_capture.setObjectName(u"label_settings_capture")
        font1 = QFont()
        font1.setFamilies([u"Deledda Open"])
        font1.setPointSize(16)
        self.label_settings_capture.setFont(font1)
        self.label_settings_capture.setStyleSheet(u"color: rgba(255, 255, 255,255);\n"
"color-background: rgba(0, 0, 0, 0);")

        self.gridLayout.addWidget(self.label_settings_capture, 0, 0, 1, 1)

        self.label_settings_macro = QLabel(Dialog)
        self.label_settings_macro.setObjectName(u"label_settings_macro")
        self.label_settings_macro.setFont(font1)
        self.label_settings_macro.setStyleSheet(u"color: rgba(255, 255, 255,255);\n"
"color-background: rgba(0, 0, 0, 0);")

        self.gridLayout.addWidget(self.label_settings_macro, 1, 0, 1, 1)

        self.btn_settings_key_capture = QPushButton(Dialog)
        self.btn_settings_key_capture.setObjectName(u"btn_settings_key_capture")
        sizePolicy.setHeightForWidth(self.btn_settings_key_capture.sizePolicy().hasHeightForWidth())
        self.btn_settings_key_capture.setSizePolicy(sizePolicy)
        self.btn_settings_key_capture.setMinimumSize(QSize(70, 0))
        self.btn_settings_key_capture.setFont(font1)
        self.btn_settings_key_capture.setStyleSheet(u"QPushButton {\n"
"background-color: rgba(255, 255, 255,90);\n"
"color: rgba(232, 234, 237, 255);\n"
"border-radius: 8px;\n"
"border: 2px solid ;\n"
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
"background-color: rgba(255, 255, 0,120);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(255, 255, 0, 255);\n"
"}\n"
"\n"
"QPushButton:unchecked {\n"
"background-color: rgba(255, 255, 255,30);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(255, 255, 255, 30);\n"
"}")
        self.btn_settings_key_capture.setIconSize(QSize(20, 20))
        self.btn_settings_key_capture.setCheckable(True)

        self.gridLayout.addWidget(self.btn_settings_key_capture, 0, 1, 1, 1)

        self.btn_settings_key_macro = QPushButton(Dialog)
        self.btn_settings_key_macro.setObjectName(u"btn_settings_key_macro")
        sizePolicy.setHeightForWidth(self.btn_settings_key_macro.sizePolicy().hasHeightForWidth())
        self.btn_settings_key_macro.setSizePolicy(sizePolicy)
        self.btn_settings_key_macro.setMinimumSize(QSize(70, 0))
        self.btn_settings_key_macro.setFont(font1)
        self.btn_settings_key_macro.setStyleSheet(u"QPushButton {\n"
"background-color: rgba(255, 255, 255,90);\n"
"color: rgba(232, 234, 237, 255);\n"
"border-radius: 8px;\n"
"border: 2px solid ;\n"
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
"background-color: rgba(255, 255, 0,120);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(255, 255, 0, 255);\n"
"}\n"
"\n"
"QPushButton:unchecked {\n"
"background-color: rgba(255, 255, 255,30);\n"
"border-radius: 8px;\n"
"border: 2px solid rgba(255, 255, 255, 30);\n"
"}")
        self.btn_settings_key_macro.setCheckable(True)

        self.gridLayout.addWidget(self.btn_settings_key_macro, 1, 1, 1, 1)


        self.verticalLayout.addLayout(self.gridLayout)

        self.horizontalLayout_2 = QHBoxLayout()
        self.horizontalLayout_2.setObjectName(u"horizontalLayout_2")
        self.horizontalSpacer_3 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_2.addItem(self.horizontalSpacer_3)

        self.label_group_advanced = QLabel(Dialog)
        self.label_group_advanced.setObjectName(u"label_group_advanced")
        sizePolicy.setHeightForWidth(self.label_group_advanced.sizePolicy().hasHeightForWidth())
        self.label_group_advanced.setSizePolicy(sizePolicy)
        self.label_group_advanced.setFont(font)
        self.label_group_advanced.setStyleSheet(u"color: rgba(195, 195, 195,255);\n"
"color-background: rgba(0, 0, 0, 0);")

        self.horizontalLayout_2.addWidget(self.label_group_advanced)

        self.horizontalSpacer_4 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_2.addItem(self.horizontalSpacer_4)


        self.verticalLayout.addLayout(self.horizontalLayout_2)

        self.gridLayout_2 = QGridLayout()
        self.gridLayout_2.setObjectName(u"gridLayout_2")
        self.o_update_live = QRadioButton(Dialog)
        self.o_update_live.setObjectName(u"o_update_live")
        self.o_update_live.setChecked(True)

        self.gridLayout_2.addWidget(self.o_update_live, 0, 1, 1, 1)

        self.label_input_mouse_sampling = QLabel(Dialog)
        self.label_input_mouse_sampling.setObjectName(u"label_input_mouse_sampling")
        self.label_input_mouse_sampling.setFont(font1)
        self.label_input_mouse_sampling.setStyleSheet(u"color: rgba(255, 255, 255,255);\n"
"color-background: rgba(0, 0, 0, 0);")

        self.gridLayout_2.addWidget(self.label_input_mouse_sampling, 3, 0, 1, 1)

        self.box_mouse_sampling = QComboBox(Dialog)
        self.box_mouse_sampling.addItem("")
        self.box_mouse_sampling.addItem("")
        self.box_mouse_sampling.addItem("")
        self.box_mouse_sampling.setObjectName(u"box_mouse_sampling")
        self.box_mouse_sampling.setMinimumSize(QSize(140, 0))
        self.box_mouse_sampling.setStyleSheet(u"QComboBox {\n"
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

        self.gridLayout_2.addWidget(self.box_mouse_sampling, 3, 1, 1, 1)

        self.box_save_format = QComboBox(Dialog)
        self.box_save_format.addItem("")
        self.box_save_format.addItem("")
        self.box_save_format.addItem("")
        self.box_save_format.setObjectName(u"box_save_format")
        self.box_save_format.setMinimumSize(QSize(140, 0))
        self.box_save_format.setStyleSheet(u"QComboBox {\n"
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

        self.gridLayout_2.addWidget(self.box_save_format, 1, 1, 1, 1)

        self.label_save_format = QLabel(Dialog)
        self.label_save_format.setObjectName(u"label_save_format")
        self.label_save_format.setFont(font1)
        self.label_save_format.setStyleSheet(u"color: rgba(255, 255, 255,255);\n"
"color-background: rgba(0, 0, 0, 0);")

        self.gridLayout_2.addWidget(self.label_save_format, 1, 0, 1, 1)

        self.label_settings_upd_live = QLabel(Dialog)
        self.label_settings_upd_live.setObjectName(u"label_settings_upd_live")
        self.label_settings_upd_live.setFont(font1)
        self.label_settings_upd_live.setStyleSheet(u"color: rgba(255, 255, 255,255);\n"
"color-background: rgba(0, 0, 0, 0);")

        self.gridLayout_2.addWidget(self.label_settings_upd_live, 0, 0, 1, 1)

        self.label_input_sender = QLabel(Dialog)
        self.label_input_sender.setObjectName(u"label_input_sender")
        self.label_input_sender.setFont(font1)
        self.label_input_sender.setStyleSheet(u"color: rgba(255, 255, 255,255);\n"
"color-background: rgba(0, 0, 0, 0);")

        self.gridLayout_2.addWidget(self.label_input_sender, 4, 0, 1, 1)

        self.box_input_sender = QComboBox(Dialog)
        self.box_input_sender.addItem("")
        self.box_input_sender.setObjectName(u"box_input_sender")
        self.box_input_sender.setMinimumSize(QSize(140, 0))
        self.box_input_sender.setStyleSheet(u"QComboBox {\n"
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

        self.gridLayout_2.addWidget(self.box_input_sender, 4, 1, 1, 1)


        self.verticalLayout.addLayout(self.gridLayout_2)

        self.label_settings_idk = QLabel(Dialog)
        self.label_settings_idk.setObjectName(u"label_settings_idk")
        self.label_settings_idk.setFont(font1)
        self.label_settings_idk.setStyleSheet(u"color: rgba(255, 255, 255,255);\n"
"color-background: rgba(0, 0, 0, 0);")

        self.verticalLayout.addWidget(self.label_settings_idk)

        self.label_settings_version = QLabel(Dialog)
        self.label_settings_version.setObjectName(u"label_settings_version")
        self.label_settings_version.setFont(font1)
        self.label_settings_version.setStyleSheet(u"background-color: rgba(0, 0, 0, 0);\n"
"color: rgba(255, 255, 255,140);")
        self.label_settings_version.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.verticalLayout.addWidget(self.label_settings_version)


        self.retranslateUi(Dialog)

        QMetaObject.connectSlotsByName(Dialog)
    # setupUi

    def retranslateUi(self, Dialog):
        Dialog.setWindowTitle(QCoreApplication.translate("Dialog", u"Settings", None))
        self.label_group_keybinds.setText(QCoreApplication.translate("Dialog", u"Keybinds", None))
        self.label_settings_capture.setText(QCoreApplication.translate("Dialog", u"Toggle Capture", None))
        self.label_settings_macro.setText(QCoreApplication.translate("Dialog", u"Toggle Macro", None))
        self.btn_settings_key_capture.setText(QCoreApplication.translate("Dialog", u"K", None))
        self.btn_settings_key_macro.setText(QCoreApplication.translate("Dialog", u"/", None))
        self.label_group_advanced.setText(QCoreApplication.translate("Dialog", u"Advanced", None))
        self.o_update_live.setText(QCoreApplication.translate("Dialog", u"RadioButton", None))
        self.label_input_mouse_sampling.setText(QCoreApplication.translate("Dialog", u"Mouse sampling", None))
        self.box_mouse_sampling.setItemText(0, QCoreApplication.translate("Dialog", u"all", None))
        self.box_mouse_sampling.setItemText(1, QCoreApplication.translate("Dialog", u"balanced", None))
        self.box_mouse_sampling.setItemText(2, QCoreApplication.translate("Dialog", u"reduced", None))

        self.box_save_format.setItemText(0, QCoreApplication.translate("Dialog", u".mmz", None))
        self.box_save_format.setItemText(1, QCoreApplication.translate("Dialog", u".json", None))
        self.box_save_format.setItemText(2, QCoreApplication.translate("Dialog", u".csv", None))

        self.label_save_format.setText(QCoreApplication.translate("Dialog", u"Save format", None))
        self.label_settings_upd_live.setText(QCoreApplication.translate("Dialog", u"Update live", None))
        self.label_input_sender.setText(QCoreApplication.translate("Dialog", u"Input sender", None))
        self.box_input_sender.setItemText(0, QCoreApplication.translate("Dialog", u"pynput", None))

        self.label_settings_idk.setText(QCoreApplication.translate("Dialog", u"More soon...", None))
        self.label_settings_version.setText(QCoreApplication.translate("Dialog", u"MuMacros", None))
    # retranslateUi

