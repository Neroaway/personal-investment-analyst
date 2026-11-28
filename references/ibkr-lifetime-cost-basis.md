# IBKR 全生命周期成本口径

只要用户询问“我的”个股/ETF 成本、收益、摊薄成本、已回收本金或真实经济成本，就读取本文件。Lifetime 始终是 **Account Inception Date → Current Time**，不是当前持仓周期。中途完全清仓不重置。

## 1. 现金流定义

统一在账户基准币种中计算。逐笔外币交易使用交易日实际 FX 或 IBKR 报表折算值；不得用今日汇率重算历史投入后称为真实账户成本。

- `Total Buy Quantity = Σ Buy Quantity`
- `Buy Cash Outflow = Σ(Buy Quantity × Buy Price)`，不含手续费
- `Total Sell Quantity = Σ Sell Quantity`
- `Sell Cash Inflow = Σ(Sell Quantity × Sell Price)`，不含手续费
- `Total Buy Commission = Σ Buy Commission`
- `Total Sell Commission = Σ Sell Commission`
- `Total Other Fees = Σ 监管费、交易税/印花税等可明确归属于该证券的其他交易费用`
- `Total Trading Fees = Total Buy Commission + Total Sell Commission + Total Other Fees`
- `Corporate Action Cash = Σ 零股折现、资本返还等公司行动现金回收`
- `Lifetime Net Dividends = Σ 该证券实际税后到账分红`

使用 IBKR 报表中的已折算 gross/cash amount 时，确认其是否已含 commission，避免重复。税、ADR fee 等只在可明确归属于该证券且口径一致时纳入，并单独解释。

## 2. 四种成本不要混用

`IBKR Average Cost`：IBKR 当前剩余持仓的券商账面均价，直接读取。

`Lifetime Average Buy Price = (Buy Cash Outflow + Buy Commissions + Buy Other Fees) / Split-adjusted Total Buy Quantity`

拆股/合股后按比例调整累计买入股数，否则历史均价与当前股价不可比。

`Profit Adjusted Cost = (Buy Cash Outflow + Total Trading Fees - Sell Cash Inflow - Corporate Action Cash) / Current Shares`

`Dividend Adjusted Cost = (Buy Cash Outflow + Total Trading Fees - Sell Cash Inflow - Corporate Action Cash - Net Dividends) / Current Shares`

Profit Adjusted Cost 只在 Trades 完整且股数对账一致时可作为完整结果。Dividend Adjusted Cost 只在 Level A（交易、实际净分红与公司行动均完整）时作为完整结果；其他等级只输出 `partial_dividend_adjusted_cost_estimate` 并标注“估算”。结果允许为负数：这表示累计卖出及分红已超过历史投入，剩余持仓已收回本金。

## 3. 资本回收与安全垫

`Lifetime Net Invested Capital = Buy Cash Outflow + Total Trading Fees - Sell Cash Inflow - Corporate Action Cash - Net Dividends`

`Capital Recovery Ratio = (Sell Cash Inflow + Corporate Action Cash + Net Dividends) / (Buy Cash Outflow + Total Trading Fees)`

解释口径：<50% 回收较少；50%–100% 已回收部分本金；=100% 本金全部收回；>100% 累计现金回收超过历史投入。该阈值是描述，不是自动买卖信号。

`Cost Cushion = (Current Price - Profit Adjusted Cost) / Current Price`

可另算 Dividend Adjusted Cost Cushion。Cost Cushion 与估值安全边际分母不同，不能互换。

## 4. 当前持仓为零

不得除以零；Profit/Dividend Adjusted Cost 输出 null/“不适用”。改为：

`Lifetime Net Cash Result = Sell Cash Inflow + Corporate Action Cash + Net Dividends - Buy Cash Outflow - Total Trading Fees`

说明“当前已经清仓，因此不存在当前每股摊薄成本”。历史记录继续保留；未来重新买入仍承接开户以来全部现金流。

## 5. 当前持仓与仓位

读取 Ticker、Quantity、Current Price、Market Value、Position Weight、IBKR Average Cost、Cost Basis、Unrealized P&L/%、Realized P&L（可得时）。

`Position Weight = Position Market Value / Account Net Liquidation Value`

<5% 可描述为小仓位、5%–10% 正常、10%–20% 较高、>20% 集中；最终判断需结合质量、估值、行业/主题暴露、账户集中度、波动率和现金比例，不能机械建议减仓。

## 6. 综合连接

并列表达 Current Price、Bear/Base/Bull Fair Value、IBKR Average Cost、Lifetime Average Buy Price、Profit Adjusted Cost、Dividend Adjusted Cost、Position Weight 与 Capital Recovery Ratio。回答：市场估值位置、账面成本位置、真实经济成本、已回收本金程度及仓位是否与估值和风险相匹配。
