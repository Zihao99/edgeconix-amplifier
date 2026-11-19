# firmware/

Phase B 控制板固件：STM32G431CBU6。

## 目标

- 电子音量（PGA2311）、输入选择、OLED/编码器/IR。
- 保护监控：DC/过温/电压/FAULT/看门狗。
- 上电/关机/切换 POP 控制。
- USB DFU 升级 + UART CLI。
- 单元测试 + HIL + 故障注入。

## 工具链

- `arm-none-eabi-gcc`（建议 13+）
- CMake 或 PlatformIO（二选一，最终统一）
- OpenOCD/ST-Link（SWD）
- USB DFU（STM32 ROM bootloader）

## 目录

```text
firmware/
├── app/          状态机、音量、输入、UI
├── bsp/          板级初始化、引脚、时钟
├── drivers/      PGA2311、SSD1306、编码器、IR、ADC、继电器
├── services/     保护、设置、CLI、看门狗
├── hal/          STM32 LL 封装
├── tests/        主机单元测试 + HIL
├── platformio.ini
└── README.md
```

## 依赖方向

```text
app → services → drivers → hal
bsp 只被 app/services 初始化
```

驱动不直接访问全局状态；所有硬件访问通过 HAL 接口，便于主机测试。

## 状态机

```text
BOOT → SELF_TEST → STANDBY → MUTE → RUN
         │           ▲        │      │
         └→ FAULT ←──┴────────┴──────┘
```

- 默认：继电器断开、TPA 复位/静音。
- 故障：锁存、LED/OLED 提示、继电器断开。
- 看门狗：IWDG 100ms。

## 编码规则

- C11；禁止动态内存；静态分配。
- 4 空格；clang-format；`-Wall -Wextra -Werror`。
- 中断短小；共享变量用 `volatile`/原子/临界区。
- 所有保护阈值集中在一个配置头文件，便于测试/调整。
- 不用 `printf` 浮点（除非确认栈/性能）。

## 构建与烧录（待实现）

```bash
# 示例，最终以实际工程为准
pio run -d firmware
pio run -d firmware -t upload
# 或
cmake -S firmware -B build/firmware
cmake --build build/firmware
```

## 测试

- 主机单元测试：状态机、保护阈值、音量曲线、IR 解码、设置序列化。
- HIL：目标板 + 模拟面板 + 可编程电源/电阻网络。
- 故障注入：NTC 开路/短路、FAULT 拉低、继电器不吸合、ADC 超范围。

## 状态

- [ ] 工程/工具链
- [ ] BSP/驱动
- [ ] 状态机/保护
- [ ] UI/DFU
- [ ] 测试/CI
