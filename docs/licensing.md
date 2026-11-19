# 许可证方案（已选）

> 本文是工程建议，不是法律意见。正式发布前请请专业人士复核。

## 已选组合

项目发起人已选择：

| 内容 | 许可证 | SPDX 标识 | 理由 |
|---|---|---|---|
| 硬件（原理图/PCB/结构） | **CERN-OHL-S-2.0** | `CERN-OHL-S-2.0` | 强互惠：衍生硬件必须继续开源；适合“造福爱好者、防止闭源克隆” |
| 固件 | **Apache-2.0** | `Apache-2.0` | 商业友好、含专利授权、贡献者条款清晰；适合希望被广泛采用的固件 |
| 文档/图片 | **CC-BY-SA-4.0** | `CC-BY-SA-4.0` | 允许转载/改编，要求署名和相同方式共享 |
| 商标/项目名/Logo | 单独保留 | — | 许可证不自动授予商标权；避免别人用项目名卖劣质产品 |

## 备选方案（未选，保留作参考）

### 硬件

| 许可证 | 特点 | 适合 |
|---|---|---|
| CERN-OHL-S-2.0 | 强互惠，衍生设计需开源 | 社区项目，防止闭源克隆 |
| CERN-OHL-W-2.0 | 弱互惠，可与专有部分组合 | 希望商业公司采用/集成 |
| TAPR OHL | 较早的开放硬件许可证，简单 | 偏好简洁文本 |
| MIT | 极度宽松，允许闭源 | 最大采用率，但不保证回馈 |

### 固件

| 许可证 | 特点 |
|---|---|
| Apache-2.0 | 商业友好、专利授权、贡献者条款 |
| MIT | 最简单、最宽松 |
| GPL-3.0 | 强 copyleft，衍生固件必须开源 |
| BSD-3-Clause | 宽松、无专利条款 |

### 文档

| 许可证 | 特点 |
|---|---|
| CC-BY-SA-4.0 | 署名 + 相同方式共享，适合教程/测量报告 |
| CC-BY-4.0 | 署名，允许更宽松的衍生 |
| CC0 | 公共领域，最宽松 |

## 关键问题

1. **是否允许商业制造/销售？**
   - CERN-OHL-S 允许商业使用，但衍生硬件必须开源。
   - 如果希望公司能闭源集成，选 CERN-OHL-W。
   - 如果只想最大传播，选 MIT/TAPR。

2. **固件是否希望被商业产品采用？**
   - Apache-2.0 最容易被公司接受。
   - GPL-3.0 会阻止闭源固件产品。

3. **是否保护项目名？**
   - 许可证不授予商标权；建议单独声明项目名/Logo 使用规则。
   - 例如：允许“基于 EdgeConix Amplifier 的设计”，但不允许冒充官方产品。

4. **专利风险？**
   - Class D 功放可能涉及第三方专利（尤其 PFFB/调制方式）。
   - 开源许可证的专利条款（Apache-2.0）只覆盖贡献者专利，不覆盖第三方专利。
   - 商业制造前应做 FTO（自由实施）检索；DIY/非商业风险较低但仍需注意。

5. **安全与免责声明**
   - 所有文档加入：未经安全/EMC 认证；24V 仍有危险；DIY 风险自担；不提供市电改造。
   - 不能因为开源就免除产品责任；商业卖家需自行承担合规责任。

## 发布前 TODO

- [x] 确认硬件许可证：CERN-OHL-S-2.0。
- [x] 确认固件许可证：Apache-2.0。
- [x] 确认文档许可证：CC-BY-SA-4.0。
- [x] 添加 `LICENSE`（CERN-OHL-S）、`LICENSE-APACHE`、`LICENSE-CC-BY-SA` 和 `LICENSING.md`。
- [ ] 在 README/PCB 丝印/固件启动信息中注明许可证。
- [ ] 添加安全免责声明和商标声明。
- [ ] 记录所有第三方代码/模型的许可证（ngspice 模型、库、字体、图标）。
- [ ] 如涉及商业销售，咨询法律/合规。

## 参考

- CERN Open Hardware Licence: https://ohwr.org/project/cernohl/wiki
- Apache License 2.0: https://www.apache.org/licenses/LICENSE-2.0
- Creative Commons: https://creativecommons.org/licenses/
- TAPR Open Hardware License: https://www.tapr.org/ohl.html
- SPDX License List: https://spdx.org/licenses/
