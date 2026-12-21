# amp-core · 立创 EDA 专业版（LCEDA Pro）原理图设计清单

本清单将 Phase 1 已通过仿真（`make sim`）和 BOM 校验（`make bom`）的全部电路参数落地为 **5 张 LCEDA Pro 原理图页** 的逐模块连接与关键引脚检查项，确保画图不遗漏任何一个已排雷的工程细节。

> **重要提醒**：具体芯片引脚编号务必以立创商城绑定符号及原厂最新版 datasheet（`TPA3255` SLAS812C、`LM5164`、`ADP7118`、`LM27761`、`TPS3808`）为准；本清单锁定**信号名、元件值、耐压、拓扑与防错红线**。

---

## 工程建立（LCEDA Pro 初始设置）

1. 新建工程 `EdgeConix-ECA1-AmpCore`，设置 **4 层板**，板框锁定 **`100 × 95 mm`**（仍在 JLCPCB `≤ 100 × 100 mm` 标准 1.6 mm 4 层板特惠档内，兼顾 `U1` 顶部散热禁布区与 Zobel/LC 紧凑布局）。
2. 新建 5 张原理图页：
   - `01-power`
   - `02-input`
   - `03-amp`
   - `04-protection`
   - `05-connectors`
3. 器件全部优先在立创商城搜索绑定（参考 [`tools/bom/amp-core-v1.csv`](../../tools/bom/amp-core-v1.csv)），绑定完成后将真实 LCSC `Cxxxxxx` 编号回填到 CSV 并跑 `make bom`。
4. 跨页全局网络命名建议：`PVDD`、`+12V`、`+5V_DIG`、`+3V3`、`+5V_ANA`、`−5V_ANA`、`PGND`、`AGND`、`TPA_RESET_N`、`TPA_FAULT_N`、`TPA_CLIP_N`、`HW_FAULT_N`、`RELAY_EN`。

---

## Sheet 1 · `01-power`（24V 输入保护与五路辅助电源）

### 1.1 24V SELV 输入保护链

```text
J1 (XT60 +24V) ─► F1 (10A 慢断) ─► D1 (SMBJ30A 到 PGND) ─► Q1 (SQJ461EP 反接) ─► RT1 (软启动) ─► Bulk Bank ─► PVDD
```

- **保险丝 `F1`**：`10A / 32V` 慢断（5×20mm 保险丝座或汽车片式）。
- **TVS `D1`**：`SMBJ30A`（30V 截止，48.4V 钳位 < 60V P-MOS 耐压与 69V TPA3255 极限）。
- **反接保护 `Q1`**：**必须用真 60V P-MOS**（`SQJ461EP-T1_GE3`，−60V / −30A / 16mΩ；**不要用 40V AOD4185**）。
  - 接法：漏极 `D` 接输入侧（保险丝/TVS 后），源极 `S` 接 `PVDD` 侧；栅极 `G` 经 `100kΩ` 下拉到 `PGND`，并在 **`G–S` 之间并一颗 `12V` 稳压管 `D2 (MMSZ5242B)`**（限制 `|Vgs| ≤ 12V`，防止 24V 击穿栅极）。
  - 可在 `G–S` 间预留 `100nF–1µF` 电容位，配合 `100kΩ` 做栅极斜率软启动（实测效果好时 `RT1` 可用 0Ω 跳过）。
- **母线 Bulk 电容 `C30–C33`**：`4× 2200µF / 35V` 低 ESR 电解（`Panasonic EEU-FR1V222L`），均布在 `PVDD` 到 `PGND`（48V 未来升级版换 63V）。
- **母线电压采样 `PVDD_SENSE`**：`100kΩ (1%)` + `11.11kΩ (1%)`（1/10 分压，24V → 2.4V）+ `100nF` 滤波 + `3.3V` 钳位二极管，分别送到 `04-protection`（掉电检测）与 `05-connectors`（ADC）。

### 1.2 五路辅助电源树（参数已通过 `sim/power/buck_ripple.sp` 验证）

| 电源轨 | 主芯片 | 关键外围参数（经 SPICE 验证） | 特别注意事项 |
|---|---|---|---|
| **`+12V`** | `U2 = LM5164DDAR`（100V/1A，300kHz） | `L5 = 22µH` 屏蔽电感；输出 **`2×22µF/25V X7R` + `100µF/25V` 电解阻尼** | 100µF 电解不可省（压制 LC 谐振，双继电器吸合掉压仅 33mV）；低成本 24V 替代 `MP4560DN` |
| **`+5V_DIG`** | `U3 = MP2315GJ-Z`（500kHz，由 `+12V` 供电） | `L6 = 10µH` 屏蔽电感；输出 **`3×22µF/16V X7R` + `47µF/16V` 电解阻尼** | 47µF 阻尼不可省（500kHz 稳态纹波 3.3mVpp）；供 `3.3V LDO`、PGA 数字侧与 `J4` 控制板 |
| **`+3V3`** | `U4 = TPS7A2033PDBVR`（由 `+5V_DIG` 供电） | 输入 `1µF`，输出 `4.7µF` 陶瓷 | `Vin max = 6.5V`，只能接 `+5V_DIG`，禁止接 12V |
| **`+5V_ANA`** | `U5 = ADP7118ARDZ-5.0`（**SOIC-8-EP**，由 `+12V` 供电） | **前级 `2.2Ω + 10µF/25V` RC 预滤波** → `VIN`；输出 `10µF` 陶瓷 | **必须带底部散热焊盘并打过孔铺铜**（80mA 时功耗 `0.56W`，**禁止换 SOT-23-5**）；纹波 `~17µVpp` |
| **`−5V_ANA`** | `U6 = LM27761DSGR`（WSON-8，由 `+5V_ANA` 供电） | 飞跨电容 `1µF`，输出 `4.7µF`，反馈电阻按手册设 `−5.0V`；后级加 **磁珠（600Ω@100MHz / ~1µH）+ `10µF` 滤波** | **放在 `amp-core` 上**（Phase A 独立给 OPA1656 供电，Phase B 直接复用到 PGA2311） |

---

## Sheet 2 · `02-input`（模拟输入、PGA2311 预留与单端转差分）

参数已通过 [`sim/input/diff_driver.sp`](../../sim/input/diff_driver.sp) 验证：1kHz 增益 `−3.11 dB`，20Hz–20kHz 平坦度 `+0.00 / −0.04 dB`，2.5Vrms 输入下运放峰值 `3.46V`（`±5V` 不削顶），TPA3255 输入 `4.94 Vpp`（远低于 `7 Vpp` 上限）。

### 2.1 输入保护与单位增益缓冲（左/右对称）

```text
RCA_L ─► D3 (SRV05-4) ─► 1kΩ ─┬─► C50 (3.3µF 薄膜) ─► U7A (OPA1656 跟随器) ─► BUF_L
                              └─ 100pF C0G ─► AGND       ▲
                                                      47kΩ ─► AGND
```

- **ESD `D3`**：`SRV05-4` 紧贴 RCA 座放置。
- **RF 滤波**：`1kΩ` 串联 + `100pF C0G` 到 `AGND`（截止 `1.59MHz`，不要把 `100pF` 放在 `47kΩ` 后边）。
- **隔直电容 `C50 / C51`**：**`3.3µF / 50V` 薄膜电容**（`WIMA MKS2B043301H00JO00`），**禁止用 X7R/X5R 陶瓷**。
- **运放 `U7 = OPA1656IDR`**（A=左，B=右）：供电 `+5V_ANA / −5V_ANA`，每轨紧贴芯片放 `100nF + 10µF`。

### 2.2 PGA2311 预留位（Phase A 旁路，Phase B 贴装）

- 放置 `U10 = PGA2311U`（SOIC-16）完整封装，Phase A 标为 **DNP（不贴片）**：
  - `VA+` 接 `+5V_ANA`，`VA−` 接 `−5V_ANA`，`VD+` 接 `+5V_DIG`；`AGND` 与 `DGND` 在芯片下方单点连接。
  - 放两颗 0805 **0Ω 旁路电阻** `R_BYP_L`（短接 `VINL ↔ VOUTL`）、`R_BYP_R`（短接 `VINR ↔ VOUTR`）：Phase A 贴 0Ω，Phase B 拆 0Ω 贴 `PGA2311`。
  - `CS`、`SCLK`、`SDI` 走 `J4` 10-pin IDC 到 `ctrl-panel`；`MUTE_N` 经 `10kΩ` 上拉到 `+5V_DIG` 并引到 `J4`；`ZCEN` 接 `+5V_DIG`（开启过零检测防切换噪声）。
- *(已锁定决策：v1 不预留手动电位器焊盘。)*

### 2.3 双反相单端转差分驱动（左 `U8`、右 `U9`，均用 `OPA1656IDR`）

- **第一级（反相 `−0.357×`）**：`BUF_L` → `10kΩ (0.1%)` → 反相端；反馈电阻 **`3.57kΩ (0.1%)`** → 输出 `DRV_LN`；同相端直接接 `AGND`。
  - *可选增益跳线（2-pin 排针）*：默认不插为 `−3 dB`（适配 2Vrms DAC）；如希望适配 0.7–1.4Vrms 低输出源，可在反馈电阻处预留并联/切换跳线到 `5.0kΩ`（0 dB）或 `10kΩ`（+6 dB），并在丝印标注最大允许输入电压。
- **第二级（反相 `−1.000×`）**：`DRV_LN` → `10kΩ (0.1%)` → 反相端；反馈 `10kΩ (0.1%)` → 输出 `DRV_LP`；同相端接 `AGND`。
- **电阻精度**：4 颗差分电阻必须用 **`0.1%` 薄膜电阻**（保证 CMRR > 60dB）。
- **输出隔直 `C52–C55`**：`DRV_LP / DRV_LN / DRV_RP / DRV_RN` 各经 **`3.3µF / 50V` 薄膜电容**（NO X7R!）接到 `03-amp` 的 `TPA_IN_A/B/C/D`，隔离 TPA3255 约 `3.8V` 的内部输入偏置。

---

## Sheet 3 · `03-amp`（TPA3255 功率级与 SPICE 优化后的 LC 滤波）

### 3.1 `U1 = TPA3255DDVR` 关键配置引脚检查表

| 引脚名 | 正确接法（2×BTL 立体声，24V，450kHz 主模式） | 常见踩坑红线 |
|---|---|---|
| `M1`, `M2` | 均**直接接 `PGND`**（`M1=0, M2=0` → 2×BTL） | 绝对不能悬空 |
| `FREQ_ADJ` | **`30 kΩ (1%)` 接 `GND`** → 450 kHz Master（可并留焊盘换 `10 kΩ` 切 600 kHz） | 不要接 `DVDD`（那是 Slave 模式） |
| `OSC_IOP`, `OSC_IOM` | **悬空（NC，标记不连接）** | Master 模式下为时钟输出，**禁止接地** |
| `OC_ADJ` | **`22 kΩ (1%)` 接 `GND`**（CB3C 限流模式，EVT 按需微调） | 不要悬空 |
| `C_START` | **`0.1 µF / 25V X7R` 接 `GND`**（控制上电斜坡防 POP） | — |
| `VDD`, `GVDD_AB`, `GVDD_CD` | 从 `+12V` 各串一颗 **`3.3 Ω` 阻尼电阻**接入，每脚紧贴 `100 nF` + 共享 `10 µF` | `3.3 Ω` 抑制栅极驱动振铃（TI EVM 标配） |
| `AVDD`（内部 **`7.8 V`**） | **`1 µF / 25V X7R` 紧贴引脚接 `GND`** | **耐压必须 ≥16V/25V（不是 3.3V！）且禁止向外供电** |
| `DVDD`（3.3V）, `VBG` | 各接 **`1 µF / 16V X7R` 到 `GND`** | 内部基准/LDO，**禁止向外供电** |
| `BST_A/B/C/D` | 各接 **`33 nF / 50V–100V X7R`** 到对应 `OUT_A/B/C/D` | 必须紧贴芯片引脚 |
| `PVDD_AB`, `PVDD_CD` | 每组半桥紧贴 **`10 µF / 50V` + `100 nF / 50V`**，连到 Sheet 1 Bulk 阵列 | 功率环路面积必须最小 |
| `INPUT_A/B/C/D` | 接 Sheet 2 隔直后信号，每脚对地放 `100 pF C0G`（靠近芯片） | 确认绝对相位：TPA3255 输入→输出**反相** |
| `RESET` | **`10 kΩ` 下拉到 `GND`**（默认复位），由 Sheet 4 `TPA_RESET_N` 驱动 | **严禁上拉**（否则电源未稳时就开关） |
| `FAULT`, `CLIP_OTW` | 开漏低有效，各经 `10 kΩ` 上拉到 `+3V3`；`FAULT` 同时送 Sheet 4 保护与 `J4` | 不要悬空 |

### 3.2 开关节点 Snubber 与 SPICE 验证后的 LC + Zobel 滤波

参数已通过 [`sim/output-filter/lc_filter.sp`](../../sim/output-filter/lc_filter.sp) 与 [`monte_carlo.py`](../../sim/output-filter/monte_carlo.py)（N=1000）全过验证：
- **每个半桥开关节点（`OUT_A/B/C/D`）**：对 `PGND` 放 RC Snubber **`100 Ω (0805) + 100 pF / 100V C0G`**。
- **每路半桥 LC 滤波（共 4 路）**：
  - 电感 `L1–L4`：**`Bourns SRP1265A-100M`**（`10 µH`，`15.5A Isat`，羰基铁粉屏蔽，1265 封装）。
  - 滤波电容 `C10–C13`：**`WIMA MKS2 0.68 µF / 100V`** 到 `PGND`（注意：不要用原草案的 `1 µF`，SPICE 证明 `1 µF` 在 8Ω@20kHz 会抬升 `+1.43 dB`）。
  - 高频旁路 `C14–C17`：**`47 nF / 100V C0G`** 并联在 `0.68 µF` 旁到 `PGND`。
- **差分 Zobel 网络（每声道 1 组，跨接在 `FLT_L+` 与 `FLT_L−` / `FLT_R+` 与 `FLT_R−` 之间）**：
  - **`15 Ω / 2W` 耐脉冲金属氧化膜电阻** + **`0.47 µF / 100V` WIMA 薄膜电容**（将空载谐振压至 `+8.5 dB`）。

---

## Sheet 4 · `04-protection`（BTL 差分 DC 保护、模拟时序与继电器）

### 4.1 BTL 差分 DC 检测（通过 `sim/protection/dc_detect.sp` 验证）

> **核心原则**：24V 单电源 BTL 正常空闲时 `FLT_x+` 与 `FLT_x−` 对地均为 **`+12V`**，必须做**差分**低通采样，禁止单端对地比较。

- 每声道一组平衡 1/10 分压 + 差分 RC 低通：
  - `FLT_L+` → `100kΩ (1%)` → 节点 `S_LP` → `11.11kΩ (1%)` → `GND`
  - `FLT_L−` → `100kΩ (1%)` → 节点 `S_LN` → `11.11kΩ (1%)` → `GND`
  - **`C60 = 22µF / 25V` 无极性电解（`Nichicon UES1E220MEM`）** 跨接在 `S_LP` 与 `S_LN` 之间（`τ = 0.44 s`，`f_c = 0.36 Hz`；20Hz/30W 满功率仅 `0.063V` 感应峰值，`±2.5V` 直流故障 `0.71s` 触发）。
- 窗口比较器 `U11 = LM393DR`（由 `+5V_DIG` 或 `+12V` 供电）：
  - 检测 `|V(S_LP) − V(S_LN)| > 0.20 V`（对应扬声器端 `±2.0 V` 差分直流）；右声道同理线与（Wired-AND，利用 LM393 开漏输出直接并联上拉）。
  - **硬件故障联动**：任一声道 DC 超限或 `TPA_FAULT_N` 拉低 → `HW_FAULT_N` 拉低 → **硬件直接拉低 `TPA_RESET_N`（切断功率级）并拉低继电器驱动基极（断开音箱）**，完全不依赖 MCU。

### 4.2 Phase A 独立防 POP 时序与 24V 掉电快断（`U12 = TPS3808G01DBVR`）

实现正确的防 POP 顺序：**先释放 `TPA_RESET_N`（继电器保持断开）→ 延时 300–500ms → 继电器吸合；24V 掉电时立即先断继电器 → 再复位 TPA3255**。

- `U12` 由 `+3V3` 供电，`SENSE` 引脚通过分压监测 `PVDD`（设定当 `PVDD < 19.5V` 时 `SENSE < 0.405V` 触发掉电信号 `PWR_OK_N` 立刻拉低）。
- `VDD` 稳定且 `PVDD > 19.5V` 后：
  - 先经小延时（~50ms RC）释放 `TPA_RESET_N`（需满足 `HW_FAULT_N = 高`）；
  - `U12` 的 `CT` 引脚接 **`68 nF–100 nF`** 电容产生约 **400–500 ms** 上电延时，待 TPA3255 输出稳定到 `+12V` 共模且无 DC 故障后，拉高 `PWR_OK_DLY` 允许继电器吸合。
- 一旦拔电/关机，`PVDD` 刚跌破 `19.5V`（Bulk 电容还未放空，辅助电源仍正常），`U12` 立即拉低 `PWR_OK_DLY` → **继电器在几毫秒内先于电源塌陷断开，彻底消除关机 POP**。

### 4.3 输出继电器 `K1, K2 = Omron G5LE-1A-DC12`

- 常开触点（默认断开）：`K1` 串接在 `FLT_L+ → SPK_L+`，`K2` 串接在 `FLT_R+ → SPK_R+`（`FLT_L− / FLT_R−` 直连对应接线柱）。
- 12V 线圈侧：并接 `1N4148` 续流二极管，低边用 `MMBT3904`（基极经 `4.7kΩ` 接硬联锁使能，并加 `100kΩ` 下拉到地）。
- Phase B 控制接口：`J4` 的 `RELAY_EN` 与 `TPA_MUTE` 经二极管/开漏与硬件保护线与（Phase A 不插 `ctrl-panel` 时靠上拉保持允许，仅受硬件时序与保护控制）。

---

## Sheet 5 · `05-connectors`（接口、扩展口与测试点）

| 位号 | 器件 / 封装 | 引脚与丝印要求 |
|---|---|---|
| `J1` | `Amass XT60PW-M`（卧式 PCB） | `Pin1=+24V`, `Pin2=PGND`；丝印 **`24V SELV DC ONLY (6A–10A)`** |
| `J2` | 4× 4mm 接线柱（红/黑各 2） | `L+`, `L−`, `R+`, `R−`；丝印 **`BTL OUT - DO NOT SHORT L-/R- TO GND`** |
| `J3` | `RCJ-2123` 双联卧式 RCA | `L`（白/上）, `R`（红/下）, `AGND` |
| `J4` | 2×5 2.54mm IDC（接 `ctrl-panel`） | `1:+5V_DIG`, `2:+3V3`, `3:GND`, `4:SPI_CS`, `5:SPI_SCLK`, `6:SPI_SDI`, `7:RELAY_EN`, `8:TPA_MUTE`, `9:TPA_FAULT`, `10:ADC_AUX`（与 [`ctrl-panel/README.md`](../ctrl-panel/README.md) 严格一致） |
| `J5` | 2×6 2.54mm 排针（`EXP` 扩展口） | `I2S (BCLK/LRCLK/DATA)`, `I2C (SDA/SCL)`, `UART (TX/RX)`, `+5V_DIG`, `+3V3`, `GND`, `MUTE`, `FAULT` |
| `J8` | 2-pin XH2.54（`FAN`，DNP） | `+12V`, `PGND`（预留 48V 升级风扇） |
| `J9` | 2-pin XH2.54（`NTC`） | 散热器 10kΩ NTC 接 `ADC_AUX` / 过温比较器 |
| `TP1–TP12` | 1.0mm 测试环/焊盘 | `PVDD`, `+12V`, `+5V_DIG`, `+3V3`, `+5V_ANA`, `−5V_ANA`, `PGND`, `AGND`, `TPA_RESET_N`, `TPA_FAULT_N`, `TPA_CLIP_N`, `IN_L / OUT_L` |

---

## LCEDA Pro 4 层 PCB 布局与 DRC 必检清单（画完原理图转 PCB 时对照）

1. **推荐 4 层叠层**：
   - `Top`：全部主要 SMT 器件、功率走线、输出 LC、模拟前端（单面贴片，压低 SMT 成本）。
   - `In1`：**完整参考地平面**（模拟区下方保持干净，模拟地与功率地在 `TPA3255` 输入端/电源入口附近单点桥接，**严禁在模拟输入正下方走 Buck 或 PWM 线**）。
   - `In2`：`PVDD` 大面积铺铜 + `+12V / +5V / ±5V_ANA` 局部电源区。
   - `Bottom`：少量辅助信号、地铺铜与散热过孔回流。
2. **TPA3255 顶部散热禁布区**：`TPA3255DDVR` 顶部有导热垫（**`0.5mm / 6–8W/mK`**）压接铝顶板，芯片正上方及周围 **3–5 mm 内不放高于 2 mm 的直插器件**（电解/电感/薄膜电容保持安全间距，防止干涉铝块压紧）。
3. **功率环路最小化**：`PVDD` 局部陶瓷电容（`10µF + 100nF`）→ `TPA3255` → `PGND` 回路必须最短最宽；4 颗 `10µH` 电感紧贴 `OUT_A/B/C/D`，电感下方避免走敏感模拟线。
4. **`ADP7118ARDZ-5.0` 散热**：底部 Exposed Pad 必须连到底层大面积 `GND` 铺铜并打 6–9 颗 `0.3mm` 过孔，扛住 `0.56W` 持续散热。
5. **走线与间距**：`PVDD`（24V）与所有非同网络保持 `≥ 0.8 mm`；`PVDD` / 扬声器输出大电流路径铜宽/铺铜按 `≥ 6A` 核算；输出继电器走线同样加粗。
6. **版本与开源丝印**：顶层丝印注明 `ECA-1 amp-core REV A`、`CERN-OHL-S-2.0`、`24V SELV ONLY`。
