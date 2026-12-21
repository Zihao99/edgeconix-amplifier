# EdgeConix Amplifier (ECA-1)

> 一款面向桌面 HiFi 的开源立体声功放：音质优先、成本可控、可复现、对 DIY 友好。

**Rev A · Phase 2.5 · 打样前评审（2026-12-21）**

[原生工程](hardware/amp-core/source/EdgeConix-ECA1-AmpCore) 已归档，五页原理图和四层 PCB 已设计。七项基线仿真及 [Rev A 输入级](sim/input/expected.md) 的 3.3µF 标称和 ±5% 同向容差仿真通过。[机箱](mechanical/enclosure/README.md) 已完成包络校核。当前工程仍需复核覆铜、ERC/DRC、机箱尺寸和生产文件，尚无 EVT 实测结果。

[评审清单](hardware/amp-core/reports/design-review.md) · [制造归档](fab/ECA-1-RevA/README.md) · [测量计划](docs/measurements/README.md)

**v1 范围已定：纯模拟核心板（amp-core），24V / 2×30W @ 8Ω / 2×50W @ 4Ω，固定增益；MCU/电子音量/显示留到 Phase B。**

## 方案摘要

| 项目 | 基线选择 |
|---|---|
| 拓扑 | TI TPA3255 Class D，2×BTL；v1 在 24V 下降额使用 |
| 电源 | 外置 24V SELV 开关电源（推荐 24V/6A），板内不接市电 |
| 额定功率 | 2×30W @ 8Ω / 2×50W @ 4Ω（1% THD，24V，待实测） |
| 芯片能力 | 48V 下 2×150W @ 8Ω（1% THD）/ 2×315W @ 4Ω（10% THD）；同一平台可升级 48V |
| 输入 | 单端 RCA；预留差分/扩展接口 |
| 音量 | 首版固定增益；Phase B 加 PGA2311 电子音量 |
| 控制 | STM32G431，后续加编码器/OLED/IR/保护监控 |
| 反馈 | 首版芯片内部反馈；PFFB 作为独立实验版本（建议 48V 或重新推导 24V 参数） |
| 目标 BOM | 功放核心 ≤ ¥300（100 件，目标 ¥250），整机 ≤ ¥600–800（含 24V 电源/机箱，估算） |
| 工具链 | 立创 EDA 专业版（LCEDA Pro，里程碑导出 PDF/STEP，可选 KiCad）+ ngspice + Python + arm-none-eabi-gcc |
| 许可证 | CERN-OHL-S-2.0（硬件）+ Apache-2.0（固件）+ CC-BY-SA-4.0（文档） |

以上功率和成本均为**设计目标**，不是实测结果。所有指标以 EVT/DVT 测量报告为准。

## 为什么是 TPA3255（24V 降额）

- 官方状态 Active，LCSC/Mouser 可买；LCSC C468240 参考价约 $2.69 @100 件。
- v1 目标 2×30W/8Ω、2×50W/4Ω；48V 下芯片能力为 2×150W/8Ω（1% THD）、2×315W/4Ω（10% THD），同一平台预留 48V 升级路径（需换 63V bulk cap、100V 前级并复核热/增益）。
- 0.006% THD+N、>111dB SNR，芯片内部闭环反馈；配合好布局即可达到很好的指标。
- PFFB 可进一步降低噪声和输出阻抗，但 TI 应用笔记中 TPA3255 空载相位裕量只有约 8.8°，且参数针对约 51V；因此首版标准版不做 PFFB，PFFB 作为独立版本（48V 或重新推导 24V 参数）验证。
- 24V 下 8Ω 功率余量较小、固定增益 21.5dB；输入级需要约 −3dB 衰减，详见架构文档。
- MA12070 已 EOL，不适合作为新设计基线。

## 文档地图

- [范围与需求](docs/01-scope-and-requirements.md) — 设计前必须想清楚的所有维度
- [系统架构](docs/02-system-architecture.md) — 信号链、电源树、板卡、仿真、固件、测试、仓库
- [路线图](docs/03-roadmap.md) — 分阶段里程碑和第一批任务
- [风险清单](docs/04-risk-register.md) — 主要风险、触发条件和缓解措施
- [市场定位与差异化](docs/05-market-and-differentiation.md) — 市售对标、差异化卖点与客户画像
- [许可证方案](docs/licensing.md) — 硬件/固件/文档的许可证选择
- [架构决策记录](docs/adr/) — 关键取舍的背景和后果

## 仓库结构

```text
.
├── docs/                 需求、架构、路线图、风险、ADR、测量报告
├── hardware/             硬件工程（立创 EDA 专业版 `.eprj3` + PDF/KiCad 导出；amp-core / ctrl-panel / io-expansion）
├── sim/                  ngspice 与 Python 仿真
├── firmware/             STM32 固件（Phase B）
├── tools/                BOM、测量自动化、仿真辅助脚本
├── mechanical/           外壳、散热器、3D 打印件
├── fab/                  发布用 Gerber/BOM/CPL（按版本生成）
└── .github/              CI 规划与工作流
```

## 快速开始

```bash
make doctor    # 检查本机工具链
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r sim/requirements.txt
make check     # 需要 ngspice，运行文档、工程、BOM 和仿真检查
make rev-a-check    # 读取原理图隔直电容，检查平坦度和摆幅
make release-check  # 发布前单独执行，缺件时返回失败
```

详细开发流程见 [系统架构](docs/02-system-architecture.md) 与 [路线图](docs/03-roadmap.md)。

## 安全边界

- **v1 不在板上处理市电**。使用外置、带认证的 24V SELV 电源适配器。
- 24V 直流仍可输出很大电流，调试时必须限流，输出必须接假负载或扬声器保护。
- 本项目的保护设计不能替代合格的安全评审；不宣称任何认证。
- DIY 制作前请阅读完整的安全说明和装配说明（待编写）。

## 参与贡献

见[贡献指南](CONTRIBUTING.md)和[复现环境](sim/environment.md)。

## License

- 硬件（原理图/PCB/结构）：[CERN-OHL-S-2.0](LICENSE)
- 固件/工具代码：[Apache-2.0](LICENSE-APACHE)
- 文档/图片/测量报告：[CC-BY-SA-4.0](LICENSE-CC-BY-SA)
- 项目名/Logo 不随许可证授权；详见 [LICENSING.md](LICENSING.md)。

> 这些许可证不构成安全/EMC/认证背书。DIY 和商业销售方需自行承担装配、测试和合规责任。
