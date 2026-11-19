# .github/workflows/

CI 规划。当前没有硬件/固件工程，因此暂不启用会失败的工作流。工程建立后按下面顺序加入。

## 计划

### `hardware.yml`

触发：`hardware/**`、`docs/**` 变更。

- 安装 KiCad + `kicad-cli`。
- ERC：`kicad-cli sch erc`。
- DRC：`kicad-cli pcb drc`。
- 导出 BOM/CPL/Gerber，检查文件存在/非空。
- 检查 BOM 每个器件有 MPN/LCSC/替代料。
- 失败时上传报告 artifact。

### `sim.yml`

触发：`sim/**`、`tools/run_sims.sh` 变更。

- 安装 ngspice/Python 依赖。
- `make sim`，运行所有测试台。
- Python 后处理断言（增益/相位/纹波/保护时间）。
- 上传 PNG/CSV artifact。

### `firmware.yml`

触发：`firmware/**` 变更。

- `arm-none-eabi-gcc` 构建。
- 主机单元测试。
- `clang-format --dry-run --Werror`。
- `cppcheck`/`clang-tidy`。
- 上传 `.bin/.hex/.map`。

### `docs.yml`

触发：`**/*.md` 变更。

- markdownlint。
- 链接检查（内部/外部）。
- 图片/大文件检查。

### `release.yml`

触发：`release-v*` tag。

- 构建硬件发布包（Gerber/BOM/CPL/iBOM）。
- 构建固件。
- 打包机械文件/测量报告。
- 生成 `SHA256SUMS`。
- 创建 GitHub Release。

## 原则

- CI 只做“能自动判断”的检查；热/EMC/听感必须人工。
- 所有检查必须可本地复现（`make`/脚本）。
- 失败信息要指向具体文件/行/网络。
- 不把密钥/供应商账号放 CI；BOM 价格查询用公开 API/手动。
