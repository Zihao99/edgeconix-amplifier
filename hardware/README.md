# hardware/

KiCad 硬件工程目录。

## 工程划分

| 目录 | 内容 | 状态 |
|---|---|---|
| `amp-core/` | TPA3255 功放核心板：24V/2×30W、电源、输入、功率级、保护、连接器 | 待创建 |
| `ctrl-panel/` | STM32G431 + PGA2311 + OLED/编码器/IR | Phase B |
| `io-expansion/` | I2S/I2C/UART 扩展：DAC/蓝牙/DSP | 可选 |
| `libs/` | 项目本地符号、封装、3D 模型 | 待创建 |

## 工具与版本

- KiCad 8 或 9（建议团队统一；升级需记录）。
- 所有符号/封装项目本地化，不依赖全局库。
- 每个器件必须有 MPN、LCSC/Mouser/DigiKey、替代料、生命周期状态。

## 命名

- 工程：`amp-core.kicad_pro`、`ctrl-panel.kicad_pro`。
- 版本：PCB 丝印 `ECA-1 REV A`；发布 tag `hw-v1.0.0`。
- 网络类：`PVDD`、`12V`、`5V`、`3V3`、`AUDIO`、`HV`、`GND`。

## 检查

```bash
# 需要 kicad-cli
./tools/kicad_check.sh erc
./tools/kicad_check.sh drc
```

CI 也应在每次 PR 运行 ERC/DRC，并导出 BOM/Gerber 做完整性检查。

## 设计规则（初版）

| 项目 | 规则 |
|---|---|
| amp-core 层数 | 4 层 |
| ctrl-panel 层数 | 2 层 |
| 铜厚 | 外层 1oz（可选 2oz），内层 1oz |
| 最小线宽/间距 | 0.15mm/0.15mm（信号） |
| 24V 间距 | ≥0.8mm（最终按 IPC-2221 复核；48V 升级再复核） |
| PowerPAD 热过孔 | 16×0.3mm，尽量多 |
| 测试点 | 电源、地、FAULT、CLIP、输入/输出 |

## 发布

- `fab/` 只放发布说明；生成的 Gerber/BOM/CPL 通过 GitHub Release 发布。
- 每次发布必须包含：Gerber、钻孔、BOM、CPL、iBOM、装配图、测试报告、变更记录。

## 安全

- v1 不在板上处理市电；仅 24V SELV 输入。
- 24V 仍有大电流/起火风险；保险丝、TVS、反接、软启动必须有。
- 不宣称 CE/FCC/UL；只做设计目标和预兼容测试。
