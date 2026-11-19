# tools/

工程辅助脚本。原则：可复现、无隐藏依赖、输出可读。

## 已有

| 脚本 | 用途 |
|---|---|
| `run_sims.sh` | 运行 `sim/**/*.sp` 全部 ngspice 测试台 |
| `kicad_check.sh` | 对 `hardware/**/*.kicad_pro` 跑 ERC/DRC |

## 计划

| 目录 | 用途 |
|---|---|
| `bom/` | BOM 合并/成本计算/替代料检查/LCSC 链接生成 |
| `measure/` | QA40x/E1DA 测量自动化、CSV/PNG、回归对比 |
| `sim/` | 滤波器综合、Monte Carlo、热/功率模型辅助 |

## 约定

- Python 3.9+；依赖写入 `requirements.txt`（待创建）。
- 脚本必须支持 `--help`，错误信息可操作。
- 输出 JSON/CSV 便于 CI/对比；不要只打印彩色文本。
- 不把密钥/个人路径写进脚本。
