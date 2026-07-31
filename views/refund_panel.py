from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QInputDialog
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont
import time, uuid

from core.transaction_store import TransactionStore
from core.allinpay_client import AllinpayClient


class RefundWorker(QThread):
    """后台退款/撤销工作线程"""
    finished = pyqtSignal(dict)

    def __init__(self, is_cancel: bool, req_sn: str, old_req_sn: str, amount: int):
        super().__init__()
        self.is_cancel = is_cancel
        self.req_sn = req_sn
        self.old_req_sn = old_req_sn
        self.amount = amount

    def run(self):
        try:
            client = AllinpayClient()
            if self.is_cancel:
                result = client.cancel_order(
                    req_sn=self.req_sn,
                    old_req_sn=self.old_req_sn,
                    trx_amt=self.amount
                )
            else:
                result = client.refund_order(
                    req_sn=self.req_sn,
                    old_req_sn=self.old_req_sn,
                    refund_amt=self.amount
                )
            self.finished.emit(result)
        except Exception as e:
            self.finished.emit({"error": str(e)})


class RefundPanel(QDialog):
    """交易记录与退款/撤销面板"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("交易记录 & 退款")
        self.setMinimumSize(600, 400)
        self.store = TransactionStore()
        self.setup_ui()
        self.refresh()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        title = QLabel("📋 交易记录（最近100笔）")
        title.setFont(QFont("Microsoft YaHei", 14, QFont.Bold))
        layout.addWidget(title)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["时间", "金额", "商品", "单号", "状态", "操作"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table)

        btn_row = QHBoxLayout()
        refresh_btn = QPushButton("🔄 刷新")
        refresh_btn.clicked.connect(self.refresh)
        btn_row.addWidget(refresh_btn)

        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

    def refresh(self):
        transactions = self.store.get_all()
        self.table.setRowCount(len(transactions))
        for row, t in enumerate(transactions):
            self.table.setItem(row, 0, QTableWidgetItem(t.get("time", "")))
            self.table.setItem(row, 1, QTableWidgetItem(f"¥{t.get('amount_yuan', 0):.2f}"))
            self.table.setItem(row, 2, QTableWidgetItem(t.get("body", "")))
            self.table.setItem(row, 3, QTableWidgetItem(t.get("req_sn", "")))
            self.table.setItem(row, 4, QTableWidgetItem(
                "✅ 成功" if t["status"] == "success" else "↩️ 已退款"
            ))

            # 操作按钮：只有成功的交易才能退款/撤销
            if t["status"] == "success":
                btn_widget = QWidget()
                btn_layout = QHBoxLayout(btn_widget)
                btn_layout.setContentsMargins(2, 2, 2, 2)

                cancel_btn = QPushButton("撤销")
                cancel_btn.setStyleSheet("background-color: #FF6B35; color: white;")
                cancel_btn.clicked.connect(
                    lambda checked, req=t["req_sn"], amt=int(t["amount"]):
                        self.do_refund(req, amt, is_cancel=True)
                )
                btn_layout.addWidget(cancel_btn)

                refund_btn = QPushButton("退款")
                refund_btn.setStyleSheet("background-color: #E74C3C; color: white;")
                refund_btn.clicked.connect(
                    lambda checked, req=t["req_sn"], amt=int(t["amount"]):
                        self.do_refund(req, amt, is_cancel=False)
                )
                btn_layout.addWidget(refund_btn)

                self.table.setCellWidget(row, 5, btn_widget)
            else:
                self.table.setItem(row, 5, QTableWidgetItem("已处理"))
        self.table.resizeColumnsToContents()

    def do_refund(self, req_sn: str, amount: int, is_cancel: bool):
        """执行退款或撤销"""
        action = "撤销" if is_cancel else "退款"
        # 确认对话框
        confirm = QMessageBox.question(
            self, f"确认{action}",
            f"确定要对单号 {req_sn[:8]}... 进行{action}吗？\n金额: ¥{amount/100:.2f}",
            QMessageBox.Yes | QMessageBox.No
        )
        if confirm != QMessageBox.Yes:
            return

        new_sn = f"RF{time.strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"

        self.worker = RefundWorker(is_cancel, new_sn, req_sn, amount)
        self.worker.finished.connect(lambda r: self.on_refund_result(r, req_sn, action))
        self.worker.start()

    def on_refund_result(self, result, req_sn, action):
        if "error" in result:
            QMessageBox.critical(self, f"{action}失败", f"异常: {result['error']}")
        elif result.get("retcode") == "SUCCESS":
            trx_id = result.get("trxid", "")
            self.store.mark_refunded(req_sn)
            QMessageBox.information(self, f"{action}成功",
                f"{action}成功!\n流水号: {trx_id}")
            self.refresh()
        else:
            QMessageBox.warning(self, f"{action}失败",
                f"错误码: {result.get('retcode')}\n{result.get('retmsg', '')}")
