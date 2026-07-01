from __future__ import annotations

import os
import subprocess
import threading
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright


LOGIN_HINTS = ["登录", "验证码", "滑块", "安全验证", "风险", "验证"]
AUTH_COOKIE_NAMES = {"pdd_user_id", "PDDAccessToken", "PASS_ID"}
DEFAULT_LOGIN_URL = (
    "https://mobile.yangkeduo.com/login.html?"
    "from=https%3A%2F%2Fmobile.yangkeduo.com%2Fpersonal.html%3Frefer_page_name%3Dindex"
    "%26refer_page_id%3D10002_1782782912309_edfljdpufr%26refer_page_sn%3D10002"
    "&refer_page_name=personal"
    "&refer_page_id=10001_1782783114654_zsn2ge1def"
    "&refer_page_sn=10001"
)


class BrowserManager:
    def __init__(self, user_data_dir: Path, logger=None, config: dict | None = None):
        self.user_data_dir = user_data_dir
        self.logger = logger
        self.config = config or {}
        self.browser_mode = self.config.get("browser_mode", "real_chrome_cdp")
        self.playwright: Playwright | None = None
        self.cdp_browser: Browser | None = None
        self.context: BrowserContext | None = None
        self.chrome_process: subprocess.Popen | None = None
        self.owner_thread_id: int | None = None
        self.login_page: Page | None = None

    def start(self) -> BrowserContext:
        current_thread_id = threading.get_ident()
        if self.context:
            if self.owner_thread_id != current_thread_id:
                raise RuntimeError("Playwright 浏览器上下文不能跨线程复用。请先关闭登录浏览器，再开始采集。")
            return self.context
        self.user_data_dir.mkdir(parents=True, exist_ok=True)
        self.playwright = sync_playwright().start()
        self.owner_thread_id = current_thread_id
        if self.browser_mode == "real_chrome_cdp":
            self.context = self._start_real_chrome_cdp()
        else:
            self.context = self._start_playwright_persistent()
        if self.logger:
            self.logger.info("浏览器已启动，请在打开的窗口中完成登录或人工验证。")
        return self.context

    def _start_playwright_persistent(self) -> BrowserContext:
        self.context = self.playwright.chromium.launch_persistent_context(
            user_data_dir=str(self.user_data_dir),
            headless=False,
            viewport={"width": 430, "height": 900},
        )
        return self.context

    def _start_real_chrome_cdp(self) -> BrowserContext:
        port = int(self.config.get("chrome_debug_port", 9222))
        if not self._is_debug_port_ready(port):
            chrome_path = self._find_chrome_exe()
            user_data_dir = Path(self.config.get("chrome_user_data_dir") or self._default_chrome_user_data_dir())
            user_data_dir.mkdir(parents=True, exist_ok=True)
            if self.logger:
                self.logger.info(f"正在启动真实 Chrome 调试端口 {port}。")
            args = [
                str(chrome_path),
                f"--remote-debugging-port={port}",
                f"--user-data-dir={user_data_dir}",
                "--no-first-run",
                "--no-default-browser-check",
                "about:blank",
            ]
            self.chrome_process = subprocess.Popen(args)
            self._wait_for_debug_port(port)
            if not self._is_debug_port_ready(port):
                if self.config.get("auto_restart_chrome_for_cdp", True):
                    if self.logger:
                        self.logger.info("真实 Chrome 调试端口未启动，正在关闭普通 Chrome 并重开调试模式。")
                    self._stop_existing_chrome()
                    self.chrome_process = subprocess.Popen(args)
                    self._wait_for_debug_port(port)
                if not self._is_debug_port_ready(port):
                    raise RuntimeError(
                        "真实 Chrome 调试端口没有启动。请先关闭已打开的 Chrome，再重新打开本工具，"
                        "或手动用 --remote-debugging-port=9222 启动 Chrome。"
                    )
        else:
            if self.logger:
                self.logger.info(f"已连接到真实 Chrome 调试端口 {port}。")

        self.cdp_browser = self.playwright.chromium.connect_over_cdp(f"http://127.0.0.1:{port}")
        if self.cdp_browser.contexts:
            return self.cdp_browser.contexts[0]
        return self.cdp_browser.new_context(viewport={"width": 430, "height": 900})

    def _wait_for_debug_port(self, port: int) -> None:
        deadline = time.time() + 15
        while time.time() < deadline:
            if self._is_debug_port_ready(port):
                break
            time.sleep(0.5)

    def _is_debug_port_ready(self, port: int) -> bool:
        try:
            with urlopen(f"http://127.0.0.1:{port}/json/version", timeout=2) as response:
                return response.status == 200
        except Exception:
            return False

    def _find_chrome_exe(self) -> Path:
        explicit = self.config.get("chrome_exe_path")
        local_app_data = os.environ.get("LOCALAPPDATA", "")
        candidates = [
            explicit,
            str(Path(local_app_data) / "Google" / "Chrome" / "Application" / "chrome.exe") if local_app_data else "",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        ]
        for candidate in candidates:
            if candidate and Path(candidate).exists():
                return Path(candidate)
        raise FileNotFoundError("找不到 chrome.exe，请在设置里配置 chrome_exe_path。")

    def _default_chrome_user_data_dir(self) -> str:
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            return str(Path(local_app_data) / "Google" / "Chrome" / "User Data")
        return str(Path.home() / "AppData" / "Local" / "Google" / "Chrome" / "User Data")

    def _stop_existing_chrome(self) -> None:
        try:
            subprocess.run(
                ["taskkill", "/IM", "chrome.exe", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            time.sleep(2)
        except Exception as exc:
            if self.logger:
                self.logger.error(f"关闭现有 Chrome 失败：{exc}")

    def open_login_browser(self) -> None:
        context = self.start()
        page = self._get_login_page(context)
        page.goto(self.config.get("login_url") or DEFAULT_LOGIN_URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(1000)
        page.bring_to_front()
        self.login_page = page

    def open_product_page(self, url: str) -> Page:
        context = self.start()
        page = context.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(3000)
        return page

    def check_login_status(self, use_existing_login_page: bool = False) -> tuple[bool, str]:
        context = self.start()
        page = None
        close_after_check = False
        if use_existing_login_page:
            if self.has_login_cookie():
                return True, ""
            if self.login_page is not None and not self.login_page.is_closed():
                return False, "等待用户在已打开的登录页完成登录或验证。"
        if page is None:
            page = context.new_page()
            close_after_check = True
            page.goto("https://mobile.yangkeduo.com/", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(1500)
        status = self.detect_manual_action_required(page)
        if close_after_check:
            page.close()
        return (not status[0], status[1])

    def has_login_cookie(self) -> bool:
        context = self.start()
        try:
            cookies = context.cookies("https://mobile.yangkeduo.com/")
        except Exception:
            return False
        cookie_names = {cookie.get("name", "") for cookie in cookies}
        return bool(cookie_names & AUTH_COOKIE_NAMES)

    def _get_login_page(self, context: BrowserContext) -> Page:
        if self.login_page is not None and not self.login_page.is_closed():
            return self.login_page
        for page in context.pages:
            if page.is_closed():
                continue
            if page.url == "about:blank" or "yangkeduo.com" in page.url or "pinduoduo.com" in page.url:
                self.login_page = page
                return page
        self.login_page = context.new_page()
        return self.login_page

    def detect_manual_action_required(self, page: Page) -> tuple[bool, str]:
        try:
            text = page.locator("body").inner_text(timeout=3000)
        except Exception:
            text = ""
        url = page.url.lower()
        for hint in LOGIN_HINTS:
            if hint in text:
                return True, f"页面出现“{hint}”，需要人工处理。"
        if "login" in url or "captcha" in url or "verify" in url:
            return True, "疑似登录或验证页面，需要人工处理。"
        return False, ""

    def close(self) -> None:
        if self.context:
            if self.browser_mode != "real_chrome_cdp":
                self.context.close()
            self.context = None
        self.login_page = None
        if self.cdp_browser:
            self.cdp_browser.close()
            self.cdp_browser = None
        if self.playwright:
            self.playwright.stop()
            self.playwright = None
        self.owner_thread_id = None
