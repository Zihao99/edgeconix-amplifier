# hardware/libs

项目本地 KiCad 库。

## 内容

```text
libs/
├── edgeconix.kicad_sym      # 符号
├── edgeconix.pretty/        # 封装
└── 3d/                      # STEP/WRL 模型
```

## 规则

- 所有符号/封装项目本地化；不依赖全局库，避免“别人打开缺库”。
- 每个符号/封装有数据手册链接、MPN、引脚/焊盘核对记录。
- 封装必须按 datasheet 的 recommended land pattern 绘制，不凭记忆。
- 3D 模型用于机械检查；不追求外观精度。
- 修改库要单独 commit，说明影响的器件/工程。

## 命名

- 符号：`ECA_<MPN>` 或 `ECA_<function>`。
- 封装：`ECA_<package>_<pin>_<MPN>`。
- 3D：与封装同名。

## 验证

- 用 KiCad 3D Viewer 检查连接器/散热器/机箱干涉。
- 打样前对照 datasheet 核对 pin 1/焊盘尺寸/热焊盘。
