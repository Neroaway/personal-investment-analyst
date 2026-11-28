---
name: personal-investment-analyst
description: 为个人长期投资者做公司基本面估值与 IBKR 持仓成本分析：个股/ETF 估值与合理价值、双语三表联动 DCF Excel、财报与指引复盘，以及基于 IBKR 开户以来完整交易现金流的真实经济成本、利润摊薄成本和仓位风险。Use for stock or ETF valuation, fair value, DCF or three-statement models, earnings reviews, and Interactive Brokers (IBKR) lifetime cost basis, adjusted cost or position sizing. 不用于纯技术分析、短线择时，或在无法读取账户数据时猜测个人持仓。
---

# Personal Investment Analyst

默认以简体中文交付；用户用其他语言提问时改用该语言。公司名、Ticker 和财报原始字段保留英文；专业术语首次写作“中文名称（英文缩写）”，之后可只用缩写。

## 运行环境与跨平台约定

本 Skill 遵循 Agent Skills 开放格式，可在 Claude（Claude Code、Claude 桌面端/网页端）、Google Antigravity（App、IDE、CLI）与 Codex 中使用。正文只描述所需能力，不依赖任何平台的专有工具名。

- **路径**：文中 `scripts/…`、`references/…` 均相对于本 `SKILL.md` 所在目录（下称 `<SKILL_DIR>`），不是当前工作区。执行前先确定 `<SKILL_DIR>` 的绝对路径，再运行 `python3 <SKILL_DIR>/scripts/<name>.py`；Windows 上 `python3` 不存在时改用 `python` 或 `py -3`。
- **脚本**：只依赖 Python 3.9+ 标准库，无网络访问，均支持 `--help`。把脚本当黑盒调用：先看 `--help` 和下文引用的数据约定，不要改写脚本或手工重算其公式。
- **中间文件**：JSON 输入/输出与工作簿写入当前工作区（如 `outputs/`）或临时目录，不写进 `<SKILL_DIR>`；含账户数据的文件不得提交到版本库。
- **能力发现**：联网检索、网页抓取、浏览器、MCP 服务器和文件交付方式因平台而异。按能力选择工具（例如“能检索网页的工具”“能读取 IBKR 账户的 MCP”），不要假设某个工具名存在。没有联网能力时，按“最新财报时效性门槛”第 5 条降级为暂定估值。
- **Excel 工具链**：平台提供电子表格/xlsx Skill 时遵循其流程；否则用 Python `openpyxl` 写入带公式的工作簿，再用 LibreOffice 无界面模式重算并转 PDF 做视觉复核。缺少重算引擎时，必须说明“公式未经计算引擎验证”，不得声称已通过错误值扫描或视觉复核。
- **交付**：对话式环境以文件附件交付；IDE/CLI 环境写入工作区并给出文件路径。

## 最高优先级不变量

> 个股利润摊薄成本不是当前持仓周期成本，而是该 IBKR 账户从开户日至当前时点，在该证券上的全生命周期净现金投入成本。

开户以来全部买入 + 全部交易费用 - 全部卖出回款 - 全部实际净分红，再与当前剩余持仓结合。即使中间一次或多次完全清仓，也不得重置历史。无法验证开户以来完整数据时，不得称为“开户以来摊薄成本”，必须披露缺口并降为 Level C 估算。

### DCF 时点与会计口径

DCF 不得把估值日之前已经过去的现金流再次作为未来现金流折现。估值日不是财年末时，强制使用“最新已报告季度 → Reported-to-Valuation Bridge → Post-Valuation Stub”：

- 最新季度资产负债表是实际基准；季末到估值日用可得实际数据桥接，不足部分显式标记“模型估算”。
- DCF 首期只包含估值日之后的剩余 Stub UFCF；全年预测可留在三表用于完整展示，但不得与 Stub 重复计入 DCF。
- Mid-year convention 保留，但折现期必须由估值日、每期起止日和剩余现金流中点按天数计算；禁止在中期估值中直接使用 `0.5, 1.5, 2.5...`。
- EV-to-Equity Bridge 使用估值日可得的最新 Cash、Marketable Securities、Debt、Diluted Shares 和 FX；季末到估值日的估算单独列示。
- 同一历史序列不得混用 Taiwan-IFRS、IASB IFRS、SEC XBRL 或 Non-GAAP。EPS 必须使用归属于母公司股东净利润与稀释加权平均股数，并将 NCI 差额对账。
- 无法可靠建立 Stub 时，降级为“财年末基准估值”，同时显示模型基准日与当前价格时间，不得称为估值日现值。

## 先选择工作模式

- **成本简化模式**：用户只问“我的成本、摊薄成本、收益、仓位、账户”或某 Ticker 的真实投入。只做开户日期 → 全历史现金流 → 当前持仓 → 股数对账 → 成本和完整性；不做 DCF。
- **估值模式**：用户问“值多少钱、贵不贵、DCF、合理价值”。做基本面、DCF、可比公司与 Bear/Base/Bull；普通经营公司默认同时交付双语三表联动 DCF Excel，不读取个人账户，除非用户同时要求结合持仓。
- **综合模式**：用户要求“结合我的持仓分析”。先分别完成公司估值与 IBKR 生命周期分析，再连接价值区间、个人成本和仓位。
- **财报/事件模式**：财报复盘、财报准备、指引跟踪、资本配置、业务拐点、单位经济或营运资本。只加载对应框架，不强制扩展成完整估值。
- **ETF 模式**：ETF 不做传统公司 DCF；使用成分股估值、指数盈利收益率、历史倍数、行业/因子暴露。若问个人 ETF 成本，仍执行完整 IBKR 生命周期规则。
- **组合模式**：扩展至账户净清算价值、现金、Top 5、行业/主题集中度、回撤、Beta 与整体估值；不得机械给出减仓指令。

## 数据与工具路由

先发现当前环境实际可用的工具，不臆造工具名或返回字段。

### 公司与市场数据

按以下顺序取数，并为重要数字标注来源、报告期/截至日与币种：

1. 当前环境已连接的专业财务数据 MCP/插件（如 Daloopa）；
2. SEC 文件与公司 Investor Relations；
3. 可靠的一手或专业市场数据源；
4. Web Search。

交叉核验口径冲突。拿不到的数据写“数据不可得”；人为输入写“以下为模型假设”。禁止为了填满模型虚构数字。使用历史值、管理层指引、市场一致预期和模型假设时明确分栏。

#### 最新财报时效性门槛

每次估值或财报分析都必须在运行当日主动确认最新公开财报，不得把仓库示例、旧工作簿、缓存或历史对话中的数字视为最新数据：

1. 记录 `Analysis Run Date`、`Latest Filing Date`、`Latest Reported Period End`、来源 URL 与抓取时间；
2. 优先检查公司 Investor Relations、SEC/当地法定披露系统和可用的 Daloopa 数据，确认估值日前是否出现更新的年度或季度报告；
3. 三表历史期、TTM、最新资产负债表和 Stub 起点必须采用已确认的最新报告期；新闻稿中的初步数据与正式报表分开标记；
4. 若存在可获得但尚未纳入模型的新财报，模型完整性为 `FAIL`，不得交付正式估值；
5. 若因访问限制无法确认最新财报，只能输出“基于截至 YYYY-MM-DD 数据的暂定估值”，明确数据缺口，不得使用“最新估值”措辞；
6. 用户指定历史估值日时，使用该估值日当时已公开的数据，禁止前视使用之后发布的财报。

### IBKR 账户数据

凡是用户使用“我的”并涉及持仓、成本、收益或账户，优先发现并调用已连接的 Interactive Brokers（IBKR）账户工具，至少尝试读取：

- Account Summary、Account Positions、Account Balances；
- Account Trades、Portfolio Allocation；
- 为确定开户日所需的 Account Performance / inception 信息；
- 需要时读取 Current Price、Price History、Activity Statement / Flex Query、Dividends、Corporate Actions、Transfers。

禁止根据历史对话或记忆猜当前仓位。只做完成请求所需的只读访问；若没有已连接的 IBKR 能力，说明无法验证真实账户数据，并请用户导出 Flex Query XML（推荐，每份最长 365 天，需覆盖开户日至今）或 Activity Statement，而不是编造。用户提供 Flex Query XML 时，先运行 `scripts/parse_ibkr_flex.py` 生成批次 JSON；Activity Statement CSV 需按 [数据完整性](references/ibkr-data-completeness.md) 第 6 节的字段约定手工整理。

本 Skill 不携带 IBKR 登录凭证或账户连接器。安装后必须连接用户自己的 IBKR 数据源才能读取真实账户；需要配置接入或文件导入时读取 [IBKR 连接与隐私](references/ibkr-connection-and-privacy.md)。所有认证、Token 和报表仅保存在用户自己的环境，不得写入 Skill、报告或版本库。

## IBKR 强制流程

涉及任何生命周期成本时，必须读取 [IBKR 生命周期成本](references/ibkr-lifetime-cost-basis.md) 与 [数据完整性](references/ibkr-data-completeness.md)，并按以下门槛执行：

1. **先确定 Account Inception Date**，再取个股交易；不知道开户日不得输出完整生命周期成本。
2. 数据范围固定为开户日到当前时点，而不是最近 90 天、YTD、当前持仓周期或上次建仓日。
3. 单次接口不覆盖全期时，按季度或可用窗口向前分段，直到开户日；有限窗口不足时继续寻找 Flex Query、Activity Statement、Trade History 或报表导出。
4. 合并批次、去重、检查时间缺口，并按日期重建 `买入股数 - 卖出股数 ± 公司行动调整`。
5. 将重建股数与当前 IBKR Position 对账；不一致时立即停止使用“完整摊薄成本”措辞。
6. 核验手续费、实际税后分红、公司行动、转仓/外部转入、币种与逐笔历史 FX。
7. 运行 `scripts/reconcile_ibkr_history.py` 合并批次并完成计算（它内部调用 `calculate_adjusted_cost.py`；已有单一完整区间时可直接运行后者）。只有在逐项核验覆盖区间、分红和公司行动后，才把对应的 `*_complete_since_inception` 设为 `true`；解析器输出默认全为 `false`。不得在心算或表格转录中改写公式。
8. 按 Level A/B/C 披露完整性。Level C 的数值只能称“基于当前可获得历史的估算值”。

## 分析执行

进行普通个股或综合模式时，读取 [估值框架](references/valuation-framework.md)。需要 DCF 时再读取 [DCF 框架](references/dcf-framework.md)。

核心顺序为：公司基本面 → 财务质量 → 增长驱动与指引 → DCF → Comps/历史倍数 → Bear/Base/Bull → 合理价值区间。综合模式再连接：IBKR 当前持仓 → 开户以来交易与现金流 → 经济成本 → 安全边际 → 仓位风险 → 投资结论。

估值默认覆盖最近 5 个完整财年和最近 8 个季度；缺失时按实际可得期数并披露。对金融公司、REIT、早期亏损公司或强周期公司，选择更适合的估值方法并解释为什么弱化或不用 UFCF DCF。

## 双语三表 DCF Excel 强制规则

普通经营公司进入估值模式或综合模式且需要 DCF 时，默认生成一个可下载的 `.xlsx` 工作簿；只有用户明确要求“仅文字”或“快速判断”、运行环境确实无法创建工作簿，或行业本身不适合三表 UFCF DCF 时才可省略，并说明原因。生成前必须读取 [双语三表 DCF 工作簿](references/three-statement-dcf-workbook.md)；工具链按上文“运行环境与跨平台约定”选择，若环境提供电子表格/xlsx Skill，同时读取并遵守其完整创建、渲染和校验流程。

工作簿必须满足：

- 至少包含 Cover、Assumptions、Sources & Historicals、Income Statement、Balance Sheet、Cash Flow、Schedules、DCF Valuation、Sensitivity、Scenarios 与 Checks；
- 估值日处于财年中时，增加 `Quarterly & Stub` 或等效工作区，展示最新季度实际数、Reported-to-Valuation Bridge、Post-Valuation Stub 和不重叠的 DCF 时间轴；
- 历史实际值和明确披露的假设可以硬编码；所有预测、三表联动、DCF Bridge、情景结果和敏感性必须使用 Excel 公式，禁止把计算结果硬编码成“模型”；
- Checks 不只验证公式自洽，还要验证时点、会计定义和现金流边界；总状态使用 `PASS`、`PASS WITH WARNINGS` 或 `FAIL`，定义不完整不得用资产负债表平衡代替；
- DCF 由三表/附表推导 EBIT、税、D&A、CapEx 与营运资本变动，不另建一套互不相连的预测；
- 每个面向用户的英文标题、科目、假设、检查项和图表标题，在同一单元格中换行显示中文含义：`English\n中文`；开启自动换行并确保行高、列宽可读；
- 保留专业建模颜色：蓝字为硬编码输入、黑字为公式、绿字为跨表链接；假设使用浅黄底，关键小计和输出使用浅蓝底；
- Sources 页记录完整 URL、来源名称、报告期/截至日与币种。使用残差科目、口径简化、汇率、Beta、ERP、WACC overlay 或其他人工判断时明确标为模型假设，不得伪装成公司披露；
- 至少输出 5×5 `WACC × Terminal Growth` 敏感性、Bear/Base/Bull 独立情景、Gordon Growth 终值、Exit Multiple 交叉验证及终值占 EV 比例；
- 导出前扫描 `#REF!`、`#DIV/0!`、`#VALUE!`、`#NAME?`、`#N/A`，检查关键结果区，并渲染每个工作表做视觉复核；最终报告提供工作簿下载链接或文件路径，以及模型截至日。

## 最终校验与输出

输出前读取 [输出格式](references/output-format.md)，并完成：

- 每个事实、当前价格和账户数字有来源及截至日；事实与假设分离；
- 已记录并核验 Analysis Run Date、Latest Filing Date、Latest Reported Period End、来源 URL 和抓取时间；不存在可获得但未纳入模型的新财报；
- Price Snapshot 包含完整日期、时间、时区、来源和 `Close / Last / Delayed` 类型；只有日期不得标记为完整市场快照；
- DCF 展示 WACC、Terminal Value、DCF Bridge、WACC × Terminal Growth 敏感性和三情景；
- 对普通经营公司的 DCF，双语三表 Excel 已生成并通过公式错误扫描、三表勾稽和逐表视觉复核，或已明确说明无法交付的原因；
- 对完整三表 DCF，按 [双语三表 DCF 工作簿](references/three-statement-dcf-workbook.md) 第 8 节的字段清单，从工作簿组装 JSON 审计载荷并运行 `scripts/validate_dcf_model_contract.py`；其 `FAIL` 不得交付，`PASS WITH WARNINGS` 必须在 Cover 和结论披露。该验证不替代 Excel 公式错误扫描和视觉复核；
- 同行选择解释业务、规模、增长和利润率可比性；
- IBKR 成本表显示开户日、首笔交易、覆盖区间、完整性等级、股数差异；
- 明确区分 IBKR Average Cost、Lifetime Average Buy Price、Profit Adjusted Cost 与 Dividend Adjusted Cost；
- 当前股数为 0 时不计算每股摊薄成本，而报告 Lifetime Net Cash Result；
- 当前股价、合理价值与个人成本的百分比全部标明分母口径；
- 投资结论表达条件、风险和需要跟踪的证伪点，不把仓位阈值机械转换为买卖指令。

这是一套研究与决策支持流程，不承诺收益，也不替代持牌投资、税务或法律意见。
