import logging
from typing import Optional

logger = logging.getLogger(__name__)


class ReceiptPrinter:
    """小票打印机管理"""

    def __init__(self):
        self.printer = None
        self._vendor_id = None
        self._product_id = None

    def connect_usb(self, vendor_id: str = "", product_id: str = "") -> bool:
        """连接USB打印机"""
        try:
            from escpos.printer import Usb
            if vendor_id and product_id:
                self.printer = Usb(vendor_id, product_id, timeout=0)
            else:
                # 尝试自动发现（常用0x0416 vendor）
                self.printer = Usb(0x0416, 0x5011, timeout=0)
            self.printer.flush()
            logger.info("USB打印机连接成功")
            return True
        except Exception as e:
            logger.error(f"USB打印机连接失败: {e}")
            self.printer = None
            return False

    def connect_serial(self, port: str = "COM1", baud: int = 9600) -> bool:
        """连接串口打印机"""
        try:
            from escpos.printer import Serial
            self.printer = Serial(devfile=port, baudrate=baud, timeout=0)
            logger.info(f"串口打印机连接成功: {port}")
            return True
        except Exception as e:
            logger.error(f"串口打印机连接失败: {e}")
            self.printer = None
            return False

    def connect_network(self, host: str, port: int = 9100) -> bool:
        """连接网络打印机"""
        try:
            from escpos.printer import Network
            self.printer = Network(host, port=port, timeout=0)
            logger.info(f"网络打印机连接成功: {host}:{port}")
            return True
        except Exception as e:
            logger.error(f"网络打印机连接失败: {e}")
            self.printer = None
            return False

    def print_receipt(self, merchant_name: str, amount_yuan: float,
                      trx_id: str, req_sn: str, pay_time: str,
                      body: str = "") -> bool:
        """打印收款小票"""
        if not self.printer:
            logger.warning("打印机未连接，无法打印")
            return False

        try:
            self.printer.set(align='center', bold=True)
            self.printer.text(f"\n{merchant_name}\n")
            self.printer.set(align='center', bold=False)
            self.printer.text("-" * 32 + "\n")

            self.printer.set(align='center', height=2, bold=True)
            self.printer.text(f"¥ {amount_yuan:.2f}\n")
            self.printer.set(bold=False, height=1)

            self.printer.text("-" * 32 + "\n")
            self.printer.set(align='left')
            self.printer.text(f"时间: {pay_time}\n")
            self.printer.text(f"单号: {req_sn[-12:]}\n")
            self.printer.text(f"流水: {trx_id}\n")
            if body:
                self.printer.text(f"商品: {body}\n")

            self.printer.text("-" * 32 + "\n")
            self.printer.set(align='center')
            self.printer.text("感谢您的光临！\n")
            self.printer.text("\n\n\n")
            self.printer.cut()
            logger.info("小票打印成功")
            return True
        except Exception as e:
            logger.error(f"小票打印失败: {e}")
            return False

    def disconnect(self):
        """断开打印机连接"""
        if self.printer:
            try:
                self.printer.close()
            except Exception:
                pass
            self.printer = None
