# hardware/

硬件工程目录（主 EDA 工具：**立创 EDA 专业版 / LCEDA Pro**，关键里程碑同时归档 `.eprj3` 工程目录、原理图 PDF、3D STEP 与可选 KiCad 导出）。

## 工程划分

| 目录 | 内容 | 状态 |
|---|---|---|
| `amp-core/` | TPA3255 功放核心板：24V/2×30W、电源（含 ±5V 模拟轨）、输入、PGA2311 预留位、功率级、BTL 差分保护、连接器 | Phase 2.5 打样前评审（见 [`schematic-guide.md`](amp-core/schematic-guide.md)） |
| `ctrl-panel/` | STM32G431 + OLED/编码器/IR（通过 SPI 控制 `amp-core` 上的 PGA2311） | Phase B |
| `io-expansion/` | I2S/I2C/UART 扩展：DAC/蓝牙/DSP | 可选 |
| `libs/` | 自定义符号、封装与 3D 模型（LCSC 标准库外器件） | 按需补充 |

## 工具与版本

- **主 EDA**：立创 EDA 专业版（LCEDA Pro），直接绑定立创商城器件（LCSC C 料号、封装、3D 模型与 JLCPCB SMT 坐标）。
- **开源归档要求（CERN-OHL-S-2.0）**：每次里程碑导出并提交：
  1. 离线可编辑源文件：`amp-core/source/EdgeConix-ECA1-AmpCore/`
  2. 审阅文件：`exports/amp-core-sch.pdf`、`exports/amp-core.step`
  3. 同步更新 `tools/bom/amp-core-v1.csv` 并通过 `make bom` 校验
  4. 可选：在发布版本（EVT/v1.0）附加 LCEDA Pro 导出的 KiCad 兼容工程，便于国际社区复用
- 每个器件必须有 MPN、LCSC 料号、至少一个替代料与 Active 生命周期状态。

## 命名

- 工程：`EdgeConix-ECA1-AmpCore`。
- 版本：PCB 丝印 `ECA-1 REV A`；发布 tag `hw-v1.0.0`。
- 网络类：`PVDD`、`12V`、`5V`、`3V3`、`+5VA`、`−5VA`、`AUDIO`、`GND`。

## 检查

- **LCEDA Pro 内置检查**：打样前必须达到 **原理图 DRC 零错误 + PCB DRC 零错误**，并导出网表/DRC 截图或报告归档到 `hardware/amp-core/reports/`。
- **BOM 自动化校验**：
  ```bash
  make bom
  ```
- 若导出了 KiCad 兼容工程，可额外用 `./tools/kicad_check.sh erc` / `drc` 复核。

## 设计规则（初版）

| 项目 | 规则 |
|---|---|
| amp-core 层数 | 4 层（推荐叠层：Top 信号/功率 → In1 AGND/PGND 分区，回流待审 → In2 PVDD/辅助电源 → Bottom 信号/辅助地） |
| ctrl-panel 层数 | 2 层 |
| 铜厚 | 外层 1oz（可选 2oz），内层 1oz（JLCPCB JLC04161H-7628 标准 4 层板） |
| 最小线宽/间距 | 0.15mm/0.15mm（信号）；PVDD/输出大电流走线/铺铜按 ≥6A 温升核算 |
| 24V 间距 | ≥0.8mm（最终按 IPC-2221 复核；48V 升级再复核） |
| TPA3255 散热 | `TPA3255DDVR` 为**顶部** PowerPAD（底部无裸露焊盘），主热路径向上经 `0.5mm` 导热垫到铝顶板；芯片周边与下方仍布 GND 过孔阵列辅助回流 |
| 测试点 | PVDD、12V、5V、3.3V、+5VA、−5VA、GND、FAULT、CLIP、RESET、输入/输出 |

## 发布

- `fab/` 存放说明与版本清单；生成的 Gerber/BOM/CPL 通过 GitHub Release 发布。
- 每次发布必须包含：`.eprj3` 工程目录、原理图 PDF、Gerber、钻孔、BOM、CPL、iBOM、3D STEP、装配图、测试报告、变更记录。

## 安全

- v1 不在板上处理市电；仅 24V SELV 输入（XT60）。
- 24V 仍有大电流/起火风险；10A 保险丝、SMBJ30A TVS、SQJ461EP 真 60V 反接、软启动必须有。
- 不宣称 CE/FCC/UL；只做设计目标和预兼容测试。
