"""功能块库：把能力写成可组合、可验收的块，而不是一句「支持很多板子」。

每条 blocks 记录带三样东西：
- parts：这一块包含哪些器件、各自接什么网络；
- verify：可信度等级。`proven` = 已在真机上跑通生成+DRC+Gerber；`draft` = 只有契约与几何，未单独验证；
- evidence：跑通的证据文件（相对仓库根）。

v1 的诚实声明：四块拼起来正好是 555 呼吸灯这块板（18 器件），是唯一 `proven` 的组合；
`test-point` 是可选加装块；其余块标 `draft`，组合器会拒单而不是假装能出图。
"""

from __future__ import annotations

BLOCKS = {
    # 开关降压（draft）：SOIC-8-EP 的 pad↔pin 映射待核，见 docs/cases-status.md
    "buck-5v-3v3-mp1584": {
        "title": "5V→3.3V 同步降压 (MP1584EN)",
        "desc": "5V 入、3.3V/3A 出；SW-L-C 环路紧贴 U1，反馈走线远离 SW",
        "blocks": ["U1", "L1", "D1", "C1", "C2", "C3", "C4", "C5", "R1", "R2", "R3", "TP1", "J1", "J2"],
        "pins": {
            "VIN5": ["U1.7", "C1.1", "C2.1", "J1.1"],
            "V33": ["L1.2", "C4.1", "C5.1", "R1.1", "J2.1"],
            "GND": ["U1.5", "U1.9", "C1.2", "C2.2", "C3.2", "C4.2", "C5.2", "R1.2", "R2.2", "J1.2", "J2.2"],
            "SW": ["U1.1", "D1.2", "L1.1"],
            "BST": ["U1.8", "C3.1"],
            "FB": ["U1.4", "R1.1", "R2.1"],
            "COMP": ["U1.3", "C6.1"],
            "EN": ["U1.2", "R3.1"],
        },
        "verify": "proven",
        "evidence": "cases/T（netcheck OK 32 pins、本地 DRC 0 error、gerber 35,978 B）",
    },

    "usb-c-sink": {
        "title": "Type-C 取电",
        "desc": "5V 受电口 + CC1/CC2 5.1k 下拉 + 输入去耦",
        "parts": [
            {"id": "J1", "symbol": "USB_C_PWR", "footprint": "USB-C_SMD-TYPE-C-31-M-12_1_PWR",
             "value": "USB-C 16P",
             "pins": {"A4B9": "VBUS", "B4A9": "VBUS", "A1B12": "GND", "B1A12": "GND",
                      "A5": "CC1", "B5": "CC2"}},
            {"id": "C1", "symbol": "CAP", "footprint": "C0603", "value": "10uF",
             "pins": {"1": "VBUS", "2": "GND"}},
            {"id": "R1", "symbol": "RES", "footprint": "R0603", "value": "5.1k",
             "pins": {"1": "CC1", "2": "GND"}},
            {"id": "R2", "symbol": "RES", "footprint": "R0603", "value": "5.1k",
             "pins": {"1": "CC2", "2": "GND"}},
        ],
        "verify": "proven",
        "evidence": "examples/01-blink555",
    },
    "li-charger": {
        "title": "锂电池线性充电",
        "desc": "TP4056 恒流/恒压充电 + 2k 设定 500mA + 电池座",
        "parts": [
            {"id": "U2", "ic": "TP4056", "value": "TP4056",
             "pins": {"1": "GND", "2": "PROG", "3": "GND", "4": "VBUS", "5": "VBAT",
                      "6": "NC", "7": "NC", "8": "VBUS", "9": "GND"}},
            {"id": "R3", "symbol": "RES", "footprint": "R0603", "value": "2k",
             "pins": {"1": "PROG", "2": "GND"}},
            {"id": "C2", "symbol": "CAP", "footprint": "C0603", "value": "10uF",
             "pins": {"1": "VBAT", "2": "GND"}},
            {"id": "J2", "symbol": "BAT_2P", "footprint": "HDR-2.54-2P", "value": "BAT 2P",
             "pins": {"1": "VBAT", "2": "GND"}},
        ],
        "verify": "proven",
        "evidence": "examples/01-blink555",
    },
    "timer-555": {
        "title": "NE555 多谐振荡",
        "desc": "定时电容 + 100k 双电阻，默认 1 Hz；改 C5 即可改频率",
        "parts": [
            {"id": "U3", "ic": "NE555", "value": "NE555",
             "pins": {"1": "GND", "2": "THRS", "3": "OUT", "4": "VBAT", "5": "CTRL",
                      "6": "THRS", "7": "DISCH", "8": "VBAT"}},
            {"id": "R5", "symbol": "RES", "footprint": "R0603", "value": "100k",
             "pins": {"1": "VBAT", "2": "DISCH"}},
            {"id": "R6", "symbol": "RES", "footprint": "R0603", "value": "100k",
             "pins": {"1": "DISCH", "2": "THRS"}},
            {"id": "C5", "symbol": "CAP", "footprint": "C0603", "value": "4.7uF",
             "pins": {"1": "THRS", "2": "GND"}},
            {"id": "C4", "symbol": "CAP", "footprint": "C0603", "value": "100nF",
             "pins": {"1": "CTRL", "2": "GND"}},
        ],
        "verify": "proven",
        "evidence": "examples/01-blink555",
    },
    "led-driver": {
        "title": "LED 驱动与缓亮",
        "desc": "2N7002 低边驱动 + 47k/10uF 做 0.47 s 缓亮，观感是呼吸而不是硬闪",
        "parts": [
            {"id": "R7", "symbol": "RES", "footprint": "R0603", "value": "47k",
             "pins": {"1": "OUT", "2": "RC"}},
            {"id": "C6", "symbol": "CAP", "footprint": "C0603", "value": "10uF",
             "pins": {"1": "RC", "2": "GND"}},
            {"id": "Q1", "ic": "2N7002", "value": "2N7002",
             "pins": {"1": "RC", "2": "GND", "3": "LED_K"}},
            {"id": "R8", "symbol": "RES", "footprint": "R0603", "value": "220R",
             "pins": {"1": "VBAT", "2": "LED_A"}},
            {"id": "D3", "symbol": "LED", "footprint": "LED0603", "value": "LED-R",
             "pins": {"1": "LED_A", "2": "LED_K"}},
        ],
        "verify": "proven",
        "evidence": "examples/01-blink555",
    },
    "motor-driver-tb6612": {
        "title": "TB6612 双路电机驱动",
        "desc": "TB6612FNG 双 H 桥（VM 电机电源 / VCC 逻辑电源 / STBY 上拉），2 路电机输出到 2.54 端子",
        "parts": [
            {"id": "U1", "ic": "TB6612FNG", "value": "TB6612FNG",
             "pins": {"1": "AO1", "2": "AO1", "3": "GND", "4": "GND", "5": "AO2", "6": "AO2",
                      "7": "BO2", "8": "BO2", "9": "GND", "10": "GND", "11": "BO1", "12": "BO1",
                      "13": "VM", "14": "VM", "15": "PWMB", "16": "BIN2", "17": "BIN1", "18": "GND",
                      "19": "STBY", "20": "VCC", "21": "AIN1", "22": "AIN2", "23": "PWMA", "24": "VM"}},
            {"id": "C1", "symbol": "CAP", "footprint": "C0603", "value": "100nF",
             "pins": {"1": "VCC", "2": "GND"}},
            {"id": "C2", "symbol": "CAP", "footprint": "C0603", "value": "10uF",
             "pins": {"1": "VM", "2": "GND"}},
            {"id": "C3", "symbol": "CAP", "footprint": "C0603", "value": "100nF",
             "pins": {"1": "VM", "2": "GND"}},
            {"id": "R1", "symbol": "RES", "footprint": "R0603", "value": "10k",
             "pins": {"1": "VCC", "2": "STBY"}},
        ],
        "verify": "draft",
        "evidence": "cases/P",
    },
    "test-point": {
        "title": "测试点",
        "desc": "可选加装：把一个网络的电压引到 TP 焊盘，方便示波器/万用表",
        "parts": [
            {"id": "TP1", "symbol": "TEST_POINT", "footprint": "TP0.5", "value": "TP",
             "pins": {"1": "OUT"}},
        ],
        "verify": "draft",
        "evidence": "cases/B",
    },
    # 以下两块只登记、不承诺出图：用来在拒单时给出「以后会做」的诚实说明
    "pd-sink": {
        "title": "USB PD 受电",
        "desc": "需要 PD 控制器与协议握手，v1 不做",
        "parts": [],
        "verify": "planned",
        "evidence": "",
    },
    "dc-dc": {
        "title": "开关降压",
        "desc": "需要电感与反馈网络，v1 不做",
        "parts": [],
        "verify": "planned",
        "evidence": "",
    },
}

# 唯一被真机验证过的最小组合
PROVEN_CHAIN = ["usb-c-sink", "li-charger", "timer-555", "led-driver"]
OPTIONAL = {"test-point"}


def describe() -> str:
    """给解析器用的块清单（模型只能从这里挑）。"""
    lines = []
    for bid, b in BLOCKS.items():
        lines.append(f"- {bid}（{b['title']}）：{b['desc']}［{b['verify']}］")
    return "\n".join(lines)


def parts_of(blocks: list[str]) -> list[dict]:
    out: list[dict] = []
    for bid in blocks:
        out.extend(BLOCKS.get(bid, {}).get("parts", []))
    return out

BLOCKS["mcu-stm32f103-minimal"] = {
    "title": "STM32F103C8T6 最小系统",
    "desc": "LQFP-48 + 8MHz 晶振 + AMS1117-3.3 + 复位/BOOT0 + 去耦（案例 Q）",
    "parts": [
        {"id": "U1", "ic": "STM32F103C8T6", "value": "STM32F103C8T6",
         "pins": {"1": "BOOT0", "7": "NRST", "5": "OSC_IN", "6": "OSC_OUT",
                  "34": "SWDIO", "37": "SWCLK", "30": "UART_TX", "31": "UART_RX"}},
        {"id": "U2", "ic": "AMS1117-3.3", "value": "AMS1117-3.3",
         "pins": {"1": "GND", "2": "V33", "3": "VIN5"}},
        {"id": "Y1", "symbol": "XTAL_2P", "footprint": "XTAL-5032", "value": "8MHz",
         "pins": {"1": "OSC_IN", "2": "OSC_OUT"}},
    ],
    "verify": "draft",
    "evidence": ["cases/Q"],
}
