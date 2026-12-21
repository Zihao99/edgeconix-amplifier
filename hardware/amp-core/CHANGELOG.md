# amp-core 版本记录

## Rev A · 2026-12-21 · 打样候选

初次归档逐文件比对本机工程一致。之后仅在仓库副本中更改 02-input 和 PCB2 的器件信息，原工程保持不动。编辑器记录版本 4.1.78，当前副本待重新打开验证。

- C50–C55 由 [KEMET R82CC4220DQ70J](https://search.kemet.com/component-documentation/download/specsheet/R82CC4220DQ70J) 改为 [WIMA MKS2B043301H00JO00](https://www.tme.com/ca/en/details/mks2-3.3u_50-5%25-r/tht-film-capacitors/wima/mks2b043301h00jo00/)。3.3µF、50V、±5%，本体 7.2×5.5×11.5mm。沿用原符号与通孔封装，实际孔距 5.08mm、孔径约 1mm，标称引脚间距 5mm，需试插。改为本地器件，解除旧料号与器件级 3D 绑定。供应商料号待核实，禁止按旧 C3777325 下单。
- 日志去除删除项后为 204 个器件、3168 条线、456 个过孔、7 个铜区。此前记录误计了已删除图元。静态检查可确认分区名称、层和网络，未验证实际填充和连通性。
- 按 PCB2 纠正 C30–C33 尺寸，更新[机箱选型](../../mechanical/enclosure/README.md)。PCB、机箱及电容价格暂沿用原预算，待报价。

打样时记录 Git 提交、丝印和批次。改板另建版本条目，保留制造包、测试证据及对应标签。
