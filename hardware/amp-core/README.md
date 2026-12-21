# amp-core

TPA3255 立体声功放核心板，v1 在 24V 下降额到 2×30W/8Ω、2×50W/4Ω。目标：可独立工作、可测量、可开源复现。

## 范围

- 24V SELV 输入保护（保险丝/TVS/反接/软启动/bulk cap）。
- 辅助电源：12V、5V digital、3.3V、±5V analog（均在 amp-core 上，Phase A 即可独立给 OPA1656 供电）。
- 输入缓冲 + PGA2311 预留位（Phase A 0Ω 旁路）+ 单端转差分（OPA1656，默认约 −3dB）。
- TPA3255 2×BTL + 10µH / 0.68µF + 47nF + 15Ω/0.47µF 差分 Zobel 输出滤波。
- BTL 差分 DC 保护 + 模拟上电延时/掉电快断 + 2×继电器 + 接线柱。
- 控制/扩展接口（到 ctrl-panel / io-expansion）。
- 测试点：PVDD、12V、5V、3.3V、GND、FAULT、CLIP、OUT_L/R。

## 尺寸与叠层（REV A 已冻结）

- **100×95mm**（仍在 JLCPCB `≤100×100mm` 4 层特惠档内），4 层，1.6mm，外层 1oz（可选 2oz）/ 内层 1oz。
- 叠层分配：`Top`（SMT 主器件与功率/模拟走线）/ `Inner1`（完整 `AGND` + `PGND` 分割地平面，仅由 `R_GND0` 单点桥接）/ `Inner2`（`PVDD` + `+12V` + `+5V_ANA` 电源平面）/ `Bottom`（辅助走线 + `AGND`/`PGND` 覆铜）。
- 安装孔 4×M3 NPTH（`3.2mm` 钻孔 / `5.6mm` 焊环），四角 `(4.5, 4.5)`、`(95.5, 4.5)`、`(4.5, 90.5)`、`(95.5, 90.5)` mm。

## 关键器件（Phase 1.2 已初定，完整清单见 [`tools/bom/amp-core-v1.csv`](../../tools/bom/amp-core-v1.csv)）

| 功能 | 主选 MPN | 替代 / 备注 |
|---|---|---|
| 功放 | `TPA3255DDVR` | LCSC `C468240`，Active，仅授权渠道 |
| 输出电感 | `Bourns SRP1265A-100M` | 10µH / 15.5A Isat / 13.2mΩ 羰基铁粉；替 `Würth 74437368100` / `Sunlord MWSA1206S-100MT` |
| 输出薄膜电容 | `WIMA MKS2D036801F00JSSD` | 0.68µF/100V + 47nF C0G + `15Ω/2W` / `0.47µF` 差分 Zobel |
| 输入运放 | `OPA1656IDR` | 轨到轨低噪；低成本替 `OPA1678IDR`（±5V 禁用 NE5532） |
| 继电器 | `Omron G5LE-1A-DC12` ×2 | 8A@30VDC 阻性 / 4A 感性；高余量替 `G2R-1A-E-DC12`（16A@30VDC） |
| 24V→12V | `LM5164DDAR` | 100V/1A（兼容 48V）；24V 成本替 `MP4560DN-LF-Z` |
| 12V→5V digital | `MP2315GJ-Z` | 替 `TPS562201DDCR` |
| 5V→3.3V | `TPS7A2033PDBVR` | 低噪声 LDO（Vin max 6.5V） |
| 12V→+5V analog | `ADP7118ARDZ-5.0` | SOIC-8-EP（20V 输入，11µVrms，散热焊盘扛 0.56W）；替 `TPS7A4901DGNR` |
| +5V→−5V analog | `LM27761DSGR` | 电荷泵 + 内置低噪声负压 LDO；替 `TPS60403DBVR` + LC/RC |
| 反接 + TVS | `SQJ461EP-T1_GE3` + `SMBJ30A` | 真 60V/16mΩ P-MOS（扛住 48.4V TVS 钳位，40V AOD4185 余量不够） |
| 电源座 / 推荐电源 | `Amass XT60PW-M` / `Mean Well GST160A24-R7B` | 24V / 6.67A SELV（配 R7B→XT60 转接线） |

## Rev A · Phase 2.5

复制整个 [EdgeConix-ECA1-AmpCore](source/EdgeConix-ECA1-AmpCore) 到独立目录，在嘉立创EDA专业版打开同名 .eprj3 索引。确认 Board2 下有 Schematic2 五页及 PCB2，检查库解析与网络对应。保留原目录结构和 panel。工程内 PCB 记录的编辑版本为 4.1.78。

`make hw-check` 核对索引和源文件。详见[变更记录](CHANGELOG.md)、[导出要求](exports/README.md)与[评审清单](reports/design-review.md)。当前版本未完成打样评审。
