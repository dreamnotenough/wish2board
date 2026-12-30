/* 只适用于集成版 L4。J7 断开，PB0 保持低电平，禁止接入雾化器。 */
#define LAB 4
#include "../../integrated/firmware/display.h"
#include "../../integrated/firmware/memory.h"
#include "alarm.h"

static void led_red(int on) {
    REG(PORTC + 16) = on ? (1u << 29) : (1u << 13);
}

static void init(void) {
    /* 复位时使用内部 8 MHz。开启周期计数、端口 A/B/C 及 USART1。 */
    REG(0xe000edfc) |= 1u << 24;
    REG(0xe0001000) |= 1;
    REG(0x40021018) |= (1u << 14) | 0x1c;
    /* 先将 PB0 的输出寄存器置零，PB6、PB7 置高，再配置推挽和开漏。 */
    REG(PORTB + 16) = (1u << 16) | SCL | SDA;
    REG(PORTB) = (REG(PORTB) & 0x00fffff0u) | 0x66000002u;
    led_red(0);
    REG(PORTC + 4) = (REG(PORTC + 4) & ~0xf00000u) | 0x200000;
    REG(PORTA + 4) = (REG(PORTA + 4) & ~0xf0u) | 0xa0;
    REG(UART + 8) = 833;
    REG(UART + 12) = 0x2008;  /* PA9 只发，9600 8N1 */
    REG(0x40003000) = 0x5555;
    REG(0x40003004) = 5;
    REG(0x40003008) = 1250;
    REG(0x40003000) = 0xaaaa;
    REG(0x40003000) = 0xcccc;
    delay(120000);
    for (int i = 0; i < 9; i++) {
        set(SCL, 0);
        clock_high();
    }
    stop();
}

static void integer(int value) {
    if (value < 0) {
        put('-');
        value = -value;
    }
    if (value >= 10) integer(value / 10);
    put('0' + value % 10);
}

static void report(Climate c) {
    print("WB,");
    integer(c.temp);
    put(',');
    integer(c.rh);
    put(',');
    integer(c.alarm);
    put(',');
    integer(c.fault);
    print("\r\n");
}

/* 屏幕可以不装。发送失败时不影响下一帧测温和串口输出。 */
static int show(Climate c, int ready) {
    if (!ready) {
        if (!oled_init()) return 0;
        for (int i = 0; i < 8; i++)
            if (!oled_line(i, "")) return 0;
    }
    if (!oled_line(0, "L4  SHT30")) return 0;
    if (c.fault)
        return oled_line(2, "T  --.- C") && oled_line(4, "RH --.- %")
            && oled_line(6, "SHT30 ?");
    return metric(2, "T", c.temp, 1, "C") && metric(4, "RH", c.rh, 1, "%")
        && oled_line(6, c.alarm ? "D1  1" : "D1  0");
}

static void reset(void) {
    init();
    /* 仅调用传感器读取函数，不调用原 L4 的 sample 控制循环。 */
    (void)sample;
    State reading = {0};
    int alarm = 0, ready = 0;
    for (;;) {
        REG(0x40003000) = 0xaaaa;
        /* air_read 发送 0x2400，并分别核对温度和湿度的 CRC。 */
        int ok = air_read(&reading);
        Climate c = climate_next(alarm, ok, reading.temp, reading.air);
        alarm = c.alarm;
        led_red(c.alarm || c.fault);
        report(c);
        ready = show(c, ready);
        delay(200000);
        if (c.fault) led_red(0);
        delay(700000);
    }
}

static void fault(void) {
    REG(PORTB + 16) = 1u << 16;
    for (;;) {}
}

__attribute__((section(".vectors"), used))
const uintptr_t vectors[16] = {0x20002800, (uintptr_t)reset, [2 ... 15]=(uintptr_t)fault};
