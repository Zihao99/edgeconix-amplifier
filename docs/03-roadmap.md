# 03 · 路线图

本路线图按“先核心、后控制、再扩展”的顺序推进。每个阶段都有明确的交付物和 Gate，避免在指标未验证前堆功能。

> 时间是兼职估算，实际取决于测量设备、打样周期和可用时间。

---

## Phase 0 · 立项与决策（1 周）

**目标**：把“做什么、不做什么、花多少钱”定下来。

- [x] 确认首版范围：纯模拟核心板（无 MCU/电子音量/显示）。
- [x] 确认目标电源电压/功率：24V / 2×30W @ 8Ω / 2×50W @ 4Ω。
- [x] 确认 PFFB：首版标准，PFFB 独立版。
- [x] 确认开源许可证：CERN-OHL-S-2.0 + Apache-2.0 + CC-BY-SA-4.0。
- [ ] 复盘 `docs/01-scope-and-requirements.md` 的 D3/D5/D6/D8/D9/D10（成本上限/输入/机箱/认证/测量/套件）。
- [ ] 建立仓库分支策略、Issue 模板、贡献指南（可后补）。
- [ ] 列出测量设备清单，确认可用性。

**Gate**：需求/架构/ADR 经 review；关键假设有记录。

---

## Phase 1 · 仿真与选型（2–3 周）

**目标**：在画原理图前排除明显错误，锁定关键器件。

### 1.1 仿真

- [x] Rev A 3.3µF 标称和 ±5% 同向容差通过 `make rev-a-check`。输入缓冲与单端转差分 AC/摆幅/隔直验证（`sim/input/diff_driver.sp`）。
- [x] 输出滤波 4Ω/8Ω/空载频响、Q、Zobel 阻尼与 Monte Carlo（`sim/output-filter/lc_filter.sp`、`monte_carlo.py`）。
- [x] BTL 差分 DC 保护阈值/延时/20Hz 误触发（`sim/protection/dc_detect.sp`）。
- [x] 电源 buck/LDO/电荷泵纹波与负载瞬态（`sim/power/buck_ripple.sp`）。
- [x] 1D/瞬态热模型：2×30W/8Ω/25°C、40°C 烧机、2×50W/4Ω 10min EVT（`sim/thermal/thermal_model.py`）。
- [x] 系统功率/削顶余量/效率/成本预算（`sim/system/budget.py`）。

### 1.2 选型（见 `tools/bom/amp-core-v1.csv` 与 `make bom`）

- [x] TPA3255 正品渠道/价格/替代（`TPA3255DDVR`，LCSC `C468240`）。
- [x] 10µH 屏蔽电感：`Bourns SRP1265A-100M`（15.5A Isat，羰基铁粉）+ Würth/Sunlord 替代。
- [x] bulk cap（`Panasonic EEU-FR1V222L`）、薄膜电容（`WIMA MKS2` 0.68µF/0.47µF）、Zobel（`15Ω/2W`）、bootstrap/snubber。
- [x] 运放：`OPA1656IDR`（低成本轨到轨替代 `OPA1678IDR`，±5V 下排除 NE5532）。
- [x] 继电器（`Omron G5LE-1A-DC12` / 替 `G2R-1A-E-DC12`）、TVS（`SMBJ30A`）、真 60V P-MOS（`SQJ461EP-T1_GE3`）、`LM5164` / `MP2315` / `ADP7118ARDZ-5.0` / `LM27761`、`XT60PW-M`。
- [x] 24V/6A 电源推荐型号（`Mean Well GST160A24-R7B` 24V/6.67A + R7B→XT60 转接线）。
- [x] 机箱/散热器/导热垫初定（定制 200×150×60mm + `0.5mm / 6–8W/mK` 导热垫）。
- [ ] 下单打样前逐项核实 `tools/bom/amp-core-v1.csv` 中的料号、替代料、库存与报价，拆分合并物料行。

**Gate**：仿真门槛通过；BOM 初稿 ≤ 目标；关键器件有替代料。

---

## Phase 2 · 原理图与 PCB（3–4 周）

**目标**：做出可打样的 amp-core。以下页级检查结果为历史记录，当前版本待复核。

- [x] 在立创 EDA 专业版创建 `EdgeConix-ECA1-AmpCore` 工程与 5 张层次化原理图页，绑定 LCSC 真实器件并回填 `tools/bom/amp-core-v1.csv`（C50–C55 已改本地器件，采购编码与替代料待核实）。
- [x] `01-power`：24V 输入保护（保险丝/TVS/60V P-MOS 反接/NTC/Bulk）与五路辅助电源原理图（0 错误 0 警告）。
- [x] `02-input`：RCA ESD/RF、3.3µF 薄膜隔直、OPA1656 缓冲、PGA2311 预留位（DNP+0Ω旁路）、−3dB 单端转差分原理图（0 错误 0 警告）。
- [x] `03-amp`：TPA3255DDVR 功率级、Snubber、SPICE 优化 10µH/0.68µF/47nF LC 与 15Ω/0.47µF 差分 Zobel 原理图（0 错误 0 警告）。
- [x] `04-protection` & `05-connectors`：BTL 差分 DC 检测（LM393）、TPS3808G01 防 POP/24V 掉电快断、双继电器、XT60/接线柱/RCA/IDC/EXP/TP1–12 原理图（全工程 0 错误，仅 J5 预留扩展口 7 脚单端提示）。
- [x] 4 层叠层/设计规则/placement（`100×95mm`，204 器件全分区布局，4×M3 安装孔，`POWER_HIGH`/`POWER_AUX` 线宽规则）。
- [x] 完成四层布线。当前源文件记录统计见 `make hw-check`。
- [ ] 前版记录 ERC/DRC 零错误，当前归档版待重新检查和留证。
- [ ] 导出原理图 PDF / 3D STEP 归档到 `hardware/amp-core/exports/`，完成设计评审（电源/热/EMC/可制造性）。
- [ ] 生成 Gerber/CPL/BOM/iBOM，打样 5 台。

**Gate**：ERC/DRC 零错误；评审通过；打样文件完整。

---

## Phase 2.5 · Rev A 归档与复现（当前）

- [x] 保存原生工程，统一成本计算，建立 CI 和 [EVT 计划](measurements/README.md)。
- [ ] 完成[打样前评审](../hardware/amp-core/reports/design-review.md)，复核原理图与 PCB，归档报告。
- [ ] 核对机箱 STEP 干涉，更新报价，生成[制造包](../fab/ECA-1-RevA/README.md)。

## Phase 3 · EVT 上电与测量（2–3 周）

**目标**：验证核心功放能工作、指标达标、保护可靠。

- [ ] 目检/短路检查/限流上电。
- [ ] 辅助电源 12V/5V/3.3V/−5V 正常。
- [ ] TPA3255 复位/静音/开关频率/输出 PWM 正常。
- [ ] 继电器时序/默认断开/故障拉低正常。
- [ ] 1W/8Ω THD+N、SNR、噪声、频响。
- [ ] 30W/8Ω、50W/4Ω 连续 10 分钟。
- [ ] 输出阻抗/阻尼/串扰/IMD。
- [ ] DC/短路/过温/反接/欠压保护。
- [ ] 开/关机/静音 POP。
- [ ] 初步热测试。
- [ ] 测量报告归档；问题清单/改进项。

**Gate**：核心指标达标或有明确改进计划；保护测试通过。

---

## Phase 4 · 控制板与固件（3–4 周，可与 Phase 3 并行）

**目标**：加入 MCU、PGA2311、OLED/编码器/IR，完成整机控制。

- [ ] ctrl-panel 原理图/PCB（2 层）。
- [ ] STM32G431 bring-up：时钟/GPIO/ADC/SPI/I2C/USB。
- [ ] PGA2311 驱动/音量曲线/静音/零交叉。
- [ ] OLED/编码器/IR 驱动。
- [ ] 保护服务：DC/过温/电压/FAULT/看门狗。
- [ ] 状态机/设置存储/CLI/DFU。
- [ ] 主机单元测试 + HIL。
- [ ] 整机联调：上电时序/切换/POP/故障注入。
- [ ] 固件 CI：构建/测试/静态检查。

**Gate**：整机功能完整；故障注入通过；固件可升级。

---

## Phase 5 · DVT 与小批（3–4 周）

**目标**：验证可靠性、可制造性、可复现性。

- [ ] 40°C/2×30W 连续 24h 烧机。
- [ ] 热循环/反复开关机/继电器寿命。
- [ ] EMC 近场/预扫描；必要时改滤波/布局。
- [ ] 10–20 台小批；装配良率/工时记录。
- [ ] BOM/CPL/Gerber 版本核对。
- [ ] 装配指南/测试指南/安全说明。
- [ ] 成本复核；替代料验证。
- [ ] 用户/社区试用（可选）。

**Gate**：DVT 报告通过；小批可复现；文档完整。

---

## Phase 6 · 开源发布（1–2 周）

**目标**：v1.0 可被社区复现。

- [x] 许可证文件（`LICENSE` / `LICENSE-APACHE` / `LICENSE-CC-BY-SA` / `LICENSING.md`）。
- [ ] README/架构/测量/装配/FAQ。
- [ ] 发布 tag `release-v1.0.0`。
- [ ] GitHub Release：Gerber/BOM/CPL/固件/STEP/测量报告。
- [ ] 交互式 BOM、装配图、测试点说明。
- [ ] 安全警告/免责声明。
- [ ] 贡献指南/Issue 模板/行为准则。
- [ ] 发布公告/测量摘要。

**Gate**：发布检查表全过；至少一台外部复现（理想）。

---

## 资源与预算（估算）

| 项目 | 数量 | 估算 |
|---|---|---|
| amp-core PCB 4 层 | 5–10 | ¥200–400 |
| 器件（5 台） | 1 批 | ¥1000–1500 |
| 24V/6A 电源 | 1–2 | ¥100–200 |
| 假负载 4Ω/8Ω 200W | 2 | ¥150–300 |
| 机箱/散热器 | 2 | ¥300–500 |
| 测量设备（如需购买） | — | ¥2000–6000（QA403/E1DA） |
| **不含测量设备** | | **¥1800–3000** |

> 测量设备是最大变量。如果已有示波器/ DMM/电源，主要投入是音频分析仪和假负载。
