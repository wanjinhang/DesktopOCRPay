# 桌面扫码收款助手 (DesktopOCRPay)

Windows 桌面收款应用：**屏幕 OCR 识别收款金额 → 扫码枪扫顾客付款码 → 通联收银宝统一被扫支付**。适用于商户收银台场景，替代人工输入金额。

![Python](https://img.shields.io/badge/Python-3.11-blue) ![License](https://img.shields.io/badge/License-MIT-green)

---

## ✨ 功能特性

| 模块 | 说明 |
|------|------|
| 📷 **固定区域实时监控** | 配置一次监控区域，持续识别区域内的金额数字（推荐模式）；识别到稳定金额自动进入收款流程，**监控不中断** |
| 🖱️ **手动截图识别** | 框选屏幕任意区域，OCR 识别金额 |
| 🔢 **智能金额提取** | 支持 `金额：123.00`、`¥100.00`、`100.00元`、纯数字 `123` 等多种格式；多数字自动取最大；OCR 抖动容差 ±0.01 元 |
| 💳 **统一被扫支付** | 扫码枪扫顾客付款码（支付宝/微信），调用通联收银宝 `scanqrpay` 接口，MD5 签名 |
| ↩️ **撤销 / 退货** | 本地交易记录（最近 100 笔），支持整单撤销、部分/全额退货 |
| 🖨️ **打印小票** | 热敏打印机（USB / 串口 / 网络），交易成功自动打印 |
| 🔊 **语音播报** | 收款成功/失败语音提示（Windows SAPI） |
| 🚀 **自动开启监控** | 启动后按配置自动开始监控（`monitor.enabled`） |
| 🛡️ **崩溃日志** | 未捕获异常自动写入 `logs/crash.log` |

---

## 🛠️ 技术栈

- **Python 3.11** + PyQt5（GUI）
- **PaddleOCR 2.9** + paddlepaddle 2.6（离线 OCR）
- **通联收银宝** 统一被扫 API（form-urlencoded + MD5 签名）
- pynput（扫码枪键盘钩子）、python-escpos（热敏打印）、pyttsx3（语音）

---

## 📦 安装

### 1. 环境要求

- Windows 10/11
- Python 3.11.x（PaddleOCR 与 Python 3.14+ 不兼容）

### 2. 克隆与配置

```bash
git clone https://github.com/wanjinhang/DesktopOCRPay.git
cd DesktopOCRPay

# 创建虚拟环境（必须 Python 3.11）
python -m venv venv

# 安装依赖
venv\Scripts\pip install -r requirements.txt
```

### 3. 填写配置

```bash
copy config.example.json config.json
```

编辑 `config.json`，填入你的通联收银宝商户参数：

```json
{
  "allinpay": {
    "cus_id": "你的商户号",
    "app_id": "你的应用ID",
    "md5_key": "你的MD5密钥",
    "environment": "sandbox",
    "api_base_url": ""
  }
}
```

> ⚠️ **安全提醒**：`config.json` 含真实凭据，已被 `.gitignore` 忽略，**切勿提交到公开仓库**。克隆后需从 `config.example.json` 复制模板自行填写。

### 4. 运行

**方式一：启动脚本（推荐）**

```bash
start.bat          # 双击或命令行运行
start.bat debug    # 带控制台运行（显示报错）
```

**方式二：直接运行**

```bash
.\venv\Scripts\python.exe main.py
```

---

## 🚀 使用流程

### 固定区域监控（推荐）

1. 点击 **「🎯 配置监控区域」**，在屏幕上拖选金额显示区域
2. 点击 **「▶ 开始监控」**（或设置 `monitor.enabled: true` 开机自动监控）
3. 监控持续识别：金额稳定出现（连续 3 次相同，容差 ±0.01 元）→ 自动进入收款
4. **扫码枪扫顾客付款码** → 通联支付 → 语音播报 + 小票打印
5. 金额变化/下一笔交易自动继续识别

### 手动截图

点击 **「📷 手动截图」** → 框选金额区域 → 自动识别 → 确认收款 → 扫码支付

### 收款后

- **撤销**：交易记录面板选择原交易 → 整单撤销
- **退货**：选择原交易 → 输入退货金额 → 退款
- 交易记录保存在 `data/transactions.json`（最近 100 笔）

---

## 📁 项目结构

```
DesktopOCRPay/
├── main.py                  # 入口（PYTHONPATH 清理、崩溃日志、启动）
├── start.bat                # 启动脚本
├── config.example.json      # 配置模板（复制为 config.json 后填写）
├── build.spec               # PyInstaller 打包配置
├── core/
│   ├── ocr_service.py       # 常驻 OCR 服务线程（引擎线程亲和，防闪退）
│   ├── ocr_engine.py        # PaddleOCR + 金额提取
│   ├── allinpay_client.py   # 通联收银宝 API 客户端（MD5 签名）
│   ├── payment_flow.py      # 扫码枪监听（pynput）
│   ├── transaction_store.py # 交易记录存储
│   ├── printer.py           # 小票打印
│   └── voice.py             # 语音播报
├── views/                   # PyQt5 界面（主窗口/选区/托盘/退款/设置）
├── utils/                   # 配置/签名/日志
└── assets/                  # 图标
```

---

## 📦 打包 EXE

```bash
venv\Scripts\pip install pyinstaller
venv\Scripts\pyinstaller build.spec
```

产物：`dist/OCRPay.exe`（单文件，双击即用）

---

## ⚙️ 配置项说明

| 配置节 | 键 | 说明 |
|--------|-----|------|
| `allinpay` | `cus_id` / `app_id` / `md5_key` | 通联商户参数（测试环境用 sandbox） |
| `monitor` | `enabled` | 启动后自动开始监控 |
| `monitor` | `region` | 监控区域坐标（可用界面配置） |
| `monitor` | `interval_ms` | 截图间隔（默认 1000ms） |
| `monitor` | `stable_count` | 连续识别次数阈值（默认 3） |
| `voice` | `enabled` / `volume` / `speed` | 语音播报设置 |
| `printer` | `enabled` / `type` | 小票打印（USB自动/串口/网络） |

---

## 🔧 常见问题

**Q: 双击 start.bat 没反应？**
A: 确认已创建 venv 并安装依赖；运行 `start.bat debug` 查看报错。

**Q: 开启监控后闪退？**
A: 查看 `logs/crash.log`；常见原因是 PaddleOCR 引擎被跨线程调用——本项目已通过常驻 OCR 服务线程解决。

**Q: 扫码枪扫描没反应？**
A: 确认扫码枪为「键盘模拟模式」（输出字符 + 回车）；检查是否在「确认收款」后扫描。

**Q: 识别不到金额？**
A: 确认监控区域框住了金额文本；纯数字金额也支持（自动取区域内最大数字）。

---

## 🔒 安全说明

- `config.json`（真实凭据）与 `data/`（交易记录）已 gitignore，不随仓库分发
- 公开仓库只含 `config.example.json` 占位符模板
- 生产环境请使用通联正式密钥，并在受控环境运行

## 📄 License

MIT
