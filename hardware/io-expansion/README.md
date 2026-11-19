# io-expansion

可选扩展板：USB DAC、蓝牙、DSP。

## 接口

- I2S：BCLK、LRCLK、DATA、MCLK（可选）。
- I2C：控制/EEPROM。
- UART：调试/控制。
- 5V、3.3V、GND。
- MUTE/FAULT（可选）。

## 候选

| 功能 | 方案 | 注意 |
|---|---|---|
| USB DAC | PCM5102A、ES9038Q2M、CM6631A | 时钟/地/电源噪声 |
| 蓝牙 | QCC 模块、ESP32 | 天线远离模拟/输出滤波；认证 |
| DSP | ADA1701/SigmaStudio、ESP32-S3 | 工具链/固件复杂度 |

## 原则

- 扩展板不改变 amp-core 的指标；插入后必须复测噪声/EMC。
- 射频模块加屏蔽罩/天线净空；必要时独立 LDO。
- 不把无线作为首版必需功能。

## 状态

- [ ] 需求/优先级
- [ ] 接口定义
- [ ] 原理图/PCB
