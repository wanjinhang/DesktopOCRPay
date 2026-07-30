import sys
import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

from PyQt5.QtWidgets import QApplication
from utils.config import AppConfig
from views.main_window import MainWindow

def main():
    config = AppConfig()
    config.load()
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
