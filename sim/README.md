# sim/

ngspice 与 Python 仿真。目标不是“仿真出好指标”，而是：

- 在画板前排除明显错误。
- 优化滤波器/反馈/保护参数。
- 给测量提供预期值和容差。
- 让社区可以复现设计取舍。

## 工具

- ngspice（`brew install ngspice`）
- Python 3 + NumPy，绘图可选 Matplotlib，见[复现环境](environment.md)
- KiCad + ngspice（可选）

## 运行

```bash
make sim
# 或
./tools/run_sims.sh
```

每个 `.sp` 文件应以非零退出码表示失败（用 `.meas`/`.assert` 或 Python 后处理）。

## 测试台约定

文件头必须注释：

```spice
* Purpose:  ...
* Inputs:   ...
* Outputs:  ...
* Gate:     ...
* Model:    ...
* Source:   ...
```

- 文件名：`<block>_<test>.sp`，例如 `lc_filter_ac.sp`。
- 每个目录一个 `expected.md`：目的、门槛、结果、结论、日期。
- 输出 CSV/PNG 不入库大文件；结论写入 `expected.md`。

## 目录

```text
sim/
├── input/           输入缓冲、差分驱动
├── output-filter/   LC 滤波、Zobel、PFFB、Monte Carlo
├── protection/      DC 检测、继电器时序
├── power/           buck/LDO 纹波/瞬态
├── thermal/         1D 热模型
└── system/          功率/效率/成本预算
```

## 模型来源

- 运放：TI/ADI 官方 SPICE 模型（注意许可证）。
- TPA3255：无公开完整模型；用行为/平均模型 + EVM/样机校准。
- 无源器件：理想模型 + DCR/ESR/容差；关键电感用厂商数据。
- 扬声器：电阻 + 电感/电容模拟复杂负载。

## 仿真边界

- EMI、热、PCB 寄生、扬声器复杂阻抗不能只靠仿真。
- PFFB 稳定性必须做全负载/空载方波实测。
- 仿真结果与实测偏差要记录，用于校准模型。
