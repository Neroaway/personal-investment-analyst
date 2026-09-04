# IBKR 历史数据完整性与对账

## 1. 先取开户日，再取历史

优先从 Account Performance 或账户 API 读取 Account Inception Date。若只能由第一份 Activity Statement 推断，明确标记“推断，待账户资料确认”。个股第一笔交易晚于开户日并不等于覆盖不完整；必须证明检索窗口从开户日起连续覆盖。

单次 Trade API 不足时按季度反向拉取并记录每批 `coverage_start`、`coverage_end`。有限枚举窗口仍未抵达开户日时，改用 Flex Query、Activity Statement、完整 Trade History 或账户报表。不要因接口限制静默缩短区间。

## 2. 合并与覆盖

优先用 execution/trade ID 去重；无 ID 时用 date/time、symbol、side、quantity、price、commission、currency 组合键，并披露潜在误删风险。排序后检查：

- `history_coverage_start <= account_inception_date`
- `history_coverage_end >= as_of_date`（允许账户报表的正常结算滞后，但要披露）
- 批次区间之间无空档
- 该证券第一笔交易日期与历史记录一致

最终显示开户日期、个股第一笔交易、历史覆盖区间和“完整/可能不完整”。

## 3. 股数重建

`Reconstructed Shares = Total Buy Shares - Total Sell Shares ± Corporate Actions Adjustment`

与 IBKR Current Position Quantity 比较。允许的容差只用于浮点误差，不得用大容差掩盖缺口。若不一致，报告 Reconstructed Shares、IBKR Current Shares、Difference，并调查：历史交易缺失、转仓、拆股/合股、公司行动、账户迁移、外部转入持仓、API 窗口不足或 symbol/合约映射变化。

发生外部转仓时，交易现金流本身可能无法还原经济成本。除非取得转入成本、原账户完整历史和一致 FX，不得称为完整生命周期成本。

## 4. 完整性等级

- **Level A**：开户以来 Trades、Corporate Actions、实际净 Dividends 完整；连续覆盖；Current Shares 对账一致。可称“完整开户以来经济成本”。
- **Level B**：Trades 完整、连续覆盖且 Current Shares 对账一致，但 Dividends 不完整（或公司行动数据未被独立验证但股数一致）。可输出完整 Profit Adjusted Cost；Dividend Adjusted Cost 必须标“不完整/不作为完整结果”。
- **Level C**：开户日未知、Trades 不能覆盖全期、区间有缺口、股数不一致、关键 FX/转仓成本缺失等。只输出“基于当前可获得历史的估算值”。

不要因为分红列表为空就默认“完整”；需要账户报表或接口明确覆盖全期。若公司从未派息，可在用可靠公司行动/账户数据确认后视为完整。

## 5. 输出前十项检查

1. Account Inception Date 已获取或明确未获取。
2. Trades 连续覆盖开户日至当前。
3. Earliest Retrieved Coverage 足够早，而不只是 earliest trade。
4. Reconstructed Shares 与 Position 一致。
5. Corporate Actions 已计入。
6. 买卖 Commission 及相关费用未遗漏或重复。
7. Dividends 是实际税后到账且覆盖完整。
8. 所有现金流在同一币种，折算规则可追溯。
9. 跨币种历史 FX 使用实际/报表值。
10. 检查完全清仓后重新建仓，且没有重置 Lifetime。

## 6. 脚本数据约定

`calculate_adjusted_cost.py` 接收 JSON：开户日、as-of、覆盖区间、symbol、trades、current_position，可选 dividends/corporate_actions 和完整性布尔值。`cash_flow`/`gross_amount` 视为不含 commission 的证券 gross cash；若提供 quantity×price，脚本以逐笔换算后 gross 为准。外币记录需 `fx_rate_to_base`。

`reconcile_ibkr_history.py` 接收多个 `trade_batches`，检查区间、合并去重后调用计算器。脚本验证已获取数据，不替代从 IBKR 主动拉取数据。
