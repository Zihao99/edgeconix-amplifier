# EdgeConix Amplifier (ECA-1)

> 一款面向桌面 HiFi 的开源立体声功放：音质优先、成本可控、可复现、对 DIY 友好。

**状态：架构设计阶段（M0/M1）。当前仓库还没有可直接制造的硬件版本。**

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
| 工具链 | KiCad + ngspice + Python + arm-none-eabi-gcc |
| 许可证 | CERN-OHL-S-2.0（硬件）+ Apache-2.0（固件）+ CC-BY-SA-4.0（文档） |

以上功率和成本均为**设计目标**，不是实测结果。所有指标以 EVT/DVT 测量报告为准。

## 为什么是 TPA3255（24V 降额）

- 官方状态 Active，LCSC/Mouser 可买；LCSC C468240 参考价约 $2.69 @100 件。
- v1 目标 2×30W/8Ω、2×50W/4Ω；48V 下芯片能力为 2×150W/8Ω（1% THD）、2×315W/4Ω（10% THD），同一平台预留 48V 升级路径（需换 63V bulk cap、100V 前级并复核热/增益）。
- 0.006% THD+N、>111dB SNR，芯片内部闭环反馈；配合好布局即可达到很好的指标。
- PFFB 可进一步降低噪声和输出阻抗，但 TI 应用笔记中 TPA3255 空载相位裕量只有约 8.8°，且参数针对约 51V；因此首版标准版不做 PFFB，PFFB 作为独立版本（48V 或重新推导 24V 参数）验证。
- 24V 下芯片能力富余、固定增益 21.5dB；输入级需要约 −3dB 衰减，详见架构文档。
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
├── hardware/             KiCad 工程（amp-core / ctrl-panel / io-expansion / libs）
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
make sim       # 运行 sim/ 下的 ngspice 测试台（目前为空）
```

详细开发流程见 [系统架构](docs/02-system-architecture.md) 与 [路线图](docs/03-roadmap.md)。

## 安全边界

- **v1 不在板上处理市电**。使用外置、带认证的 24V SELV 电源适配器。
- 24V 直流仍可输出很大电流，调试时必须限流，输出必须接假负载或扬声器保护。
- 本项目的保护设计不能替代合格的安全评审；不宣称任何认证。
- DIY 制作前请阅读完整的安全说明和装配说明（待编写）。

## 参与贡献

项目尚在架构阶段。欢迎在 Issue 中讨论需求、器件选型、测量方法和开源许可证。贡献指南、行为准则和 Issue 模板将在首个硬件版本发布前补齐。

## License

- 硬件（原理图/PCB/结构）：[CERN-OHL-S-2.0](LICENSE)
- 固件/工具代码：[Apache-2.0](LICENSE-APACHE)
- 文档/图片/测量报告：[CC-BY-SA-4.0](LICENSE-CC-BY-SA)
- 项目名/Logo 不随许可证授权；详见 [LICENSING.md](LICENSING.md)。

> 这些许可证不构成安全/EMC/认证背书。DIY 和商业销售方需自行承担装配、测试和合规责任。
