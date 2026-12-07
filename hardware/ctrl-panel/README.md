# ctrl-panel

Phase B 控制板：STM32G431 + OLED/编码器/IR（通过 SPI 控制位于 `amp-core` 上的 PGA2311）。

## 范围

- STM32G431CBU6：状态机、保护监控、音量控制（SPI）、UI、USB DFU。
- 0.96" SSD1306 OLED（I2C）。
- EC11 编码器 + 按键。
- IR 接收（TSOP38238，NEC）。
- 电源/故障/clipping LED。
- SWD + USB-C。

> 注：PGA2311 与 ±5V 模拟供电留在 `amp-core` 上，避免低电平模拟音频经过前面板排线引入 OLED/MCU 数字噪声。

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

- 数字排线尽量短，提供良好地回流，SPI/OLED 走线远离模拟输入区。
- 固件不能替代硬件保护；继电器默认断开，硬件故障优先级高于 MCU。
