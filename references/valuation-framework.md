# 公司估值与长期投资研究框架

仅在估值模式或综合模式读取本文件。目标是回答“公司靠什么赚钱、未来现金流由什么驱动、合理价值区间是多少”，而不是套用固定模板填空。

## 1. 事实底座

列示公司名、Ticker、当前股价与截至时间、报告币种、市值、企业价值（EV）、行业、核心业务、收入来源、地区、产品和主要竞争对手。用一段话回答“这家公司靠什么赚钱”。区分有机增长、并购增长、价格、销量、组合变化与汇率。

默认整理最近 5 个完整财年及 8 个季度：Revenue、YoY Growth、Gross Profit/Margin、Operating Income/Margin、Net Income、EPS、Operating Cash Flow、CapEx、自由现金流（FCF）及 Margin、Cash、Debt、Net Cash/Debt、投入资本回报率（ROIC）、净资产收益率（ROE）。

每个表格注明期间、单位、会计框架、GAAP/Non-GAAP、归属口径与来源。若财政年度、TTM、自然年度或会计口径不同，不直接混算。同一 EPS 序列不得混用 Taiwan-IFRS、IASB IFRS、SEC XBRL 或调整后口径；EPS 分子使用归属于母公司股东净利润，并与 NCI 对账。ROIC 的 NOPAT 与投入资本定义必须写明。

## 2. 质量、驱动与风险

- 收入质量：经常性、客户/产品/地区集中度、合同期限、递延收入、RPO/Backlog。
- 利润质量：价格/组合、产能利用率、SBC、一次性项目、GAAP 与调整后差异。
- 现金质量：净利润到 OCF/FCF 的转换、应收/存货/应付、维持性与成长性 CapEx。
- 资产负债表：净现金/净负债、偿债期限、利息覆盖、回购债务与潜在稀释。
- 护城河：转换成本、网络效应、品牌、成本优势、规模、IP、监管或分销。
- 增长驱动：容量、渗透率、价格、份额、产品周期、地区扩张、行业周期。
- 风险与证伪点：竞争、客户、技术、监管、地缘、资本强度、周期和会计质量。

## 3. 事件型子模式

- **Earnings Review**：actual vs prior vs guidance/consensus；价格、销量、组合、利润率、现金流；管理层口径变化和下一期关注点。
- **Earnings Prep**：列出共识、管理层指引、关键 KPI、三种可能结果和需要追问的问题，不预测无法验证的“准确数字”。
- **Guidance Tracker**：逐期保存初始指引、上调/下调、实际完成度与管理层可信度。
- **Capital Allocation**：比较再投资、并购、回购、分红、去杠杆的回报与时点；回购需结合估值和 SBC 稀释。
- **Inflection**：寻找订单、库存、利用率、单位经济、利润率、客户留存或资本开支的二阶变化，并注明领先/滞后属性。
- **Unit Economics**：按行业选 KPI；写清单位、分母、获客成本、生命周期价值、留存、贡献利润和资本强度。
- **Working Capital**：拆解 DSO/DIO/DPO、现金转换周期及其对 UFCF 的可持续影响。
- **Initiation / Research Note**：先给可证伪投资主线，再给事实、估值、催化剂、风险与监控清单；研究更新应说明“什么变了”。
- **Build Model**：事实历史、管理层指引、市场一致预期和分析师假设分层，所有关键假设可追踪。

## 4. 可比公司与历史倍数

同行优先按业务模式、收入驱动、地区/监管、规模、增长、利润率和资本强度选择，而不是只看行业标签。解释纳入及排除逻辑。至少比较：P/E、Forward P/E、EV/EBITDA、EV/Revenue、P/FCF；增长差异大时可加 PEG。负分母或会计口径不兼容时标记 N/M，不用无意义倍数。

同时检查公司自身历史倍数区间，但先判断商业质量、增长、利率和资本结构是否已经改变。Comps 给出隐含每股价值范围，不能把同行中位数机械当成目标价。

## 5. 综合合理价值

将 DCF、Comps、历史倍数、增长质量、资产负债表与竞争位置进行三角验证。按方法适用性赋予显式权重或给出区间，不制造虚假精度。

- `Upside / (Downside) vs Current Price = (Base Fair Value - Current Price) / Current Price`
- `Discount / (Premium) to Base Fair Value = (Base Fair Value - Current Price) / Base Fair Value`

第二项为正时可补充称为 `Margin of Safety / 安全边际`；为负时必须显示 `Premium to Base Fair Value / 相对基准价值溢价`，不得输出负的“安全边际”。

同时报告 Bear/Base/Bull 合理价值、关键假设、当前价格位置、方法分歧和最大敏感因素。

## 6. ETF 例外

VOO、QQQM、SOXX 等 ETF 不做公司 UFCF DCF。分析指数/策略、费率、跟踪误差、集中度、Top Holdings、行业/因子/地区暴露、成分股预期盈利与估值、指数盈利收益率、历史估值区间和再平衡规则。个人成本仍按 IBKR 全生命周期现金流计算。
