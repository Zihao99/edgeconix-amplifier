# 仿真复现环境

2026-12-21 本机使用 macOS arm64、Python 3.9.6、NumPy 2.0.2、ngspice 47。CI 使用 Ubuntu 24.04、Python 3.11 和系统 ngspice。按[快速开始](../README.md)安装依赖，执行 `make sim`。保存工具版本、提交和完整标准输出。仅绘图需要另装 Matplotlib。

`python3 sim/output-filter/monte_carlo.py --seed 42` 使用默认随机种子。四个 SPICE 与三个 Python 测试台分别返回退出码。逐项对照各目录 expected.md 的范围及测试台断言，跨平台比较门槛和分布，避免用末位舍入判断失败。

热模型以 0.5mm 为 Rev A 方案，保留 1.5mm 作保守对照。电源压降、散热接触及实际负载会改变结果。24V 标称 8Ω 削顶估算仅 30.6W，需双通道实测。行为模型无法证明 PCB 寄生、EMC 或实际音质达标。
