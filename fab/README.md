# fab/

发布用制造文件说明。**生成物不入主分支**，通过 GitHub Release 发布。

[Rev A 工作区清单与检查](ECA-1-RevA/README.md)规定打包前的路径。下表为对外发布时的命名示例。

## 发布包内容

| 文件 | 说明 |
|---|---|
| `ECA-1_hw-v1.0.0_gerbers.zip` | Gerber + 钻孔 |
| `ECA-1_hw-v1.0.0_bom.csv` | BOM（MPN/LCSC/替代料/数量） |
| `ECA-1_hw-v1.0.0_cpl.csv` | JLCPCB CPL（位号/坐标/旋转/面） |
| `ECA-1_hw-v1.0.0_ibom.html` | 交互式 BOM |
| `ECA-1_hw-v1.0.0_assembly.pdf` | 装配图/注意事项 |
| `ECA-1_fw-v1.0.0.bin/.hex/.dfu` | 固件 |
| `ECA-1_mechanical.zip` | STEP/STL/DXF |
| `ECA-1_measurements.pdf` | 测量报告 |
| `SHA256SUMS` | 校验和 |

## 命名

```text
ECA-1_<type>_<version>_<date>.<ext>
```

- 硬件版本：`hw-v1.0.0`；固件：`fw-v1.0.0`；整机：`release-v1.0.0`。
- PCB 丝印：`ECA-1 REV A`。
- BOM/CPL 必须与 tag 一致。

## 发布前检查

- [ ] ERC/DRC 零错误。
- [ ] Gerber 用 Gerber Viewer 检查（阻焊/丝印/钻孔/外形）。
- [ ] BOM 所有器件有 MPN/LCSC/替代料/生命周期。
- [ ] CPL 位号/坐标/旋转与 PCB 一致；单面/双面确认。
- [ ] 3D/机械干涉检查。
- [ ] 测量报告与版本对应。
- [ ] 许可证/安全声明/README 更新。
- [ ] `SHA256SUMS` 生成。
- [ ] 至少一台独立复现（理想）。

## 安全

- 不发布市电改造方案。
- 明确 24V SELV、保险丝、反接、扬声器保护要求。
- 不宣称 CE/FCC/UL。
