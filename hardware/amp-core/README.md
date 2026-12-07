# amp-core

TPA3255 立体声功放核心板，v1 在 24V 下降额到 2×30W/8Ω、2×50W/4Ω。目标：可独立工作、可测量、可开源复现。

## 范围

- 24V SELV 输入保护（保险丝/TVS/反接/软启动/bulk cap）。
- 辅助电源：12V、5V digital、3.3V、±5V analog（均在 amp-core 上，Phase A 即可独立给 OPA1656 供电）。
- 输入缓冲 + PGA2311 预留位（Phase A 0Ω 旁路）+ 单端转差分（OPA1656，默认约 −3dB）。
- TPA3255 2×BTL + 10µH/1µF 输出滤波。
- BTL 差分 DC 保护 + 模拟上电延时/掉电快断 + 2×继电器 + 接线柱。
- 控制/扩展接口（到 ctrl-panel / io-expansion）。
- 测试点：PVDD、12V、5V、3.3V、GND、FAULT、CLIP、OUT_L/R。

## 目标尺寸

- ≤100×80mm，4 层，1.6mm，外层 1oz/2oz。
- 安装孔 4×M3，连接器位置按机箱定义。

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
