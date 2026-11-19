# amp-core

TPA3255 立体声功放核心板。目标：可独立工作、可测量、可开源复现。

## 范围

- 48V SELV 输入保护（保险丝/TVS/反接/软启动/bulk cap）。
- 辅助电源：12V、5V、3.3V、±5V（Phase B 的 −5V 可在 ctrl-panel）。
- 输入缓冲 + 单端转差分（OPA1656）。
- TPA3255 2×BTL + 10µH/1µF 输出滤波。
- DC 保护 + 2×继电器 + 接线柱。
- 控制/扩展接口（到 ctrl-panel / io-expansion）。
- 测试点：PVDD、12V、5V、3.3V、GND、FAULT、CLIP、OUT_L/R。

## 目标尺寸

- ≤100×80mm，4 层，1.6mm，外层 1oz/2oz。
- 安装孔 4×M3，连接器位置按机箱定义。

## 关键器件（初选，待核实）

| 功能 | 器件 | 备注 |
|---|---|---|
| 功放 | TPA3255DDVR | LCSC C468240，Active |
| 输出电感 | 10µH/12A 屏蔽 | Bourns/Sagami/Würth/替代 |
| 输入运放 | OPA1656 | 或 NE5532 低成本版 |
| 继电器 | G5LE-1A-DC12 ×2 | 默认断开；必须核对 48V DC 断弧能力 |
| 48V→12V | LM5164 / MP9486A | 100V 耐压 |
| 12V→5V | MP2315 | |
| 5V→3.3V | TPS7A2033 | 低噪声 |
| 反接 | 100V P-MOS + TVS | 48V/10A；TVS 钳位需与 69V 绝对最大配合 |

## 状态

- [ ] 原理图
- [ ] PCB
- [ ] ERC/DRC
- [ ] EVT
- [ ] 测量报告

## 下一步

1. 创建 KiCad 工程与层次化 sheet。
2. 先画电源/功率/保护，再画输入/连接器。
3. 按 `docs/02-system-architecture.md` 的设计规则布局。
4. 打样 5 台，按测试矩阵测量。
