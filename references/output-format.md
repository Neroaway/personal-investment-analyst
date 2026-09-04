# 中文输出规范

按任务模式裁剪，不为简化成本问题输出完整 DCF。每张表注明单位/币种/截至日；重要财务数据附来源和报告期。

## 1. 估值报告顺序

1. 一页结论：当前价格、Bear/Base/Bull、合理区间、Discount/Premium to Base Fair Value、关键证伪点。Price Snapshot 必须附完整日期、时间、时区、来源和 `Close / Last / Delayed` 类型。
2. 公司如何赚钱：业务、收入/地区/产品、竞争者与护城河。
3. 5 年 + 8 季财务趋势与质量。
4. 增长驱动、管理层指引、资本配置、单位经济/营运资本（相关时）。
5. DCF 假设、UFCF、WACC、Terminal Value、Bridge、敏感性。
6. Comps、历史倍数与同行选择逻辑。
7. 三情景和综合合理价值。
8. 风险、催化剂、监控指标与数据限制。

## 2. IBKR 生命周期成本摘要表

| 指标 | 数值 |
|---|---:|
| IBKR 开户日期 | |
| 个股第一笔交易日期 | |
| 历史数据覆盖区间 | |
| 数据完整性等级 | |
| 当前股数 | |
| 当前价格 | |
| 当前市值 | |
| 账户仓位 | |
| IBKR 账面均价 | |
| 开户以来累计买入股数 | |
| 开户以来累计买入金额 | |
| 开户以来累计卖出股数 | |
| 开户以来累计卖出回款 | |
| 开户以来累计手续费 | |
| 开户以来累计净分红 | |
| 历史平均买入价 | |
| 利润摊薄成本 | |
| 利润+分红摊薄成本 | |
| 剩余净投入资本 | |
| 本金回收率 | |
| 当前未实现收益 | |
| 累计已实现收益 | |

紧随其后显示：Reconstructed Shares、IBKR Current Shares、Difference、公司行动调整和对账结论。

若 Level B：写“本结果基于开户以来完整交易及一致的股数对账；分红现金流未能完整覆盖，Profit Adjusted Cost 可用，Dividend Adjusted Cost 不作为完整结果。”

若 Level C：在数字之前写“历史交易数据未完全覆盖，因此以下摊薄成本仅为基于已获取数据的估算。”不得在标题或表格中称“完整开户以来摊薄成本”。

若当前持仓为 0：每股摊薄成本填“不适用”，另列 Lifetime Net Cash Result，并说明历史不会在未来重新买入时重置。

## 3. 历史交易明细

按时间升序：

| Trade Date | Side | Quantity | Price | Gross Amount | Commission | Net Cash Flow | Currency | Corporate Action |
|---|---|---:|---:|---:|---:|---:|---|---|

如行数过多，正文给年度汇总并将完整明细作为附件/可折叠表，但所有计算仍使用全量数据。

## 4. 估值 × 我的持仓

并列 Current Price、Bear/Base/Bull Fair Value、IBKR Average Cost、Lifetime Average Buy Price、Profit Adjusted Cost、Dividend Adjusted Cost、Position Weight、Capital Recovery Ratio。

- `Upside / (Downside) vs Current Price = (Base Fair Value - Current Price) / Current Price`
- `Discount / (Premium) to Base Fair Value = (Base Fair Value - Current Price) / Base Fair Value`
- `Cost Cushion = (Current Price - Profit Adjusted Cost) / Current Price`

`Discount / (Premium)` 为正时才可补充称为 `Margin of Safety`；为负时改为 `Premium to Base Fair Value`，不显示负的“安全边际”。当前价格与合理价值的百分比必须在标题或脚注写明分母。

回答五件事：当前低估/高估状态；账面成本的位置；真实经济成本；本金回收程度；仓位与估值/质量/集中度是否匹配。结论使用“在……假设下”并列出跟踪条件，不使用无条件收益承诺。
