# Rev A 制造与发布

当前仅有清单。打样前完成[评审](../../hardware/amp-core/reports/design-review.md)，在本目录准备 [manifest.json](manifest.json) 所列制造文件。生产 BOM 由 EDA 按位号导出，成本 CSV 中的合并行不可直接投产。

1. 固定工程提交、板号及 EDA 版本。记录板厚、层叠、铜厚、表面处理、过孔工艺、装配面、DNP、极性、特殊焊接和检验要求到 fabrication-notes.md。
2. 分别打包 Gerber 和钻孔，核对层数、外形及孔位。用 CPL 对照双面装配图和 iBOM 检查基准点、坐标单位、角度及贴片数量。
3. EVT 完成后填写测量报告与结果。发布工作区根目录执行 `make release-sums` 生成 SHA256SUMS，独立复核后执行 `make release-check`。文件变更后需重新审阅并生成摘要。
4. 保留仓库相对路径打包工程、清单、报告、校验和与制造文件，关联版本标签。生成物随发布包分发。命令仅检查清单、摘要和签核状态，人工复核文件内容。打样前无需 EVT 实测通过。
