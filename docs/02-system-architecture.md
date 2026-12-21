# 02 · 系统架构

本文把 [范围与需求](01-scope-and-requirements.md) 变成可执行的技术架构：信号链、电源树、板卡划分、仿真、电路设计、固件、测试、仓库和里程碑。

核心原则：

1. **先核心后控制**：先把功放核心板做对、测准，再加 MCU/音量/显示。
2. **模块化**：amp-core、ctrl-panel、io-expansion 分开，DIY 者可按需组装。
3. **失效安全**：继电器默认断开，硬件保护独立于固件，固件挂了也不能输出直流。
4. **仿真先行，实测为准**：仿真用来排除明显错误和优化参数，不能替代 EVT/DVT 测量。
5. **高可复现工具链**：立创 EDA 专业版（LCEDA Pro，原生衔接 LCSC/JLCPCB；里程碑导出原理图 PDF、Gerber/BOM/CPL、3D STEP 及可选 KiCad 工程）+ ngspice + Python + arm-none-eabi-gcc。
6. **成本是设计输入**：每个器件都要问“能不能去掉/替代/用 Basic 件”。

---

## 1. 系统总览

```text
                         ┌──────────────────────────────────────────────────────────┐
 RCA L/R ──► ESD/RF ──► 缓冲 ──► 音量 ──► 单端转差分 ──► TPA3255 ──► LC滤波 ──► 继电器 ──► 接线柱
              │          OPA1656  PGA2311    OPA1656      2×BTL      10µH/1µF   2×SPST
              │            │         │          │            │
              │            │         │          │            ├── FAULT / CLIP_OTW
              │            │         │          │            └── NTC / PVDD sense
              │            │         │          │
              │            └─────────┴──────────┴──► MCU (STM32G431)
              │                                      ├── SPI → PGA2311
              │                                      ├── I2C → OLED
              │                                      ├── TIM → 编码器
              │                                      ├── GPIO → 继电器/MUTE/RESET
              │                                      ├── ADC → 温度/电压/电流
              │                                      └── USB → DFU / CLI
              │
 24V SELV ──► 反接/TVS/保险丝/软启动 ──► bulk caps ──► PVDD
                    │
                    ├── 24V→12V buck ──► 12V (TPA VDD/GVDD, 继电器, 风扇)
                    │        ├── 12V→5V buck ──► 5V digital
                    │        │        ├── 3.3V LDO ──► MCU/逻辑
                    │        │        └── 电荷泵 ──► -5V analog
                    │        └── 5V analog LDO ──► +5V analog
                    └── PVDD sense / 可选电流检测
```

> 图中 MCU、PGA2311、OLED/编码器属于 **Phase B**。v1 只做 amp-core：缓冲 + 单端转差分 + TPA3255 + 保护 + 电源，固定增益；PGA2311 位置用 0Ω 旁路，MCU 接口可先不装。

### 分层视图

| 层 | 内容 | 变更频率 |
|---|---|---|
| 需求层 | 指标、成本、场景、边界 | 低 |
| 系统层 | 信号链、电源树、板卡划分 | 低 |
| 电路层 | 原理图、器件、参数 | 中 |
| 布局层 | 叠层、placement、routing、热 | 中 |
| 固件层 | 状态机、驱动、保护、UI | 高 |
| 验证层 | 仿真、测量、烧机、EMC | 高 |
| 发布层 | BOM、Gerber、文档、许可证 | 低 |

---

## 2. 信号链

### 2.1 输入级

- **接口**：RCA 单端，输入阻抗 47kΩ；预留 XLR/差分扩展。
- **保护**：TVS（如 SRV05-4 或 PESD）、RF 滤波（1kΩ 串联 + 100pF 到地，或铁氧体 + 100pF；不要用 47k 直接配 100pF，否则 20kHz 就被衰减）、DC 隔直（2.2–4.7µF 薄膜电容或音频级无极电解；**禁止在音频主通路串联 X7R/X5R 陶瓷电容**，避免电压系数引入低频 THD 恶化）。
- **缓冲**：OPA1656（双运放，3.9nV/√Hz，0.0001% THD，轨到轨输出）或 OPA1678 低成本轨到轨版（不要在 ±5V 下用 NE5532，其非轨到轨摆幅约 ±3V 会在 2.5Vrms 输入时削顶）。
- **增益**：缓冲 0dB；TPA3255 固定 21.5dB，24V 下为了用 2Vrms 源打到满功率，差分驱动默认约 −3dB，另留 0dB/+6dB 跳线适配低输出源。
- **电源**：±5V 模拟轨；输出 AC 耦合到下一级。

> TPA3255 输入内部偏置约 AVDD/2 ≈ 3.5–3.9V，输入阻抗 20kΩ，最大输入 7Vpp。模拟前级的输出通过隔直电容接到 TPA3255，TPA3255 自己建立直流工作点。

### 2.2 音量（Phase B）

- **PGA2311**：立体声，±5V 模拟 + 5V 数字，0.5dB 步进，+31.5 至 −95.5dB，120dB 动态范围，THD+N 0.0002%（A 级）。
- **接口**：3 线串行（CS/SCLK/SDI），接 MCU SPI。
- **负压**：LM27761（集成低噪声负压 LDO，推荐）或 LM2776（200mA）/ TPS60403（60mA）电荷泵 + LC/RC 滤波从 +5V 生成 −5V，**布置在 amp-core 上**，确保 Phase A 独立工作时 OPA1656 已有 ±5V 供电，Phase B 装上 PGA2311 后直接复用，无需经排线传模拟电源。按运放 + PGA 的总电流留 2× 余量。
- **旁路**：PGA2311 封装留在 **amp-core** 上（不要把低电平模拟音频引到 ctrl-panel 排线）；Phase A 不贴 PGA2311，用 0Ω 跳线直通，Phase B 通过 10-pin IDC 排线走 SPI 控制。
- **增益限制**：固件只使用 0 至 −95.5dB，禁止 PGA2311 的正增益，避免 TPA3255 输入削顶。

### 2.3 单端转差分

- 用 OPA1656 双运放组成差分驱动器（每声道 2 个运放），默认 −3dB；跳线可选 0dB/+6dB，用于低输出源。
- 2Vrms 源在 −3dB 时给 TPA3255 约 1.41Vrms 差分；0dB 跳线只建议用于 ≤1.4Vrms 源，+6dB 只用于 ≤0.7Vrms 源，避免超过 TPA3255 的 7Vpp 输入上限。
- 输出最大不超过 TPA3255 的 7Vpp。
- 共模抑制由 0.1% 电阻保证；布局上四颗电阻对称。
- 输出 AC 耦合到 TPA3255 的 INPUT_A/B、INPUT_C/D。

### 2.4 功率级

- **TPA3255DDVR**，2×BTL 立体声，M1=M2=0，PVDD 24V 降额使用。
- **增益**：固定 21.5dB（约 11.9×）。
- **开关频率**：450kHz（FREQ_ADJ 按 datasheet 设置；也可用 600kHz 权衡 EMI/损耗）。
- **输出滤波**：10µH + 0.68µF/100V（并 47nF 高频旁路；48V 升级用 250V），屏蔽电感，饱和电流 ≥12A（覆盖 4Ω 峰值），DCR ≤10mΩ；配差分 Zobel（15Ω/2W + 0.47µF）用于空载/容性负载阻尼（经 `sim/output-filter/lc_filter.sp` 验证：原 10µH+1µF 草案在 8Ω@20kHz 抬升 +1.43dB，调参至 0.68µF+Zobel 后 8Ω +0.97dB、4Ω −0.60dB、450kHz −35.3dB、空载峰 +8.5dB）。
- **Bootstrap**：0.033µF/25V，按 datasheet。
- **Decoupling**：PVDD 每个半桥 0.1µF/50V + 10µF/50V；bulk 4×1500–2200µF/35V（48V 升级换 63V）。
- **Snubber**：每个输出 100Ω + 100pF（按 EVM），抑制振铃。
- **保护**：TPA3255 自带欠压/过流/短路/过温/削波保护；**不含输出 DC 保护**，外部必须做 DC 检测 + 继电器。FAULT、CLIP_OTW 开漏输出到 MCU。
- **散热**：PowerPAD 朝上，导热垫压铝散热器；详见第 11 节。
- **升级**：同一平台/尽可能复用 PCB 布局，预留 48V 路径（63V bulk cap、100V 前级、48V 电源、重新核算热/增益）；v1 BOM 不装 48V 专用件。

### 2.5 输出与保护

- LC 滤波后接 **2×SPST 继电器**（默认断开；如需故障时双线完全隔离，可升级为 2×DPST），再接 4mm 接线柱。
- **DC 检测**：BTL 架构下单电源 24V 正常工作时，`SPK+` 与 `SPK−` 对地均偏置在 `PVDD/2 ≈ +12V`，因此**不能直接做单端对地 ±2V 窗口比较**，必须检测**差分直流** `V(SPK+) − V(SPK−)`。每声道经平衡高阻分压 + ≤1Hz 差分低通（或 2 阶 2Hz）后送 ±2V 窗口比较器，延时 0.5–1s（避免 20Hz 大信号误触发）。故障时先拉低 TPA3255 `RESET` 停机，再断开继电器，避免 24V DC 断弧。
- **继电器驱动**：NPN 低边驱动 + 续流二极管；MCU 使能（或 Phase A 模拟延时监控）与硬件比较器形成“与”逻辑，任一故障拉低。
- **开机时序**：上电 → 辅助电源稳定 → **先释放 TPA3255 RESET**（继电器保持**断开**）→ 延时 300–500ms 待输出稳定到 `PVDD/2` 且差分 DC 检测正常 → **继电器吸合**（避免 `C_START` 上电斜坡期间的不对称 POP）。
- **关机时序**：检测 24V 掉电（brownout）→ **立即断开继电器** → 拉低 TPA3255 `RESET` → 辅助电源掉电。
- **Phase A 独立时序**：Phase A 无 MCU，由板载纯模拟电压监控 IC（如 24V 掉电检测 + RC 延时器）独立完成上电延时与掉电快断。

### 2.6 增益结构

| 节点 | 标称 | 最大 | 备注 |
|---|---|---|---|
| 源输出 | 2Vrms | 2.5Vrms | 常见 DAC/CD |
| 输入缓冲 | 2Vrms | 2.5Vrms | 0dB |
| PGA2311 | 2Vrms | 2.5Vrms | 0dB 最大，只衰减不加增益 |
| 差分驱动 | 1.41Vrms diff | 2.47Vrms diff | 默认 −3dB；0/+6dB 跳线适配低输出源 |
| TPA3255 输入 | 1.41Vrms diff | 7Vpp | 内部偏置 3.5–3.9V |
| TPA3255 输出 | ~15.2–15.5Vrms（1% THD 估算） | 16.97Vrms（24V 理想无损） | 21.5dB；需扣除 Rds(on)/DCR/死区与电源跌落 |
| 8Ω 功率 | 25–30W（24V 偏紧） | ~36W（24V 理想理论） | 24.0V 下 1% THD 实际约 26–29W，需 EVM 实测确认 |
| 4Ω 功率 | 50W | ~72W（24V 理想理论） | 1% THD 约 50–55W，受电源/热/保护限制 |

> 24V 理想无损峰值为 `24/√2 = 16.97Vrms`，但扣除 TPA3255 MOSFET `Rds(on)`（BTL 约 170mΩ）、电感 DCR、继电器/走线压降及最大调制比（~96%）后，24.0V 下 8Ω 1% THD 实测通常在 25–29W 区间，30W 指标偏紧（需在 EVT 实测确认，或将 8Ω 连续标称保守定为 25W）。48V 升级后同一平台可到 2×100W/4Ω 级别。

---

## 3. 电源树

### 3.1 输入保护与 PVDD

```text
XT60 24V ──► 保险丝 10A ──► TVS ──► P-MOS 反接保护 ──► 软启动 ──► bulk caps ──► PVDD
                                                                              │
                                                                              ├── 4×1500–2200µF/35V
                                                                              ├── 10µF/50V ×4
                                                                              └── 0.1µF/50V ×8
```

- **电源电压**：24V 标称（24V±5%，≤26.4V），远离 TPA3255 的 53.5V 推荐上限；48V 升级版另做 BOM/热复核。
- **保险丝**：10A 汽车片式或 5×20mm 延时保险丝；24V/6A 额定下可用 7.5–10A。可选自恢复 PTC（但大电流下压降/发热要算）。
- **TVS**：24V 下选型比 48V 容易得多。SMBJ30A 之类 standoff 30V、钳位约 48V，低于 TPA3255 的 69V 绝对最大；仍需核对能量和电源 OVP。
- **反接**：40–60V P-MOS（按 Rds(on)/电流选型）低损耗；48V 升级需换 100V 级。栅极稳压/钳位。
- **软启动**：NTC + 延时继电器旁路，或 P-MOS + 电阻 + 延时旁路；抑制 bulk cap 充电浪涌，避免 NTC 在 6A 下持续耗散。
- **母线泵浦**：Class D 单电源在低频大信号时 PVDD 会抬升；24V 下比 48V 轻，但 bulk cap 和电源吸收能力仍要够，20Hz 满功率测试必须做。

### 3.2 辅助电源

| 轨 | 方案 | 负载 | 备注 |
|---|---|---|---|
| 12V | LM5164（100V/1A，兼容 48V 升级）或 MP4560（55V 级，24V 成本版） buck | TPA3255 VDD/GVDD ~50mA，继电器 ~60mA，风扇 ~100mA | 24V 输入；48V 升级选 100V 级 |
| 5V digital | MP2315（24V/3A） buck | MCU/OLED/PGA 数字 ~100mA | 12V 输入 |
| 3.3V | TPS7A2033 低噪声 LDO | MCU/逻辑 ~80mA | 5V digital 输入（Vin max 6.5V，压差合适） |
| +5V analog | TPS7A2650 / ADP7118-5.0（18V 输入级低噪声 LDO） | 运放/PGA 模拟 ~35mA | **直接由 12V 输入**（不能用 5V 进 5V LDO，也不能把 12V 接到 6.5V 耐压的 TPS7A20）；功耗仅 ~0.25W |
| −5V analog | LM27761（电荷泵+内置低噪声负压 LDO）或 LM2776 + LC/RC | PGA2311 + 运放 ~35mA | **放在 amp-core 上**，从 +5V analog 生成；按 2× 余量选型 |
| PVDD sense | 分压 1/10 + RC | ADC | 24V → 2.4V（48V 升级改 1/20） |
| 电流 sense（可选） | 2mΩ shunt + INA240 | ADC | 6A → 12mV → 240mV |

### 3.3 功耗预算

| 状态 | PVDD | 12V | 5V | 3.3V | 总功耗（估算） |
|---|---|---|---|---|---|
| 待机（继电器断开） | 0 | 10mA | 20mA | 10mA | < 0.5W（Phase B；v1 用机械开关断 24V，关机为 0W） |
| 空闲（继电器吸合） | 2.5W | 100mA | 50mA | 50mA | ~4W |
| 2×30W/8Ω 连续 | 69W | 120mA | 50mA | 50mA | ~70W（效率 ~87%） |
| 2×50W/4Ω 连续 | 115W | 120mA | 50mA | 50mA | ~117W（效率 ~87%） |
| 峰值（音乐） | 140W 短时 | 150mA | 50mA | 50mA | 受电源/热限制 |

> 24V/6A 电源可覆盖 2×50W/4Ω 连续（约 4.8A）并留一定余量；2×60W/4Ω 峰值建议 24V/7.5A。48V 升级版重新核算电流/线径/保险丝。

---

## 4. 板卡划分与接口

### 4.1 amp-core（必做）

- 尺寸 `100×95mm`（JLCPCB `≤100×100mm` 4 层特惠档内），4 层。
- 内容：24V 输入保护、辅助电源（含 ±5V 模拟轨）、输入缓冲/差分驱动、PGA2311 预留位（Phase A 0Ω 旁路）、TPA3255、输出滤波、BTL 差分 DC 保护/模拟上电延时/继电器、连接器、测试点。
- 可独立工作：固定增益，接 24V 和音箱即可。

### 4.2 ctrl-panel（Phase B）

- 尺寸目标 ≤60×40mm，2 层。
- 内容：STM32G431、编码器、OLED、IR、LED、SWD/USB（**不放 PGA2311 和模拟音频通路**，避免低电平模拟信号经排线引入数字/OLED 噪声）。
- 通过 10-pin IDC 与 amp-core 连接：5V、3.3V、GND、SPI（控制 amp-core 上的 PGA2311）、继电器使能、MUTE/RESET、FAULT、ADC（温度/电压）。

> 也可以把 MCU 直接放在 amp-core 上，减少排线；但模拟/数字分区和调试便利性变差。Phase B 先用独立小板验证，再决定是否合并。

### 4.3 io-expansion（可选）

- I2S（BCLK/LRCLK/DATA）、I2C、UART、5V/3.3V、GND、MUTE/FAULT。
- 用于 USB DAC、蓝牙模块、DSP 板。
- 射频模块必须远离模拟输入和输出滤波，必要时加屏蔽罩。

### 4.4 psu（外置）

- 24V/6A 带认证开关电源，XT60 输出。
- 不纳入 PCB BOM；发布时给出推荐型号/参数和替代。
- 可选购线性电源，但成本和重量高。

### 4.5 接口表

| 连接器 | 信号 | 规格 | 备注 |
|---|---|---|---|
| J1 | 24V IN | XT60，10A | 防呆、可锁 |
| J2 | SPK L/R | 4mm 接线柱 | 继电器后 |
| J3 | RCA L/R | 镀金 RCA | ESD/RF 保护 |
| J4 | CTRL | 2×5 IDC 2.54mm | 到 ctrl-panel |
| J5 | EXP | 2×6 2.54mm | I2S/I2C/UART/电源 |
| J6 | SWD | 2×3 2.54mm | 调试/烧录 |
| J7 | USB-C | USB 2.0 | DFU/CLI（Phase B） |
| J8 | FAN | 2-pin 12V | 可选 |
| J9 | NTC | 2-pin | 散热器温度 |

---

## 5. 关键电路模块

### 5.1 TPA3255 功率级

- **模式**：M1=M2=0 → 2×BTL 立体声，PVDD 24V。
- **输入**：差分，AC 耦合；每输入 10µF + 100pF；输入阻抗 20kΩ。
- **增益**：固定 21.5dB，不能通过引脚改；24V 下系统增益靠输入级约 −3dB 衰减 + 跳线，详见 2.6。
- **输出滤波**：10µH + 0.68µF/100V（并 47nF 高频旁路；48V 升级用 250V），4 个半桥；电感饱和 ≥12A，DCR ≤10mΩ；差分 Zobel（15Ω/2W + 0.47µF）。
- **Bootstrap**：0.033µF/25V ×4，靠近 BST 引脚。
- **VDD/GVDD**：12V，10µF + 0.1µF；GVDD 每个半桥 0.1µF。
- **C_START**：按 datasheet 选电容，决定启动斜坡。
- **OC_ADJ**：按目标限流设置电阻；24V 下不要直接套 48V EVM 的限流点，先用 EVM 值再实测调整。
- **FREQ_ADJ**：450kHz；预留 600kHz 选项（改电阻）。
- **FAULT/CLIP_OTW**：10k 上拉到 3.3V，接 MCU；未用时不悬空。
- **RESET**：10k **下拉**到 GND，默认复位；Phase A 由板载模拟上电延时/欠压监控电路在电源稳定后释放，Phase B 由 MCU 自检通过后拉高释放。不要用上拉，否则电源未稳时芯片可能已经开始开关。
- **M1/M2**：2×BTL 模式直接接 GND，不能悬空。
- **PowerPAD**：大面积敷铜 + 导热垫 + 散热器；不能只靠 PCB 铜箔。
- **极性**：TPA3255 输入到输出是反相的；PCB 丝印/接线定义要确认绝对相位，避免左右声道/音箱极性搞反。

### 5.2 输入缓冲与差分驱动

- OPA1656 双运放 ×3（每声道缓冲 + 差分驱动 2 个运放）。
- 电源 ±5V，0.1µF + 10µF 去耦；模拟地与功率地在 amp-core 单点汇合。
- 输入 RF 滤波：1kΩ 串联 + 100pF 到地（或铁氧体 + 100pF）；TVS 靠近 RCA。
- 差分电阻 0.1% 薄膜，匹配布局；共模抑制 >60dB。
- 输出隔直 2.2–4.7µF/16V 薄膜电容（或音频级无极电解），靠近 TPA3255；避免 X7R 陶瓷引入低频失真。

### 5.3 音量（Phase B）

- PGA2311：±5V 模拟、5V 数字；3 线 SPI。
- 输入来自缓冲，输出到差分驱动；输入源阻抗 <600Ω。
- −5V 电荷泵：LM2776/TPS60403 + 10µF/10µF + 铁氧体 + 10Ω/100µF RC。
- 数字地与模拟地在 PGA2311 下方单点连接；SPI 线远离模拟输入。
- 旁路：Phase A 用 0Ω 跳过；PCB 同时保留两者。

### 5.4 保护

```text
SPK+ ──┐
       ├──► 平衡高阻分压 + ≤1Hz 差分 LPF ──► 差分窗口比较器(±2V) ──┐
SPK− ──┘                                                           │
                                                                   ├──► 故障锁存 ──► 继电器驱动 AND
TPA FAULT ─────────────────────────────────────────────────────────┤
NTC/过温 ──► 比较器 ───────────────────────────────────────────────┤
上电延时 / 24V Brownout / MCU 使能 ────────────────────────────────┘
```

- **DC 检测**：BTL 输出正常时 `SPK+` 与 `SPK−` 对地均处于 `PVDD/2 ≈ +12V`，必须做**差分 DC 检测**（`V(SPK+) − V(SPK−)`），禁止直接单端对地比较。采用平衡高阻分压/钳位 + ≤1Hz 差分低通（或 2 阶 2Hz）+ ±2V 窗口比较器，延时 0.5–1s，避免 20Hz 大信号误触发。
- **继电器**：2×SPST（断开每声道单侧；若需双线完全隔离可升级 2×DPST），12V 线圈，默认断开；NPN 驱动 + 1N4148 续流。**必须核对继电器的 DC 断弧能力**——扬声器保护可能在 24V DC 故障下断开，AC 额定值不能直接套用；故障时硬件同步拉低 TPA3255 `RESET` 切断输出，降低继电器断弧压力。
- **硬件优先**：比较器故障时直接拉低继电器驱动，不依赖 MCU。
- **MCU 二级**：ADC 监测 PVDD/12V/5V/3.3V/NTC，FAULT 计数，故障日志。
- **看门狗**：STM32 IWDG；复位后继电器默认断开。
- **反接/浪涌**：P-MOS + TVS + 保险丝 + NTC。

### 5.5 MCU 与 UI（Phase B）

- **MCU**：STM32G431CBU6（128KB flash，32KB RAM，USB，2×ADC，比较器，运放）。
- **时钟**：8MHz HSE + PLL；或 HSI 16MHz（USB 需 HSE）。
- **显示**：0.96" SSD1306 OLED，I2C。
- **输入**：EC11 编码器 + 按键；IR TSOP38238（NEC）。
- **指示**：电源 LED、故障 LED、 clipping LED。
- **调试**：SWD 4-pin + USB-C（DFU/CLI）。
- **扩展**：I2S、UART、I2C、5V/3.3V。

### 5.6 扩展板

- USB DAC：PCM5102A/ES9038Q2M 等，I2S 到扩展口；注意时钟和地。
- 蓝牙：QCC/ESP32 模块，天线远离模拟；必要时加屏蔽。
- DSP：ADA1701/SigmaStudio 或 ESP32-S3；需要额外的固件/工具链。
- 扩展板不改变 amp-core 的指标；插入时要做噪声/EMC 复测。

---

## 6. 仿真架构

### 6.1 工具链

| 工具 | 用途 | 备注 |
|---|---|---|
| ngspice | 模拟电路 AC/DC/transient/noise/Monte Carlo | 开源、CI 友好 |
| Python (numpy/scipy/matplotlib) | 滤波器综合、数据分析、热/功率/成本模型 | 脚本化、可复现 |
| KiCad + ngspice | 原理图级仿真 | 可选，最终以独立 testbench 为准 |
| FreeCAD | 机械/热 | 可选 |

### 6.2 仿真对象与门槛

| 模块 | 测试台 | 模型 | 输出 | 门槛 |
|---|---|---|---|---|
| 输入缓冲 | `sim/input/buffer_ac.sp` | OPA1656 TI 模型 | 增益/频响/THD/噪声 | 20Hz–20kHz ±0.1dB；THD <0.001%；输出噪声 <10µV |
| 差分驱动 | `sim/input/diff_driver.sp` | OPA1656 | 增益/CMRR/THD/摆幅 | CMRR >60dB；THD <0.001%；7Vpp 不削顶 |
| 输出滤波 | `sim/output-filter/lc_filter.sp` | 理想 L/C + DCR/ESR | 频响/Q/阻抗/振铃 | 20kHz 前 peaking <1dB；450kHz 衰减 >35dB；4/8/开路稳定 |
| 输出滤波容差 | `sim/output-filter/monte_carlo.py` | 10% L/C 容差 | 极点/峰值分布 | 最坏情况 peaking <2dB；无持续振荡 |
| PFFB（独立版） | `sim/output-filter/pffb_loop.sp` | TPA3255 行为模型 | 环路增益/相位/方波 | 负载 PM >45°、GM >10dB；空载 PM >20° 且无持续振荡；24V 参数需重新推导 |
| DC 保护 | `sim/protection/dc_detect.sp` | 比较器 + RC | 阈值/延时/误触发 | 2V 时 0.5–1s 断开；20Hz 满功率不误触发 |
| 电源小信号 | `sim/power/buck_ripple.sp` | buck 平均模型 | 纹波/负载瞬态 | 12V 纹波 <20mV；5V <5mV；3.3V <3mV |
| 热 | `sim/thermal/thermal_model.py` | 1D RC + datasheet θ | 结温/壳温/散热器 | 2×30W/25°C 结温 <100°C；2×50W/4Ω 短时 <125°C |
| 系统 | `sim/system/budget.py` | 效率/功率/成本 | 电流/功耗/BOM | 24V/6A 覆盖 2×50W/4Ω；BOM ≤ 目标 |

### 6.3 目录约定

```text
sim/
├── README.md
├── input/
│   ├── buffer_ac.sp
│   ├── diff_driver.sp
│   └── expected.md
├── output-filter/
│   ├── lc_filter.sp
│   ├── monte_carlo.py
│   └── expected.md
├── protection/
│   ├── dc_detect.sp
│   └── expected.md
├── power/
│   ├── buck_ripple.sp
│   └── expected.md
├── thermal/
│   ├── thermal_model.py
│   └── expected.md
└── system/
    ├── budget.py
    └── expected.md
```

- 每个 testbench 必须在文件头注释：目的、输入、输出、门槛、模型来源。
- ngspice 用 `.meas`/`.assert` 或 Python 后处理做 pass/fail；CI 运行 `make sim`。
- 仿真输出 CSV/PNG 不放主分支大文件；结论写进 `expected.md` 和测量报告。

### 6.4 仿真边界

- TPA3255 没有公开的完整 SPICE 模型；用行为/平均模型 + EVM/样机实测校准。
- EMI、热、扬声器复杂阻抗、PCB 寄生参数不能只靠仿真；必须实测。
- PFFB 的稳定性 TI 明确建议时域方波 + 全负载/空载测试，仿真只做筛选。
- TI PFFB 应用笔记的元件值针对约 51V；24V PFFB 必须重新推导/实测，或把 PFFB 独立版做成 48V。

---

## 7. 电路设计流程

### 7.1 硬件工程组织（立创 EDA 专业版为主，里程碑附 PDF / 可选 KiCad 导出）

```text
hardware/
├── amp-core/
│   ├── README.md
│   ├── schematic-guide.md      5 张子图逐引脚设计与检查清单
│   ├── source/                 立创 EDA 专业版离线工程源文件（里程碑提交）
│   ├── exports/
│   │   ├── amp-core-sch.pdf    完整层次化原理图 PDF（便于直接审阅）
│   │   ├── amp-core.step       整板 3D 模型（供机械/散热干涉核对）
│   │   └── kicad/              可选：从 LCEDA Pro 导出的 KiCad 兼容工程
│   └── sheets 逻辑划分（在 LCEDA Pro 内分 5 张图页）：
│       ├── 01-power            24V 输入保护、反接/软启动、12V/5V/3.3V/±5V 辅助电源
│       ├── 02-input            RCA ESD/RF、3.3µF 隔直、OPA1656 缓冲/差分、PGA2311 预留位
│       ├── 03-amp              TPA3255DDVR 功率级、10µH/0.68µF/47nF + 15Ω/0.47µF Zobel
│       ├── 04-protection       BTL 差分 DC 检测、LM393、TPS3808G01 延时/掉电、G5LE 继电器
│       └── 05-connectors       XT60、4mm 接线柱、RCA、10-pin IDC、12-pin EXP、测试点
├── ctrl-panel/
├── io-expansion/
└── libs/
```

- **LCSC 绑定**：在 LCEDA Pro 中直接绑定立创商城器件（自动关联 LCSC C 料号、封装、3D 模型与贴片方向），并把最终导出的 BOM 回填同步到 `tools/bom/amp-core-v1.csv`，用 `make bom` 做红线校验。
- 原生目录随设计提交，导出与评审见 [Rev A](../hardware/amp-core/README.md)。
- 层次化原理图按上述 5 张图页拆分；电源/功率/模拟/数字分区分明。
- 网络类：`PVDD`、`12V`、`5V`、`3V3`、`AUDIO`、`HV`、`GND`。
- 测试点：PVDD、12V、5V、3.3V、+5VA、−5VA、GND、TPA FAULT、CLIP、RESET、输入/输出。

### 7.2 设计规则（初版）

| 项目 | 规则 |
|---|---|
| 层数 | amp-core 4 层；ctrl-panel 2 层 |
| 铜厚 | 外层 1oz（可选 2oz）；内层 1oz |
| 最小线宽/间距 | 0.15mm/0.15mm（信号）；功率路径按电流计算 |
| 过孔 | 0.3/0.6mm；TPA3255DDVR 为**顶部** PowerPAD（底部无裸露散热焊盘），主热路径向上经导热垫到散热器，芯片周边/下方仍布接地过孔阵列辅助回流与辅散热 |
| 24V 间距 | ≥0.8mm（最终按 IPC-2221 复核；48V 升级再复核） |
| 模拟/数字 | 单点连接；模拟区下方完整 GND |
| 功率环路 | PVDD→半桥→GND 面积最小；输出滤波器靠近芯片 |
| 丝印 | 连接器、极性、警告、版本号 |

### 7.3 布局顺序

1. 连接器、安装孔、散热器禁布区。
2. 24V 输入保护、bulk cap、TPA3255、输出滤波、继电器。
3. 辅助电源（buck/LDO）远离模拟输入。
4. 输入缓冲/差分驱动靠近 RCA 和 TPA3255。
5. MCU/显示/数字接口远离输出滤波和电源。
6. 最后铺地/电源平面，检查回流路径。

### 7.4 评审与输出

- ERC 零错误；所有 warning 有解释。
- DRC 零错误；24V 间距/爬电/热焊盘复核。
- 生成 BOM、CPL、Gerber、钻孔、装配图、iBOM。
- 设计评审记录写入 `docs/reviews/`。

---

## 8. 固件架构（Phase B）

### 8.1 分层

```text
firmware/
├── app/            状态机、音量、输入选择、UI 逻辑
├── bsp/            板级初始化、引脚映射、时钟
├── drivers/        PGA2311、SSD1306、编码器、IR、ADC、继电器
├── services/       保护、设置存储、CLI、看门狗
├── hal/            STM32 LL 封装
├── tests/          主机单元测试 + HIL
├── platformio.ini
└── README.md
```

依赖方向：`app → services → drivers → hal`；`bsp` 只被 `app`/`services` 初始化。驱动不直接碰全局状态。

### 8.2 状态机

```text
BOOT ──► SELF_TEST ──► STANDBY ──► MUTE ──► RUN
  │          │             ▲          │        │
  │          └──► FAULT ◄──┴──────────┴────────┘
  └──────────────────► FAULT
```

| 状态 | 继电器 | TPA RESET/MUTE | 说明 |
|---|---|---|---|
| BOOT | 断开 | 复位/静音 | 时钟/GPIO 安全初始化 |
| SELF_TEST | 断开 | 静音 | 检查 12V/5V/3.3V、NTC、DC、FAULT |
| STANDBY | 断开 | 复位 | 等待用户 |
| MUTE | 断开 | 静音 | 切换输入/音量/保护延时 |
| RUN | 吸合 | 解除静音 | 正常运行 |
| FAULT | 断开 | 复位 | 锁存故障，LED/OLED 提示 |

### 8.3 保护与安全

- **硬件优先**：DC 比较器可直接拉低继电器驱动；MCU 只是二级。
- **默认安全**：上电/复位/看门狗/掉电 → 继电器断开、TPA 复位。
- **看门狗**：IWDG 100ms；主循环喂狗；卡死自动复位。
- **故障锁存**：DC/过流/过温/欠压/过压分别计数；严重故障需断电重启。
- **去抖/迟滞**：温度警告/关断、电压阈值、编码器、按键。
- **故障注入测试**：模拟 NTC 开路/短路、FAULT 拉低、继电器不吸合、ADC 超范围。

### 8.4 设置与升级

- 设置：音量、输入、亮度、增益、静音记忆；双页 flash 磨损均衡。
- 升级：USB DFU（BOOT0 按键）或 SWD；发布 `.bin`/`.hex`/`.dfu`。
- 版本：`MAJOR.MINOR.PATCH` + git hash；OLED/CLI 可查。
- 回滚：保留上一版设置兼容；不兼容时恢复默认。

### 8.5 测试

- 主机单元测试：状态机、保护阈值、音量曲线、IR 解码、设置序列化。
- HIL：Nucleo/目标板 + 模拟面板 + 可编程电源/电阻网络。
- CI：`arm-none-eabi-gcc` 构建、`clang-format`、`cppcheck`、主机测试。

---

## 9. 测试与验证架构

### 9.1 台架

```text
信号源/音频分析仪 ──► DUT ──► 4Ω/8Ω 假负载
        │                         │
        └── 参考/回环              └── 示波器/差分探头
24V/10A 电源 ──► DUT
温度记录 ──► 热电偶/热像仪
```

### 9.2 设备

| 设备 | 用途 | 备注 |
|---|---|---|
| QA403 或 E1DA Cosmos ADC + 陷波器 | THD+N/SNR/频响/IMD | QA403 更省事；E1DA 更便宜 |
| 24V/10A 可调电源 | 供电/限流 | 带 CC/CV、远程 sense 更好；48V 升级另备 |
| 4Ω/8Ω 200W 无感假负载 | 功率测试 | 散热器 + 风扇 |
| 100MHz 示波器 + 差分探头 | PWM/输出/保护 | 差分探头必要 |
| 6.5 位 DMM | 电压/电流/温度 | 至少 4.5 位 |
| 信号发生器 | 1kHz/20Hz/20kHz/方波 | 低失真 |
| 热像仪/热电偶 | 热测试 | 结温推算 |
| 近场探头/频谱仪 | EMC 预扫描 | 可选/借用 |

### 9.3 测试矩阵

| 类别 | 测试 | 条件 | 门槛 |
|---|---|---|---|
| 静态 | 空载电流、各路电压、继电器时序 | 24V | 见需求 |
| THD+N | 1W/8Ω、30W/8Ω、50W/4Ω | 1kHz，20Hz–20kHz BW | 见需求 |
| THD+N vs 频率 | 20Hz–20kHz | 1W/8Ω、10W/8Ω | 见需求 |
| SNR/噪声 | A-weighted，输入短路 | 额定输出参考 | >108dB，<100µV |
| 频响 | 20Hz–20kHz | 8Ω/4Ω | ±0.5dB（PFFB）；±1dB（标准） |
| 输出阻抗 | 1kHz/20Hz/20kHz | 8Ω | <100mΩ（PFFB 版 <50mΩ） |
| 串扰 | 1kHz/10kHz | 额定输入 | <−75/−60dB |
| IMD | 19+20kHz | 1:1 | <0.05% |
| 效率/空闲 | 30W/8Ω，无信号 | 24V | >88%，<4W |
| 保护 | DC/短路/过温/反接/欠压 | 故障注入 | 不损坏，正确断开 |
| POP | 开/关机/静音/切换 | 示波器+听感 | 无可闻 POP |
| 热 | 2×30W/8Ω/25°C，2×30W/8Ω/40°C | 连续 | 结温 <100/125°C |
| EMC | 近场/预扫描 | 450kHz 谐波 | 有裕量，不宣称认证 |

### 9.4 自动化与数据

- `tools/measure/`：Python 脚本，支持 QA40x API/E1DA 录波；生成 CSV/PNG。
- 每个测试输出 JSON 元数据：日期、样机编号、固件版本、电源、负载、温度、设备。
- 数据目录：`docs/measurements/YYYY-MM-DD-<rev>/`，含 `README.md`、`raw/`、`plots/`、`summary.md`。
- 基线：v1.0 的测量数据作为 golden baseline；后续版本做回归对比。

---

## 10. 仓库架构

```text
.
├── README.md
├── Makefile
├── docs/
│   ├── 01-scope-and-requirements.md
│   ├── 02-system-architecture.md
│   ├── 03-roadmap.md
│   ├── 04-risk-register.md
│   ├── licensing.md
│   ├── adr/
│   │   ├── 0001-power-stage-topology.md
│   │   ├── 0002-power-input-and-safety.md
│   │   └── 0003-control-volume-and-firmware.md
│   └── measurements/
│       └── README.md
├── hardware/
│   ├── README.md
│   ├── amp-core/
│   ├── ctrl-panel/
│   ├── io-expansion/
│   └── libs/
├── sim/
│   ├── README.md
│   ├── input/
│   ├── output-filter/
│   ├── protection/
│   ├── power/
│   ├── thermal/
│   └── system/
├── firmware/
│   ├── README.md
│   ├── app/
│   ├── bsp/
│   ├── drivers/
│   ├── services/
│   ├── hal/
│   └── tests/
├── tools/
│   ├── README.md
│   ├── run_sims.sh
│   ├── kicad_check.sh
│   ├── bom/
│   └── measure/
├── mechanical/
│   ├── README.md
│   ├── enclosure/
│   └── 3d-print/
├── fab/
│   └── README.md
└── .github/
    └── workflows/
        └── README.md
```

### 版本与命名

- 硬件 tag：`hw-v1.0.0`、`hw-v1.1.0`；PCB 丝印含 `ECA-1 REV A`。
- 固件 tag：`fw-v1.0.0`；版本号 `MAJOR.MINOR.PATCH`。
- 发布 tag：`release-v1.0.0`，包含硬件+固件+文档+测量报告。
- 分支：`main` 保护；功能分支 `feat/...`、`fix/...`；PR 必须过 CI/review。

---

## 11. 机械与结构

### 11.1 机箱概念

- 铝型材机箱，200×150×60mm，净空见[机箱选型](../mechanical/enclosure/README.md)；前面板 3mm 铝，后板 2mm 铝。
- 顶板/底板兼散热器；TPA3255 通过导热垫压到顶部铝板。
- 前面板：编码器、OLED、电源/故障 LED（Phase B）。
- 后面板：RCA L/R、接线柱 L/R、XT60、电源开关、保险丝座。
- 底部：4×脚垫；内部：PCB 4×M3 铜柱。

### 11.2 热路径

```text
TPA3255 PowerPAD（顶部）
  → 导热垫 0.5mm/6–8W/mK（1.5mm 仅作仿真对照）
  → 铝块/散热器
  → 机箱顶板
  → 环境
```

- 散热器热阻目标 ≤3°C/W（2×30W/8Ω 连续）。
- 芯片结温 = 环境 + 散热器温升 + 界面温升 + 结到壳温升；用热像仪/热电偶校准。
- 无风扇；24V/2×30W 下热余量较大。如未来升级 48V/2×100W，预留 40mm 风扇位和 PWM 控制。

### 11.3 CAD 与文件

- `mechanical/enclosure/`：FreeCAD/STEP/DXF。
- `mechanical/3d-print/`：STL/3MF，面板支架、灯导、绝缘件。
- 发布前做 1:1 纸样/3D 打印验证接口位置。

---

## 12. 开发阶段与里程碑

| 阶段 | 时间（估算） | 交付物 | Gate |
|---|---|---|---|
| M0 范围与决策 | 1 周 | 需求、架构、ADR、风险 | 基线确认 |
| M1 仿真与选型 | 2–3 周 | 仿真测试台、BOM 初稿、EVM/台架计划 | 仿真门槛通过 |
| M2 原理图/PCB | 3–4 周 | amp-core 原理图、PCB、ERC/DRC、评审 | 零错误 + 评审通过 |
| M3 EVT | 2–3 周 | 5 台样机、上电、基础测量 | 指标达标/问题清单 |
| M4 DVT | 3–4 周 | 热/保护/EMC 预扫、固件、烧机 | DVT 报告 |
| M5 小批 | 2–3 周 | 10–20 台、装配指南、BOM/CPL | 可复现 |
| M6 发布 | 1–2 周 | v1.0 标签、Gerber/BOM/固件/文档 | 发布检查表 |

> 总周期约 3–4 个月（兼职）。M2 之后任何架构变更都要走 ADR，避免返工。

---

## 13. 关键决策摘要

| ADR | 决策 | 状态 |
|---|---|---|
| [0001](adr/0001-power-stage-topology.md) | TPA3255 Class D，2×BTL，24V/2×30W，首版标准反馈，PFFB 独立版 | 已定 |
| [0002](adr/0002-power-input-and-safety.md) | 外置 24V SELV，板内不做市电 | 已定 |
| [0003](adr/0003-control-volume-and-firmware.md) | Phase A 无 MCU；Phase B STM32G431 + PGA2311 | 提议 |

---

## 14. 下一步

1. 复盘 `docs/01-scope-and-requirements.md` 第 9 节剩余决策（D3/D5/D6/D8/D9/D10）。
2. 建立测量台架：24V/10A 电源、假负载、音频分析仪（或先借/租）。
3. 写第一批 ngspice 测试台：输入缓冲（−3dB）、差分驱动、输出滤波、DC 保护。
4. 用 TPA3255 EVM 或已知良好的模块在 24V 下做基准测量，校准行为模型。
5. 按 `hardware/amp-core/schematic-guide.md` 在立创 EDA 专业版创建 `amp-core` 5 张原理图页（先电源/功率/保护，后输入/连接器）。
6. 5 台 EVT 打样，按测试矩阵测量并归档。
7. 根据 EVT 结果决定是否做 24V PFFB 或直接做 48V PFFB 独立版；是否合并 ctrl-panel。
