# 双语三表 DCF 工作簿

仅在普通经营公司进入估值模式或综合模式且需要 DCF 时读取。目标是交付可审计、可修改、可复用的专业 Excel 模型，而不是把静态结果粘贴进表格。

## 1. 工作簿架构

默认工作表顺序：

1. `Cover`：Ticker、Valuation Date、Latest Reported Balance Sheet Date、Price Snapshot Timestamp、当前情景、价格和关键估值输出。
2. `Assumptions`：Bear/Base/Bull 经营假设、WACC 构建、情景选择器和当前选择的驱动参数。
3. `Sources & Historicals`：最近 5 个完整财年、最近 8 个季度、来源、会计框架、归属口径、期间、币种和简化说明。
4. `Quarterly & Stub`：仅在估值日不是财年末时强制增加；展示最新季度实际数、Reported-to-Valuation Bridge、Post-Valuation Stub 与全年滚动。
5. `Income Statement`：利润表。
6. `Balance Sheet`：资产负债表。
7. `Cash Flow`：现金流量表。
8. `Schedules`：PP&E、D&A、CapEx、Operating NWC Mapping、债务、股利、股数和其他必要附表。
9. `DCF Valuation`：UFCF、日期化折现、终值和 EV-to-Equity Bridge。
10. `Sensitivity`：至少 5×5 的 WACC × Terminal Growth 矩阵。
11. `Scenarios`：Bear/Base/Bull 独立公式化估值。
12. `Checks`：公式、时点、会计口径、现金流边界和合理性检查。

必要时增加 Segment、Revenue Build、SBC、Lease、Tax 或 Comps；不得为满足固定模板而虚构公司未披露的细项。历史数据不足 5 年或 8 季时，显著披露可得期数与缺口。

## 2. 估值日、最新季度与 Stub

估值日处于财年中时，时间轴至少显示：

`FY2021A–FY2025A | 1H26A | Reported-to-Valuation Bridge | Post-Valuation Stub | FY2027E–FY2030E`

具体财年随估值日滚动，但必须保持以下原则：

- `Latest Reported Balance Sheet Date` 作为最新实际资产负债表基准，不得退回到上一财年末。
- 最新报告日到 Valuation Date 之间是 `Reported-to-Valuation Bridge`；优先用已披露月度收入、产量、CapEx、融资或分红信息，其余部分显式标记为模型估算。
- `Post-Valuation Stub` 从估值日之后开始，到本财年末结束。DCF 首期只能使用该 Stub UFCF。
- FY2026 等全年预测可用于三表展示和验证管理层指引，但 DCF 必须显式检查 `Full-Year Forecast - Pre-Valuation Portion = Post-Valuation Stub`，禁止重复计入。
- Mid-year convention 的折现期按天数计算：每期折现时点是估值日后该期剩余现金流区间的中点。使用真实日期或等效 day-count 公式，而非固定 `0.5, 1.5, 2.5...`。
- Equity Bridge 以估值日可得最新数据为准；若 Cash、Debt、Marketable Securities、Diluted Shares 或 FX 需从季末桥接，列示季末实际值、桥接变动和估值日估算值。

无法可靠建立 Stub 时，可使用财年末基准估值，但 Cover 和 DCF 页必须同时显示模型基准日、价格时间和限制，不得声称为 Valuation Date 现值。

## 3. 历史会计口径

Sources 页每个历史项目至少记录：Source ID、报表名称、期间/截至日、币种、单位、Accounting Framework、Attribution Basis、URL 和备注。

- 同一指标序列不得混用 Taiwan-IFRS、IASB IFRS、SEC XBRL 或 Non-GAAP。确需跨口径使用时，建立可见 reconciliation，并说明差异是报表分类、归属、权重还是会计准则导致。
- 净利润至少拆分 `Consolidated Net Income`、`Net Income Attributable to Non-controlling Interests` 和 `Net Income Attributable to Shareholders of the Parent`。
- `Diluted EPS = Parent Net Income / Diluted Weighted-Average Shares`；不得用 Consolidated Net Income 作为 EPS 分子。报告 EPS 与计算值差异必须在容差内，否则 FAIL。
- CFO 的净利润起点遵循原报表定义；如与利润表的 Parent Net Income 不同，使用 NCI 调节表对账，不得强制链接后假装一致。
- `Dividends Paid` 只来自现金流量表融资活动、实际现金支付明细或可验证的股利现金流。`Dividends Declared / Appropriated` 单独列示，禁止用于现金滚动。

## 4. 双语、公式与三表联动

所有用户可见标签使用同一单元格两行结构：`English\n中文`。开启 Wrap Text，设置可读行高和列宽；不得用极窄列迫使文字逐字竖排。

专业模型配色：蓝字为可编辑输入，黑字为同表公式，绿字为跨表链接，浅黄底为关键假设，浅蓝底为小计和输出。

仅允许有来源的历史实际值、市场数据、明确假设、控制项和情景选择器硬编码。所有预测、三表联动、DCF Bridge、情景结果和敏感性由公式驱动。

最低联动：

- Revenue 由业务或分部驱动；利润率和成本率推导 EBIT 与净利润。
- Long-term Gross Margin 从近期水平向可持续状态收敛，并与产品/制程组合、利用率、价格、折旧和行业周期对应。
- Non-operating Income 优先拆分利息收入、权益法收益、汇兑和其他项目，或使用可解释的正常化绝对值；默认不得作为 Revenue 的固定百分比。
- `Ending PP&E = Beginning PP&E + CapEx - D&A ± Other Adjustments`。
- `Ending Debt = Beginning Debt + Borrowing - Repayment ± Other Adjustments`。
- `Ending Equity = Beginning Equity + Parent Net Income - Cash Dividends Paid ± NCI/OCI/Other Equity Movements`。
- `Ending Cash = Beginning Cash + CFO + CFI + CFF + FX/Other`，并连接资产负债表现金。
- `UFCF = EBIT × (1 - Tax Rate) + D&A - CapEx - ΔOperating NWC`。Non-operating Income 不进入 UFCF，非经营资产只在 Equity Bridge 调整一次。

禁止使用 Cash、Equity 或含义不清的 Other 作为隐藏平衡插头。残差科目只能用于历史报表展示或有明确驱动的预测，并标记 `Residual simplification / 差额简化项`。

## 5. Operating NWC Mapping 与现金合理性

Schedules 页建立可见的 Operating NWC Mapping，至少包含：报表科目、是否纳入 Operating NWC、纳入比例、符号、理由和来源。

- Balance Sheet、Cash Flow working-capital movements 和 DCF 的 `ΔOperating NWC` 使用完全相同的科目集合与符号。
- Other Current Liabilities 只有经营性部分可纳入。税项、Dividends Payable、Debt/Lease、CapEx Payable 和融资相关负债必须排除或单独建表。
- 任何一个营运负债在 CFO 中增加现金时，要么同样纳入 DCF 的 Operating NWC，要么在可见 reconciliation 中说明为何排除。

预测期至少显示 Cash/Revenue、Net Cash、Marketable Securities、Minimum Operating Cash 和超额现金可能用途。当现金累积显著快于收入、市值或历史资本配置能力时，触发警告并检查分红、回购、投资、并购、债务偿还和币种影响；三表平衡不足以证明现金预测合理。

## 6. DCF、WACC 与情景

DCF 页显示 EBIT、NOPAT、D&A、CapEx、ΔOperating NWC、UFCF、每期起止日、现金流中点、折现期、折现因子和现值。

- `Calculated WACC` 是资本结构和市场参数计算结果。`Selected WACC = Calculated WACC + Documented Risk Overlay/Override`；非零 overlay 必须有来源、理由、日期和所属情景。
- 地缘或 Country Risk 不是默认 Base 硬编码。使用前检查是否已经通过 Beta、ERP 或 Country Risk Premium 反映，避免重复计量；无足够依据时放在 Bear 或敏感性。
- Gordon Growth 为主，Exit Multiple 为交叉验证。Bear/Base/Bull 必须改变运营和估值驱动，不只改 WACC 与 g。
- Terminal Value/EV 达到 75% 显示 `WATCH`，达到 85% 显示 `HIGH DEPENDENCE`；同时检查终年增长、利润率、ROIC 和再投资率是否经济一致。警告不代表自动 FAIL，但必须在 Cover 和结论中披露。
- ADS/ADR 公司明确 ADS 与普通股换算、股数单位和 FX；换算公式必须通过检查。

## 7. Checks 与交付门槛

Checks 页每行使用 Check、Expected、Actual、Difference、Tolerance、Status 和 Notes/Fix Hint。总状态只能是 `PASS`、`PASS WITH WARNINGS` 或 `FAIL`。

强制检查：

1. 每个预测期的 Assets = Liabilities + Equity。
2. CFO/CFI/CFF/FX 现金滚动与资产负债表现金一致，且无 Cash/Equity/Other 隐藏 plug。
3. Valuation Date、Latest Reported Balance Sheet Date、Bridge 和 Stub 起止日合法，期间不重叠且不留缺口。
4. Full-year forecast 与 Post-Valuation Stub 无重复计入。
5. Historical Accounting Framework Consistency。
6. Consolidated Net Income、NCI、Parent Net Income 与 Diluted EPS reconciliation。
7. Dividends Paid 使用现金支付数据，不是 Dividends Declared/Appropriated。
8. Operating NWC Mapping 与 Cash Flow working-capital movements 完全对账。
9. PP&E、Debt、Equity/Retained Earnings 滚动。
10. Selected WACC 与 Calculated WACC 差异；非零 override 必须有说明，否则 FAIL。
11. `WACC > Terminal Growth`、DCF Bridge、ADS/ADR 换算和 Exit Multiple 交叉验证。
12. Cash/Revenue、Net Cash 和终值依赖的合理性警告。
13. Price Snapshot 包含日期、时间、时区、来源和 `Close / Last / Delayed` 类型；缺少任一项都不得作为完整市场快照。

`PASS WITH WARNINGS` 用于数学与会计勾稽正确，但存在估算 Bridge/Stub、高终值占比或异常现金累积等需要披露的问题。会计口径错误、期间重叠、重复计入、未解释 WACC override 或隐藏 plug 必须是 `FAIL`。

交付前还必须扫描 `#REF!`、`#DIV/0!`、`#VALUE!`、`#NAME?`、`#N/A`，检查关键公式、渲染所有工作表并修复裁切、重叠和不可读格式。

工具链说明（与平台无关）：

- `openpyxl` 只写入公式、不计算结果，直接读取会得到公式文本或空缓存值，**不能据此完成错误值扫描**。先用 LibreOffice 无界面模式重算（例如 `soffice --headless --convert-to xlsx --outdir <recalc_dir> model.xlsx`），再以 `openpyxl.load_workbook(path, data_only=True)` 扫描重算后的副本；交付原始公式版本。
- 视觉复核：`soffice --headless --convert-to pdf model.xlsx` 后逐页检查；平台能读取图片/PDF 时查看渲染结果，否则在报告中写明“未完成视觉复核”。
- 平台提供电子表格/xlsx Skill（如 Claude 的 xlsx Skill）时，优先使用其重算与校验脚本。
- 既无重算引擎也无法安装时，Checks 总状态最多为 `PASS WITH WARNINGS`，并在 Cover 写明“公式未经计算引擎验证”。

无法通过强制检查时，不得称为“完整三表联动模型”；应继续修复，或在工作簿和报告中显著标为不完整草稿。公司特定的收入、利润率、CapEx、Risk-Free Rate、g、WACC 和 ADR 换算只是该模型的假设或事实，不得写成 Skill 的通用默认值。

## 8. 审计载荷 JSON（供 `validate_dcf_model_contract.py`）

从完成的工作簿汇总以下字段（日期均为 `YYYY-MM-DD`，比率用小数，如 `0.095`）。缺失的布尔项按 `false` 处理，通常会导致 `FAIL`。

| 字段 | 含义 |
|---|---|
| `analysis_run_date`、`valuation_date` | 运行日、估值日；估值日不得晚于运行日 |
| `fiscal_year_end` | 估值日所在财年的财年末；与估值日不同即视为中期估值 |
| `latest_filing_date`、`latest_reported_period_end`、`latest_reported_balance_sheet_date` | 已确认的最新财报披露日、报告期末、模型所用资产负债表日；披露日不得晚于估值日（防前视） |
| `latest_filing_verified_online`、`latest_filing_source_url`、`financial_data_retrieved_at`、`newer_filing_available` | 最新财报在线核验证据 |
| `reported_to_valuation_bridge`、`post_valuation_stub`、`stub_only_in_dcf`、`date_based_discounting`、`periods_non_overlapping` | 中期估值必需，均需为 `true` |
| `full_year_and_stub_double_counted` | 必须为 `false` |
| `history_fiscal_years`、`history_quarters`、`historical_data_limit_disclosed` | 不足 5 年/8 季且未披露则 `FAIL` |
| `accounting_framework_consistent`、`parent_net_income_used_for_eps`、`nci_reconciled`、`eps_reconciliation_difference`、`eps_reconciliation_tolerance` | 会计口径与 EPS 对账 |
| `dividends_paid_source_type` | `cash_flow_statement` / `cash_disbursement` / `verified_cash_flow` / `unavailable_disclosed` |
| `nwc_mapping_consistent`、`cash_roll_forward_tied`、`hidden_plug`、`cash_reasonableness_warning`、`cash_reasonableness_explained` | 三表勾稽与现金合理性 |
| `calculated_wacc`、`selected_wacc`、`risk_overlay`、`risk_overlay_documented`、`wacc_tolerance`（可选） | WACC 构建；`selected = calculated + overlay` |
| `terminal_growth`、`terminal_value_to_ev`、`terminal_economics_consistent` | 终值；`terminal_growth` 必须小于 `selected_wacc` |
| `price_snapshot` | `{date, time, timezone, source, type}`，`type` 为 `Close`/`Last`/`Delayed` |
| `current_price`、`base_fair_value`、`discount_premium_label` | 标签须与折价/溢价方向一致 |
| `features` | `formula_linked_three_statement`、`bear_base_bull`、`wacc_terminal_growth_sensitivity`、`ufcf`、`mid_year_convention`、`gordon_growth_terminal_value`、`exit_multiple_cross_check` 均为 `true`；ADR/ADS 上市另填 `is_adr: true`、`adr_ratio`（每 ADS 对应普通股数）与 `adr_conversion_checked` |

退出码：`0` = `PASS`/`PASS WITH WARNINGS`，`1` = `FAIL`，`2` = 载荷无法读取。
