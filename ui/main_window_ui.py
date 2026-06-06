# -*- coding: utf-8 -*-

# Form implementation generated from reading ui file 'ui/main_window.ui'
# Created by: pyuic5 compatible handoff file

from PyQt5 import QtCore, QtWidgets


class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        MainWindow.setObjectName("MainWindow")
        MainWindow.resize(1320, 840)
        self.centralwidget = QtWidgets.QWidget(MainWindow)
        self.horizontalLayout = QtWidgets.QHBoxLayout(self.centralwidget)

        self.leftLayout = QtWidgets.QVBoxLayout()
        self.videoLabel = QtWidgets.QLabel(self.centralwidget)
        self.videoLabel.setMinimumSize(QtCore.QSize(820, 520))
        self.videoLabel.setAlignment(QtCore.Qt.AlignCenter)
        self.videoLabel.setStyleSheet("background:#101820;color:#dbeafe;border-radius:12px;font-size:22px;")
        self.leftLayout.addWidget(self.videoLabel)

        self.buttonLayout = QtWidgets.QHBoxLayout()
        self.loadModelButton = QtWidgets.QPushButton(self.centralwidget)
        self.imageButton = QtWidgets.QPushButton(self.centralwidget)
        self.batchButton = QtWidgets.QPushButton(self.centralwidget)
        self.videoButton = QtWidgets.QPushButton(self.centralwidget)
        self.cameraButton = QtWidgets.QPushButton(self.centralwidget)
        self.stopButton = QtWidgets.QPushButton(self.centralwidget)
        self.exportButton = QtWidgets.QPushButton(self.centralwidget)
        self.buttonLayout.addWidget(self.loadModelButton)
        self.buttonLayout.addWidget(self.imageButton)
        self.buttonLayout.addWidget(self.batchButton)
        self.buttonLayout.addWidget(self.videoButton)
        self.buttonLayout.addWidget(self.cameraButton)
        self.buttonLayout.addWidget(self.stopButton)
        self.buttonLayout.addWidget(self.exportButton)
        self.leftLayout.addLayout(self.buttonLayout)

        self.resultTable = QtWidgets.QTableWidget(self.centralwidget)
        self.resultTable.setColumnCount(5)
        self.resultTable.setHorizontalHeaderLabels(["缺陷类型", "置信度", "数量", "严重等级", "质检结论"])
        self.resultTable.horizontalHeader().setStretchLastSection(True)
        self.leftLayout.addWidget(self.resultTable)
        self.horizontalLayout.addLayout(self.leftLayout, 3)

        self.rightLayout = QtWidgets.QVBoxLayout()
        self.titleLabel = QtWidgets.QLabel(self.centralwidget)
        self.statusLabel = QtWidgets.QLabel(self.centralwidget)
        self.alertLabel = QtWidgets.QLabel(self.centralwidget)
        self.scoreLabel = QtWidgets.QLabel(self.centralwidget)
        self.rateLabel = QtWidgets.QLabel(self.centralwidget)
        self.catalogText = QtWidgets.QTextEdit(self.centralwidget)
        self.catalogText.setReadOnly(True)
        self.rightLayout.addWidget(self.titleLabel)
        self.rightLayout.addWidget(self.statusLabel)
        self.rightLayout.addWidget(self.alertLabel)
        self.rightLayout.addWidget(self.scoreLabel)
        self.rightLayout.addWidget(self.rateLabel)
        self.rightLayout.addWidget(self.catalogText)

        self.searchLayout = QtWidgets.QHBoxLayout()
        self.searchEdit = QtWidgets.QLineEdit(self.centralwidget)
        self.refreshButton = QtWidgets.QPushButton(self.centralwidget)
        self.searchLayout.addWidget(self.searchEdit)
        self.searchLayout.addWidget(self.refreshButton)
        self.rightLayout.addLayout(self.searchLayout)

        self.historyTable = QtWidgets.QTableWidget(self.centralwidget)
        self.statsTable = QtWidgets.QTableWidget(self.centralwidget)
        self.rightLayout.addWidget(self.historyTable)
        self.rightLayout.addWidget(self.statsTable)
        self.horizontalLayout.addLayout(self.rightLayout, 2)

        MainWindow.setCentralWidget(self.centralwidget)
        self.retranslateUi(MainWindow)
        QtCore.QMetaObject.connectSlotsByName(MainWindow)

    def retranslateUi(self, MainWindow):
        _translate = QtCore.QCoreApplication.translate
        MainWindow.setWindowTitle(_translate("MainWindow", "PCB 缺陷检测与质量评估系统"))
        self.videoLabel.setText(_translate("MainWindow", "等待加载 PCB 图片、批量目录、视频或摄像头"))
        self.loadModelButton.setText(_translate("MainWindow", "加载模型"))
        self.imageButton.setText(_translate("MainWindow", "单图质检"))
        self.batchButton.setText(_translate("MainWindow", "批量质检"))
        self.videoButton.setText(_translate("MainWindow", "视频检测"))
        self.cameraButton.setText(_translate("MainWindow", "工业相机/摄像头"))
        self.stopButton.setText(_translate("MainWindow", "停止"))
        self.exportButton.setText(_translate("MainWindow", "导出报告"))
        self.titleLabel.setText(_translate("MainWindow", "PCB 工业质检面板"))
        self.statusLabel.setText(_translate("MainWindow", "模型状态：演示模式"))
        self.alertLabel.setText(_translate("MainWindow", "告警：暂无"))
        self.scoreLabel.setText(_translate("MainWindow", "质检评分：100 / 合格"))
        self.rateLabel.setText(_translate("MainWindow", "历史合格率：0.0%"))
        self.catalogText.setText(_translate("MainWindow", "缺陷知识卡和维修建议将在这里显示。"))
        self.searchEdit.setPlaceholderText(_translate("MainWindow", "按缺陷、来源或结论筛选历史"))
        self.refreshButton.setText(_translate("MainWindow", "刷新"))
