from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QEvent, QThread, QTimer, Qt, Slot
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QPlainTextEdit,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..core.config_manager import ConfigManager
from ..core.logger import AppLogger
from ..core.task_manager import ManualActionRequired, TaskManager
from .settings_dialog import SettingsDialog
from .styles import APP_STYLE
from .widgets import TaskTable
from .workers import CollectorWorker


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.project_root = Path(__file__).resolve().parents[1]
        self.config_manager = ConfigManager(self.project_root)
        self.config = self.config_manager.load_config()
        self.mapping = self.config_manager.load_mapping()
        self.worker_thread: QThread | None = None
        self.worker: CollectorWorker | None = None
        self.task_manager: TaskManager | None = None
        self.pending_collection: tuple[str, list[str]] | None = None
        self.login_poll_attempts = 0
        self.login_poll_timer = QTimer(self)
        self.login_poll_timer.setInterval(3000)
        self.login_poll_timer.timeout.connect(self._poll_login_and_continue)
        self.logger = AppLogger(self.config_manager.user_dir / "logs" / "app.log", self.append_log)

        self.setWindowTitle("拼多多竞品资料采集助手")
        self.resize(920, 760)
        self._build_ui()
        self._load_config_to_ui()

    def _build_ui(self) -> None:
        root = QScrollArea()
        root.setWidgetResizable(True)
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(34, 30, 34, 30)
        layout.setSpacing(18)
        self.setStyleSheet(APP_STYLE)
        page.setStyleSheet(APP_STYLE)

        header_row = QHBoxLayout()
        title = QLabel("竞品资料采集")
        title.setObjectName("titleLabel")
        self.settings_btn = QPushButton("设置")
        self.settings_btn.setObjectName("ghostButton")
        self.settings_btn.clicked.connect(self.open_settings)
        header_row.addWidget(title)
        header_row.addStretch()
        header_row.addWidget(self.settings_btn)
        layout.addLayout(header_row)

        subtitle = QLabel("输入该品名称，粘贴商品链接或榜单链接，工具会自动识别、去重并生成资料。")
        subtitle.setObjectName("subtitleLabel")
        layout.addWidget(subtitle)

        self.template_edit = QLineEdit()
        self.output_edit = QLineEdit()
        self.max_concurrent_spin = QSpinBox()
        self.max_concurrent_spin.setRange(1, 4)
        self.rank_top_count_spin = QSpinBox()
        self.rank_top_count_spin.setRange(1, 5)

        self.form_panel = QFrame()
        self.form_panel.setObjectName("formPanel")
        input_layout = QVBoxLayout(self.form_panel)
        input_layout.setContentsMargins(26, 24, 26, 24)
        input_layout.setSpacing(12)

        name_label = QLabel("该品名称")
        name_label.setObjectName("fieldLabel")
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("例如：当归、枸杞、黄芪")
        self.name_edit.setMinimumHeight(44)
        self.name_edit.returnPressed.connect(self.start_collection)

        links_label = QLabel("竞品链接")
        links_label.setObjectName("fieldLabel")
        links_hint = QLabel("支持商品详情页链接或榜单链接；榜单链接会自动提取前 N 名，N 在右上角设置里调整。")
        links_hint.setObjectName("sectionHint")
        self.links_edit = QPlainTextEdit()
        self.links_edit.setMinimumHeight(220)
        self.links_edit.installEventFilter(self)
        self.links_edit.setPlaceholderText(
            "例如：https://mobile.yangkeduo.com/goods.html?ps=...\n"
            "或：https://mobile.yangkeduo.com/sjs_cat_rank_list.html?list_id=..."
        )
        input_layout.addWidget(name_label)
        input_layout.addWidget(self.name_edit)
        input_layout.addSpacing(6)
        input_layout.addWidget(links_label)
        input_layout.addWidget(links_hint)
        input_layout.addWidget(self.links_edit)
        action_row = QHBoxLayout()
        self.start_btn = QPushButton("获取资料")
        self.start_btn.setObjectName("primaryButton")
        self.start_btn.setMinimumHeight(44)
        self.start_btn.setDefault(True)
        self.start_btn.clicked.connect(self.start_collection)
        action_row.addStretch()
        action_row.addWidget(self.start_btn)
        input_layout.addLayout(action_row)
        layout.addWidget(self.form_panel)

        self.progress_panel = QFrame()
        self.progress_panel.setObjectName("progressPanel")
        progress_layout = QVBoxLayout(self.progress_panel)
        progress_layout.setContentsMargins(20, 18, 20, 20)
        progress_layout.setSpacing(12)
        progress_title = QLabel("采集进度")
        progress_title.setObjectName("fieldLabel")
        self.task_table = TaskTable()
        self.log_edit = QPlainTextEdit()
        self.log_edit.setReadOnly(True)
        self.log_edit.setMinimumHeight(120)
        progress_action_row = QHBoxLayout()
        self.back_btn = QPushButton("返回修改")
        self.pause_btn = QPushButton("暂停")
        self.resume_btn = QPushButton("继续")
        self.stop_btn = QPushButton("停止")
        for button in (self.back_btn, self.pause_btn, self.resume_btn, self.stop_btn):
            button.setObjectName("secondaryButton")
        self.back_btn.clicked.connect(self.show_input_panel)
        self.pause_btn.clicked.connect(self.pause_collection)
        self.resume_btn.clicked.connect(self.resume_collection)
        self.stop_btn.clicked.connect(self.stop_collection)
        self.back_btn.setVisible(False)
        progress_action_row.addStretch()
        progress_action_row.addWidget(self.back_btn)
        progress_action_row.addWidget(self.pause_btn)
        progress_action_row.addWidget(self.resume_btn)
        progress_action_row.addWidget(self.stop_btn)
        progress_layout.addWidget(progress_title)
        progress_layout.addWidget(self.task_table)
        progress_layout.addWidget(self.log_edit)
        progress_layout.addLayout(progress_action_row)
        self.progress_panel.setVisible(False)
        layout.addWidget(self.progress_panel, stretch=1)

        layout.addStretch()
        root.setWidget(page)
        self.setCentralWidget(root)

    def _load_config_to_ui(self) -> None:
        self.template_edit.setText(self.config.get("excel_template_path", ""))
        self.output_edit.setText(self.config.get("output_dir", "采集结果"))
        self.max_concurrent_spin.setValue(int(self.config.get("max_concurrent_tasks", 4) or 4))
        self.rank_top_count_spin.setValue(int(self.config.get("rank_top_count", 4) or 4))

    def _save_ui_config(self) -> None:
        self.config["excel_template_path"] = self.template_edit.text().strip()
        self.config["output_dir"] = self.output_edit.text().strip() or "采集结果"
        self.config["max_concurrent_tasks"] = self.max_concurrent_spin.value()
        self.config["rank_top_count"] = self.rank_top_count_spin.value()
        self.config_manager.save_config(self.config)

    def _create_manager(self) -> TaskManager:
        self._save_ui_config()
        if self.task_manager is None:
            self.task_manager = TaskManager(
                self.config,
                self.mapping,
                self.config_manager.user_dir,
                self.logger,
            )
        else:
            self.task_manager.config = self.config
            self.task_manager.mapping = self.mapping
        return self.task_manager

    @Slot()
    def open_settings(self) -> None:
        self._save_ui_config()
        dialog = SettingsDialog(self)
        dialog.exec()
        self._save_ui_config()

    def _reset_manager_for_worker_thread(self) -> TaskManager:
        if self.task_manager is not None:
            try:
                self.task_manager.close_browser()
                self.append_log("已关闭登录/检查用浏览器，后台采集将复用同一个登录状态目录重新打开浏览器。")
            except Exception as exc:
                self.append_log(f"关闭旧浏览器时出现提示：{exc}")
        self.task_manager = None
        return self._create_manager()

    @Slot()
    def open_login_browser(self) -> None:
        try:
            manager = self._create_manager()
            manager.open_login_browser()
            self.append_log("登录浏览器已打开，请手动完成登录。")
        except Exception as exc:
            QMessageBox.critical(self, "错误", str(exc))

    @Slot()
    def check_login_status(self) -> None:
        try:
            manager = self._create_manager()
            ok, message = manager.check_login_status()
            QMessageBox.information(self, "登录状态", "看起来可继续采集。" if ok else message)
        except Exception as exc:
            QMessageBox.critical(self, "错误", str(exc))

    @Slot()
    def start_collection(self) -> None:
        self.start_collection_from_quick_input(self.name_edit.text(), self.links_edit.toPlainText())

    def eventFilter(self, watched, event) -> bool:
        if watched is self.links_edit and event.type() == QEvent.Type.KeyPress:
            is_enter = event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
            wants_new_line = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
            if is_enter and not wants_new_line:
                if self.start_btn.isEnabled():
                    self.start_collection()
                return True
        return super().eventFilter(watched, event)

    def start_collection_from_quick_input(self, competitor_name: str, links_text: str) -> None:
        parser_manager = self._create_manager()
        links = parser_manager.parse_links(links_text)
        if not competitor_name.strip():
            QMessageBox.warning(self, "提示", "该品名称不能为空。")
            return
        if not links:
            QMessageBox.warning(self, "提示", "没有有效的拼多多商品链接。")
            return
        ok, message = self._check_login_status(parser_manager)
        if not ok:
            self._open_login_then_continue(competitor_name.strip(), links, message)
            return
        self._expand_and_start_collection(competitor_name.strip(), links)

    def _check_login_status(self, manager: TaskManager, use_existing_login_page: bool = False) -> tuple[bool, str]:
        try:
            return manager.check_login_status(use_existing_login_page)
        except Exception as exc:
            return False, f"登录状态检查失败：{exc}"

    def _open_login_then_continue(self, competitor_name: str, links: list[str], reason: str) -> None:
        self.pending_collection = (competitor_name, links)
        self.login_poll_attempts = 0
        self.start_btn.setEnabled(False)
        self.append_log(f"需要登录或人工验证：{reason}")
        self.append_log("正在自动打开登录浏览器。登录完成后，工具会自动继续获取资料。")
        try:
            if self.task_manager is not None:
                try:
                    self.task_manager.close_browser()
                except Exception as exc:
                    self.append_log(f"重置登录浏览器时出现提示：{exc}")
            self.task_manager = None
            manager = self._create_manager()
            manager.open_login_browser()
        except Exception as exc:
            self.start_btn.setEnabled(True)
            self.pending_collection = None
            QMessageBox.critical(self, "登录浏览器打开失败", str(exc))
            return
        if not self.login_poll_timer.isActive():
            self.login_poll_timer.start()

    @Slot()
    def _poll_login_and_continue(self) -> None:
        if not self.pending_collection:
            self.login_poll_timer.stop()
            self.start_btn.setEnabled(True)
            return
        self.login_poll_attempts += 1
        manager = self._create_manager()
        ok, message = self._check_login_status(manager, use_existing_login_page=True)
        if not ok:
            if self.login_poll_attempts % 5 == 0:
                self.append_log(f"仍在等待登录或验证完成：{message}")
            return
        self.login_poll_timer.stop()
        competitor_name, links = self.pending_collection
        self.pending_collection = None
        self.append_log("登录状态已确认，正在自动继续获取资料。")
        self._expand_and_start_collection(competitor_name, links)

    def _expand_and_start_collection(self, competitor_name: str, links: list[str]) -> None:
        parser_manager = self._create_manager()
        try:
            targets = parser_manager.expand_rank_links(links, self.rank_top_count_spin.value())
        except ManualActionRequired as exc:
            self._open_login_then_continue(competitor_name, links, str(exc))
            return
        except Exception as exc:
            self.start_btn.setEnabled(True)
            QMessageBox.warning(self, "榜单解析失败", str(exc))
            return
        if len(targets) > 5:
            self.start_btn.setEnabled(True)
            QMessageBox.warning(self, "提示", "最多支持 5 个竞品任务，请删掉多余链接或把榜单数量调小。")
            return
        self.links_edit.setPlainText("\n".join(target["url"] for target in targets))
        for target in targets:
            if target.get("source") == "rank_list":
                self.append_log(
                    f"榜单第{target.get('rank')}名：{target.get('rank_goods_name')} | 日销：{target.get('daily_sales_text')}"
                )
        self._start_collection(targets, competitor_name)

    def _start_collection(self, links: list[str] | list[dict], competitor_name: str) -> None:
        manager = self._reset_manager_for_worker_thread()
        self.form_panel.setVisible(False)
        self.progress_panel.setVisible(True)
        self.back_btn.setVisible(False)
        self.pause_btn.setVisible(True)
        self.resume_btn.setVisible(True)
        self.stop_btn.setVisible(True)
        self.task_table.reset_tasks(links)
        self.start_btn.setEnabled(False)

        self.worker_thread = QThread()
        self.worker = CollectorWorker(manager, links, competitor_name)
        manager.on_task_update = self.worker.task_updated.emit
        manager.on_batch_created = self.worker.batch_created.emit
        self.worker.moveToThread(self.worker_thread)
        self.worker_thread.started.connect(self.worker.run)
        self.worker.log.connect(self.append_log)
        self.worker.task_updated.connect(self.task_table.update_task)
        self.worker.batch_created.connect(lambda path: self.append_log(f"批次目录：{path}"))
        self.worker.failed.connect(lambda msg: QMessageBox.critical(self, "采集失败", msg))
        self.worker.finished.connect(self._worker_finished)
        self.worker_thread.start()

    @Slot()
    def pause_collection(self) -> None:
        if self.task_manager:
            self.task_manager.request_pause()
            self.append_log("已请求暂停。")

    @Slot()
    def resume_collection(self) -> None:
        if self.task_manager:
            self.task_manager.resume()
            self.append_log("已继续采集。")

    @Slot()
    def stop_collection(self) -> None:
        if self.task_manager:
            self.task_manager.request_stop()
            self.append_log("已请求停止。")

    @Slot()
    def _worker_finished(self) -> None:
        self.start_btn.setEnabled(True)
        self.back_btn.setVisible(True)
        self.pause_btn.setVisible(False)
        self.resume_btn.setVisible(False)
        self.stop_btn.setVisible(False)
        if self.worker_thread:
            self.worker_thread.quit()
            self.worker_thread.wait()
        self.worker_thread = None
        self.worker = None
        self.append_log("任务线程已结束。")

    @Slot()
    def show_input_panel(self) -> None:
        self.progress_panel.setVisible(False)
        self.form_panel.setVisible(True)

    @Slot(str)
    def append_log(self, message: str) -> None:
        if hasattr(self, "log_edit"):
            self.log_edit.appendPlainText(message)


def run_app() -> int:
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()
