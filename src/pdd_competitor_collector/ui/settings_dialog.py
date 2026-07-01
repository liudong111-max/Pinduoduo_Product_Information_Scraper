from __future__ import annotations

from typing import Protocol

from PySide6.QtCore import Slot
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)


class SettingsHost(Protocol):
    template_edit: QLineEdit
    output_edit: QLineEdit
    max_concurrent_spin: QSpinBox
    rank_top_count_spin: QSpinBox

    def open_login_browser(self) -> None: ...

    def check_login_status(self) -> None: ...

    def _save_ui_config(self) -> None: ...


class SettingsDialog(QDialog):
    def __init__(self, parent: SettingsHost):
        super().__init__(parent)
        self.parent_window = parent
        self.setWindowTitle("设置")
        self.resize(720, 360)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(14)

        title = QLabel("设置")
        title.setObjectName("dialogTitle")
        hint = QLabel("登录、模板和保存位置这些低频配置都放在这里，首页只保留采集动作。")
        hint.setObjectName("mutedLabel")
        layout.addWidget(title)
        layout.addWidget(hint)

        login_group = QGroupBox("登录状态")
        login_layout = QHBoxLayout(login_group)
        self.open_login_btn = QPushButton("打开登录浏览器")
        self.check_login_btn = QPushButton("检查登录状态")
        self.open_login_btn.setObjectName("secondaryButton")
        self.check_login_btn.setObjectName("secondaryButton")
        self.open_login_btn.clicked.connect(self.parent_window.open_login_browser)
        self.check_login_btn.clicked.connect(self.parent_window.check_login_status)
        login_layout.addWidget(self.open_login_btn)
        login_layout.addWidget(self.check_login_btn)
        login_layout.addStretch()
        layout.addWidget(login_group)

        path_group = QGroupBox("文件设置")
        path_layout = QGridLayout(path_group)
        self.template_edit = QLineEdit(self.parent_window.template_edit.text())
        self.output_edit = QLineEdit(self.parent_window.output_edit.text())
        self.choose_template_btn = QPushButton("选择模板")
        self.choose_output_btn = QPushButton("选择保存目录")
        self.choose_template_btn.setObjectName("secondaryButton")
        self.choose_output_btn.setObjectName("secondaryButton")
        self.choose_template_btn.clicked.connect(self.choose_template)
        self.choose_output_btn.clicked.connect(self.choose_output)
        path_layout.addWidget(QLabel("公司 Excel 模板路径"), 0, 0)
        path_layout.addWidget(self.template_edit, 0, 1)
        path_layout.addWidget(self.choose_template_btn, 0, 2)
        path_layout.addWidget(QLabel("结果保存目录"), 1, 0)
        path_layout.addWidget(self.output_edit, 1, 1)
        path_layout.addWidget(self.choose_output_btn, 1, 2)
        layout.addWidget(path_group)

        rank_group = QGroupBox("采集参数")
        rank_layout = QHBoxLayout(rank_group)
        self.max_concurrent_spin = QSpinBox()
        self.max_concurrent_spin.setRange(1, 4)
        self.max_concurrent_spin.setValue(self.parent_window.max_concurrent_spin.value())
        self.rank_top_count_spin = QSpinBox()
        self.rank_top_count_spin.setRange(1, 5)
        self.rank_top_count_spin.setValue(self.parent_window.rank_top_count_spin.value())
        rank_layout.addWidget(QLabel("同时采集任务数"))
        rank_layout.addWidget(self.max_concurrent_spin)
        rank_layout.addSpacing(18)
        rank_layout.addWidget(QLabel("榜单前 N 名"))
        rank_layout.addWidget(self.rank_top_count_spin)
        rank_layout.addStretch()
        layout.addWidget(rank_group)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.apply_and_close)
        layout.addWidget(buttons)

    @Slot()
    def choose_template(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "选择 Excel 模板", "", "Excel Files (*.xlsx)")
        if path:
            self.template_edit.setText(path)

    @Slot()
    def choose_output(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "选择结果保存目录")
        if path:
            self.output_edit.setText(path)

    @Slot()
    def apply_and_close(self) -> None:
        self.parent_window.template_edit.setText(self.template_edit.text().strip())
        self.parent_window.output_edit.setText(self.output_edit.text().strip())
        self.parent_window.max_concurrent_spin.setValue(self.max_concurrent_spin.value())
        self.parent_window.rank_top_count_spin.setValue(self.rank_top_count_spin.value())
        self.parent_window._save_ui_config()
        self.close()
