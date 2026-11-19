# ctrl-panel

Phase B 控制板：STM32G431 + PGA2311 + OLED/编码器/IR。

## 范围

- STM32G431CBU6：状态机、保护监控、音量、UI、USB DFU。
- PGA2311 电子音量（±5V 模拟、5V 数字、3 线 SPI）。
- −5V 电荷泵（LM2776/TPS60403）+ 滤波。
- 0.96" SSD1306 OLED（I2C）。
- EC11 编码器 + 按键。
- IR 接收（TSOP38238，NEC）。
- 电源/故障/clipping LED。
- SWD + USB-C。

## 与 amp-core 接口（10-pin IDC）

| Pin | 信号 | 说明 |
|---|---|---|
| 1 | 5V | 数字/模拟 |
| 2 | 3.3V | MCU |
| 3 | GND | |
| 4 | SPI_CS | PGA2311 |
| 5 | SPI_SCLK | |
| 6 | SPI_SDI | |
| 7 | RELAY_EN | 继电器使能 |
| 8 | TPA_MUTE | 静音 |
| 9 | TPA_FAULT | 故障 |
| 10 | ADC_AUX | 温度/电压复用（或改用 I2C） |

> 最终引脚以原理图为准；排线长度/地回流要短。

## 状态

- [ ] 原理图
- [ ] PCB
- [ ] 固件 bring-up
- [ ] 整机联调

## 注意

- 数字/模拟分区；SPI/OLED 远离模拟输入。
- PGA2311 负压要滤波；数字地与模拟地单点连接。
- 固件不能替代硬件保护；继电器默认断开。
