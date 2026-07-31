from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QTextEdit, QMessageBox,
    QFrame, QApplication
)
from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal, QRect
from PyQt5.QtGui import QFont, QPixmap, QIcon, QScreen
import os, time, uuid

from core.allinpay_client import AllinpayClient
from core.payment_flow import ScanWaitWorker
from utils.config import AppConfig
from views.tray_manager import TrayManager


class PayWorker(QThread):
    """后台支付工作线程"""
    finished = pyqtSignal(dict)

    def __init__(self, client, trx_amt, req_sn, auth_code, body):
        super().__init__()
        self.client = client
        self.trx_amt = trx_amt
        self.req_sn = req_sn
        self.auth_code = auth_code
        self.body = body

    def run(self):
        try:
            result = self.client.scan_qr_pay(
                trx_amt=self.trx_amt,
                req_sn=self.req_sn,
                auth_code=self.auth_code,
                body=self.body
            )
            self.finished.emit(result)
        except Exception as e:
            self.finished.emit({"error": str(e)})


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("桌面扫码收款助手")
        self.setMinimumSize(520, 680)
        self.allinpay_client = None
        self.current_amount = None
        self.current_req_sn = None

        # OCR 服务（常驻线程，引擎线程亲和——避免跨线程调用崩溃）
        from core.ocr_service import OcrService
        self.ocr_service = OcrService.instance()
        if not self.ocr_service.isRunning():
            self.ocr_service.result_ready.connect(self._on_ocr_result)
            self.ocr_service.start()

        # 监控状态
        self.monitor_region = None          # (x, y, w, h)
        self._monitor_timer = None          # 主线程截图定时器
        self._monitor_busy = False          # OCR进行中标记
        self._last_amount = None            # 上次识别的金额
        self._stable_count = 0              # 连续命中相同金额的次数
        self._required_stable = 3           # 需要连续几次才算稳定
        self._paying = False                # 是否正在收款流程（防重复触发）
        self._last_processed_amount = None  # 上次已触发收款的金额（金额变化才重新触发）

        self.setup_ui()
        self.load_monitor_config()

        # 系统托盘
        self.tray = TrayManager(self)
        self.tray.show()

    def showEvent(self, event):
        super().showEvent(event)
        # 首次显示后延迟检查自动监控（让窗口先渲染，OCR引擎在后台线程加载）
        if not hasattr(self, '_auto_start_checked'):
            self._auto_start_checked = True
            QTimer.singleShot(800, self._auto_start_monitor)

    def _auto_start_monitor(self):
        """启动后按配置自动开启监控"""
        cfg = AppConfig()
        enabled = cfg.get('monitor', 'enabled', default=False)
        if not enabled:
            self.log("提示: 自动监控未开启（config.json → monitor.enabled）")
            return
        if not self.monitor_region:
            self.log("⚠️ 已开启自动监控，但未配置监控区域")
            return
        self.log("🚀 自动开启监控...")
        self.start_monitor()

    # ── UI 搭建 ────────────────────────────────────────────

    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        # 标题
        title = QLabel("💳 扫码收款助手")
        title.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # ── 第一行：截图按钮 ──
        self.capture_btn = QPushButton("📷 手动截图")
        self.capture_btn.setMinimumHeight(40)
        self.capture_btn.clicked.connect(self.start_capture)
        layout.addWidget(self.capture_btn)

        # ── 第二行：监控区域配置 ──
        monitor_row = QHBoxLayout()
        self.config_region_btn = QPushButton("🎯 配置监控区域")
        self.config_region_btn.setMinimumHeight(40)
        self.config_region_btn.clicked.connect(self.configure_region)
        monitor_row.addWidget(self.config_region_btn)

        self.monitor_toggle_btn = QPushButton("▶ 开始监控")
        self.monitor_toggle_btn.setMinimumHeight(40)
        self.monitor_toggle_btn.setEnabled(False)
        self.monitor_toggle_btn.clicked.connect(self.toggle_monitor)
        monitor_row.addWidget(self.monitor_toggle_btn)
        layout.addLayout(monitor_row)

        # 区域信息显示
        self.region_label = QLabel("监控区域: 未配置")
        self.region_label.setFont(QFont("Microsoft YaHei", 9))
        self.region_label.setStyleSheet("color: #888;")
        layout.addWidget(self.region_label)

        # ── 金额显示 ──
        layout.addWidget(QLabel("识别结果："))
        self.amount_display = QLineEdit()
        self.amount_display.setFont(QFont("Microsoft YaHei", 28, QFont.Bold))
        self.amount_display.setAlignment(Qt.AlignCenter)
        self.amount_display.setReadOnly(True)
        self.amount_display.setPlaceholderText("等待识别...")
        layout.addWidget(self.amount_display)

        # 订单标题
        layout.addWidget(QLabel("订单标题（可选）："))
        self.body_input = QLineEdit()
        self.body_input.setPlaceholderText("例如：商品购买")
        layout.addWidget(self.body_input)

        # 交易记录按钮
        self.history_btn = QPushButton("📋 交易记录 & 退款")
        self.history_btn.setMinimumHeight(36)
        self.history_btn.clicked.connect(self.open_refund_panel)
        layout.addWidget(self.history_btn)

        self.voice_btn = QPushButton("🔊 语音设置")
        self.voice_btn.setMinimumHeight(36)
        self.voice_btn.clicked.connect(self.open_voice_config)
        layout.addWidget(self.voice_btn)

        # 确认收款按钮
        self.pay_btn = QPushButton("💰 确认收款")
        self.pay_btn.setMinimumHeight(48)
        self.pay_btn.setFont(QFont("Microsoft YaHei", 14))
        self.pay_btn.setEnabled(False)
        self.pay_btn.clicked.connect(self.start_payment)
        layout.addWidget(self.pay_btn)

        # 运行日志
        layout.addWidget(QLabel("运行日志："))
        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setMaximumHeight(160)
        self.log_area.setFont(QFont("Consolas", 10))
        layout.addWidget(self.log_area)

        # 底部按钮行
        bottom_row = QHBoxLayout()
        self.retry_btn = QPushButton("🔄 重新截图")
        self.retry_btn.clicked.connect(self.start_capture)
        bottom_row.addWidget(self.retry_btn)

        self.clear_btn = QPushButton("🧹 清空结果")
        self.clear_btn.clicked.connect(self.clear_result)
        bottom_row.addWidget(self.clear_btn)

        self.printer_btn = QPushButton("🖨️ 打印机设置")
        self.printer_btn.setMinimumHeight(36)
        self.printer_btn.clicked.connect(self.open_printer_config)
        bottom_row.addWidget(self.printer_btn)

        layout.addLayout(bottom_row)

    # ── 配置读取 ────────────────────────────────────────────

    def load_monitor_config(self):
        """从 config.json 加载已保存的监控区域"""
        cfg = AppConfig()
        region = cfg.get('monitor', 'region')
        if region and region.get('width', 0) > 0 and region.get('height', 0) > 0:
            x, y, w, h = region['x'], region['y'], region['width'], region['height']
            self.monitor_region = (x, y, w, h)
            self.region_label.setText(f"监控区域: ({x}, {y})  {w}×{h}")
            self.monitor_toggle_btn.setEnabled(True)
            self.log(f"已加载监控区域: ({x}, {y})  {w}×{h}")
        else:
            self.log("提示: 请先配置监控区域，或使用手动截图")

        interval = cfg.get('monitor', 'interval_ms', default=1000)
        stable = cfg.get('monitor', 'stable_count', default=3)
        self._monitor_interval = interval
        self._required_stable = stable

    # ── 配置监控区域 ────────────────────────────────────────

    def configure_region(self):
        """打开选区覆盖层，选择固定监控区域"""
        if self._monitor_timer is not None and self._monitor_timer.isActive():
            self.toggle_monitor()  # 先停止监控

        from views.capture_overlay import RegionSelector
        self.hide()
        QTimer.singleShot(300, lambda: self._do_configure_region())

    def _do_configure_region(self):
        from views.capture_overlay import RegionSelector

        def on_region_selected(rect: QRect):
            self.monitor_region = (rect.x(), rect.y(), rect.width(), rect.height())
            self.region_label.setText(f"监控区域: ({rect.x()}, {rect.y()})  {rect.width()}×{rect.height()}")
            self.monitor_toggle_btn.setEnabled(True)
            self.log(f"✅ 监控区域已设置: ({rect.x()}, {rect.y()})  {rect.width()}×{rect.height()}")

            # 保存到配置文件
            cfg = AppConfig()
            cfg.set('monitor', 'region', value={
                'x': rect.x(), 'y': rect.y(),
                'width': rect.width(), 'height': rect.height()
            })
            cfg.save()
            self.log("配置已保存到 config.json")

            self.show()

        self.selector = RegionSelector(callback=on_region_selected)
        self.selector.show()
        self._check_selector()

    def _check_selector(self):
        if hasattr(self, 'selector') and self.selector.isVisible():
            QTimer.singleShot(200, self._check_selector)
        else:
            self.show()

    # ── 监控开关 ────────────────────────────────────────────

    def toggle_monitor(self):
        # 监控运行状态由 timer 决定（worker 每次OCR结束即退出）
        if self._monitor_timer is not None and self._monitor_timer.isActive():
            self.stop_monitor()
        else:
            self.start_monitor()

    def start_monitor(self):
        if not self.monitor_region:
            QMessageBox.warning(self, "提示", "请先配置监控区域")
            return

        if not self.ocr_service.isRunning():
            self.log("⚠️ OCR服务未就绪，无法开始监控")
            return

        self._last_amount = None
        self._stable_count = 0
        self._monitor_busy = False
        self._paying = False
        self._last_processed_amount = None

        # 主线程定时截图 → 触发子线程OCR（截图不能在子线程执行）
        self._monitor_timer = QTimer(self)
        self._monitor_timer.timeout.connect(self._monitor_tick)
        self._monitor_timer.start(self._monitor_interval)

        self.monitor_toggle_btn.setText("⏹ 停止监控")
        self.config_region_btn.setEnabled(False)
        self.capture_btn.setEnabled(False)
        self.log(f"🟢 开始监控区域 ({self.monitor_region[2]}×{self.monitor_region[3]})，间隔 {self._monitor_interval}ms")

    def _monitor_tick(self):
        """主线程截图 + 触发OCR（定时器回调，运行在主线程）"""
        if self._monitor_busy:
            return  # 上一次OCR未完成，跳过本轮
        if not self.monitor_region:
            return

        self._monitor_busy = True
        try:
            x, y, w, h = self.monitor_region
            screen = QApplication.primaryScreen()
            screenshot = screen.grabWindow(0, x, y, w, h)
            if screenshot.isNull():
                self._monitor_busy = False
                return

            temp_dir = os.path.join(os.path.dirname(__file__), '..', 'temp')
            os.makedirs(temp_dir, exist_ok=True)
            capture_path = os.path.join(temp_dir, 'monitor.png')
            screenshot.save(capture_path, 'PNG')

            if not self.ocr_service.submit(capture_path):
                self._monitor_busy = False
                self.log("⚠️ OCR服务未就绪")
        except Exception as e:
            self.log(f"⚠️ 监控截图异常: {e}")
            self._monitor_busy = False

    def stop_monitor(self):
        if self._monitor_timer:
            self._monitor_timer.stop()
            self._monitor_timer = None
        # 等待上一次OCR结束（服务内部队列串行，这里保险等待）
        self._monitor_busy = False
        self.monitor_toggle_btn.setText("▶ 开始监控")
        self.config_region_btn.setEnabled(True)
        self.capture_btn.setEnabled(True)
        self.log("🔴 监控已停止")

    @staticmethod
    def _same_amount(a, b, tol=0.01):
        """容差判断：差值≤tol视为相同金额（OCR抖动容忍）"""
        if a is None or b is None:
            return a == b
        # 加 epsilon 抵消 IEEE754 浮点误差（如 123.01-123.0=0.0100000000000051）
        return abs(a - b) <= tol + 1e-9

    def on_monitor_result(self, amount, extra):
        """监控OCR结果回调——持续监控 + 容差稳定检测 + 防重复触发"""
        # 复位busy标记（在收到结果时）
        self._monitor_busy = False

        if isinstance(extra, str):
            # OCR出错，静默忽略（避免刷屏）
            return

        results = extra.get("results", [])

        if amount is None or amount <= 0:
            # 金额消失：重置状态，下一笔交易可重新触发
            if self._last_amount is not None or self._stable_count != 0:
                self.log("👀 区域金额消失，等待下一笔...")
            self._last_amount = None
            self._stable_count = 0
            self._last_processed_amount = None
            return

        # 稳定检测：连续N次识别到相同金额（容差≤0.01元）
        if self._last_amount is not None and self._same_amount(self._last_amount, amount):
            self._stable_count += 1
        else:
            self._stable_count = 1
            self._last_amount = amount

        if self._stable_count < self._required_stable:
            return  # 未达稳定阈值，继续监控

        # 稳定！判断是否触发收款（防重复：同金额只触发一次）
        self._stable_count = 0  # 重置计数
        already_processed = (self._last_processed_amount is not None
                             and self._same_amount(self._last_processed_amount, amount))
        if already_processed or self._paying:
            return  # 同金额已处理过 / 正在收款中 → 不重复触发

        # 触发收款（监控继续运行，不停止）
        self._last_processed_amount = amount
        self._paying = True
        self.log(f"✅ 监控检测到金额: ¥{amount:.2f}（连续{self._required_stable}次稳定）")
        self.current_amount = amount
        self.amount_display.setText(f"¥ {amount:.2f}")
        self.pay_btn.setEnabled(True)
        texts = [r['text'] for r in results[:5]]
        self.log(f"原始文本: {texts}")
        # 进入扫码支付（不再 stop_monitor，监控持续运行）
        self.start_payment()

    # ── 手动截图 ────────────────────────────────────────────

    def start_capture(self):
        """启动截图选区"""
        self.hide()
        QTimer.singleShot(300, self._do_capture)

    def _do_capture(self):
        from views.capture_overlay import CaptureOverlay
        self.overlay = CaptureOverlay()
        self.overlay.show()
        self._check_capture()

    def _check_capture(self):
        if hasattr(self, 'overlay') and self.overlay.isVisible():
            QTimer.singleShot(200, self._check_capture)
            return
        capture_path = getattr(self.overlay, 'capture_path', None)
        if capture_path and os.path.exists(capture_path):
            self.log("截图成功，开始OCR识别...")
            self.process_ocr(capture_path)
        else:
            self.log("截图取消")
            self.show()

    def process_ocr(self, image_path):
        """手动截图：提交OCR服务（引擎在服务线程内加载）"""
        if not self.ocr_service.isRunning():
            self.log("⚠️ OCR服务未运行，请稍候重试")
            return
        self.log("开始OCR识别...")
        self.ocr_service.submit(image_path)

    def _on_ocr_result(self, image_path, extra):
        """OCR服务统一结果回调——按图片来源分流"""
        if isinstance(image_path, str) and 'monitor' in image_path:
            # 监控截图
            self._monitor_busy = False
            if isinstance(extra, dict):
                self.on_monitor_result(extra.get("amount"), extra)
            else:
                self.on_monitor_result(None, extra)
        else:
            # 手动截图（image_path 为 capture.png 或 None=引擎初始化失败）
            if isinstance(extra, dict):
                self.on_ocr_result(extra.get("amount"), extra)
            else:
                self.on_ocr_result(None, str(extra))

    def on_ocr_result(self, amount, extra):
        self.show()
        if isinstance(extra, str):
            self.log(f"❌ OCR识别出错: {extra}")
            self.amount_display.setText("❌ 识别出错")
            QMessageBox.warning(self, "识别失败", f"OCR识别出错:\n{extra}")
            return

        all_amounts = extra.get("all_amounts", [])
        results = extra.get("results", [])

        if amount is not None:
            self.current_amount = amount
            self.amount_display.setText(f"¥ {amount:.2f}")
            self.pay_btn.setEnabled(True)
            self.log(f"✅ 识别金额: ¥{amount:.2f}")
            texts = [r['text'] for r in results[:5]]
            self.log(f"原始识别文本: {texts}")
            if len(all_amounts) > 1:
                self.log(f"⚠️ 共识别到 {len(all_amounts)} 个金额: {all_amounts}")
        else:
            self.amount_display.setText("❌ 未识别到金额")
            self.pay_btn.setEnabled(False)
            self.log("未识别到有效金额数字")
            texts = [r['text'] for r in results[:5]]
            self.log(f"识别到的文本: {texts}")

    # ── 支付流程 ────────────────────────────────────────────

    def start_payment(self):
        if self.current_amount is None:
            return
        self.pay_btn.setEnabled(False)
        self.pay_btn.setText("⏳ 请扫描顾客付款码...")
        self.log("等待扫码枪输入顾客付款码（60秒超时）...")
        self._start_scan_listener()

    def _start_scan_listener(self):
        self.scan_worker = ScanWaitWorker(timeout=60)
        self.scan_worker.code_received.connect(self.on_barcode_scanned)
        self.scan_worker.timeout_triggered.connect(self.on_scan_timeout)
        self.scan_worker.start()

    def on_barcode_scanned(self, auth_code):
        self.log(f"📱 收到付款码: {auth_code[:6]}******")
        self._last_auth_code = auth_code
        self._do_pay(auth_code)

    def on_scan_timeout(self):
        self.log("⏰ 扫码超时，请重试")
        self._paying = False  # 恢复监控可再次触发（金额变化时）
        self.pay_btn.setText("💰 确认收款")
        self.pay_btn.setEnabled(True)
        QMessageBox.warning(self, "扫码超时", "等待顾客付款码超时，请重新操作")

    def _do_pay(self, auth_code):
        if self.allinpay_client is None:
            self.allinpay_client = AllinpayClient()

        req_sn = f"OCR{time.strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:8].upper()}"
        self.current_req_sn = req_sn
        trx_amt = int(round(self.current_amount * 100))
        body = self.body_input.text() or "桌面收款"

        self.log(f"💳 发起支付: 金额={trx_amt}分, 单号={req_sn}")

        self.pay_worker = PayWorker(self.allinpay_client, trx_amt, req_sn, auth_code, body)
        self.pay_worker.finished.connect(self.on_pay_result)
        self.pay_worker.start()

    def on_pay_result(self, result):
        self.pay_btn.setText("💰 确认收款")
        if "error" in result:
            self.log(f"❌ 支付异常: {result['error']}")
            QMessageBox.critical(self, "支付失败", f"调用异常:\n{result['error']}")
            self._paying = False
            self.pay_btn.setEnabled(True)
        elif result.get("retcode") == "SUCCESS":
            trx_id = result.get("trxid", "N/A")
            self.log(f"✅ 支付成功! 通联流水号: {trx_id}")
            # Save transaction record
            from core.transaction_store import TransactionStore
            store = TransactionStore()
            pay_time = time.strftime('%Y-%m-%d %H:%M:%S')
            store.add({
                "req_sn": self.current_req_sn,
                "trx_id": trx_id,
                "amount": int(round(self.current_amount * 100)),
                "body": self.body_input.text() or "桌面收款",
                "time": pay_time,
                "status": "success",
            })
            QMessageBox.information(self, "支付成功",
                f"金额: ¥{self.current_amount:.2f}\n"
                f"流水号: {trx_id}")
            # 语音播报
            voice_cfg = AppConfig().get('voice')
            if voice_cfg and voice_cfg.get('enabled', True):
                try:
                    from core.voice import VoiceBroadcast
                    VoiceBroadcast.speak_amount(self.current_amount, success=True)
                except Exception:
                    pass  # 语音失败不影响主流程
            # 打印小票
            printer_cfg = AppConfig().get('printer')
            if printer_cfg and printer_cfg.get('enabled', False):
                try:
                    from core.printer import ReceiptPrinter
                    p = ReceiptPrinter()
                    connected = False
                    t = printer_cfg.get('type', 'USB自动')
                    if 'USB' in t:
                        connected = p.connect_usb(printer_cfg.get('vid'), printer_cfg.get('pid'))
                    elif '串口' in t:
                        connected = p.connect_serial(printer_cfg.get('port'), int(printer_cfg.get('baud', 9600)))
                    elif '网络' in t:
                        connected = p.connect_network(printer_cfg.get('ip'), int(printer_cfg.get('net_port', 9100)))
                    if connected:
                        p.print_receipt(
                            merchant_name=printer_cfg.get('merchant', '扫码收款助手'),
                            amount_yuan=self.current_amount,
                            trx_id=trx_id,
                            req_sn=self.current_req_sn or "",
                            pay_time=pay_time,
                            body=self.body_input.text() or "桌面收款"
                        )
                        p.disconnect()
                        self.log("🖨️ 小票已打印")
                except Exception:
                    self.log("⚠️ 小票打印失败")
            self._paying = False  # 支付结束，监控可继续触发新金额
            self.clear_result()
        else:
            retmsg = result.get("retmsg", "未知错误")
            self.log(f"❌ 支付失败: {retmsg}")
            QMessageBox.warning(self, "支付失败",
                f"错误码: {result.get('retcode')}\n说明: {retmsg}")
            # 语音播报失败
            voice_cfg = AppConfig().get('voice')
            if voice_cfg and voice_cfg.get('enabled', True):
                try:
                    from core.voice import VoiceBroadcast
                    VoiceBroadcast.speak("收款失败")
                except Exception:
                    pass
            self._paying = False  # 支付结束，监控可继续触发新金额
            self.pay_btn.setEnabled(True)

    # ── 交易记录 ────────────────────────────────────────────

    def open_refund_panel(self):
        """打开交易记录/退款面板"""
        from views.refund_panel import RefundPanel
        dialog = RefundPanel(self)
        dialog.exec_()

    # ── 工具 ────────────────────────────────────────────────

    def open_voice_config(self):
        """打开语音设置"""
        from views.voice_config import VoiceConfigDialog
        dialog = VoiceConfigDialog(self)
        dialog.exec_()

    def open_printer_config(self):
        """打开打印机设置"""
        from views.printer_config import PrinterConfigDialog
        dialog = PrinterConfigDialog(self)
        dialog.exec_()

    def clear_result(self):
        self.current_amount = None
        self.current_req_sn = None
        self.amount_display.clear()
        self.pay_btn.setEnabled(False)
        self.pay_btn.setText("💰 确认收款")

    def log(self, msg):
        self.log_area.append(f"[{time.strftime('%H:%M:%S')}] {msg}")

    def closeEvent(self, event):
        """关闭按钮最小化到托盘"""
        if self._monitor_timer is not None and self._monitor_timer.isActive():
            self.stop_monitor()
        self.hide()
        self.tray.show_message("扫码收款助手", "程序已最小化到系统托盘")
        event.ignore()
