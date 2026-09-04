# DCF 框架

仅在需要 DCF 时读取。默认采用 5 年明确预测期；商业周期、长期合同或产能爬坡需要时可扩展为 10 年，并说明原因。

## 1. 基准与 UFCF

以未杠杆自由现金流（UFCF）为主：

`UFCF = EBIT × (1 - Tax Rate) + D&A - CapEx - ΔWorking Capital`

从最近 5 个完整财年、最近 8 个季度、TTM 与最新季度资产负债表建立基准。解释一次性项目、SBC、租赁、资本化研发、并购和周期正常化处理。历史 FCF（OCF - CapEx）可用于质量核验，但不得在 Enterprise Value DCF 中混入杠杆现金流。

估值日不是财年末时，执行最新季度、Reported-to-Valuation Bridge 和 Post-Valuation Stub。DCF 首期仅包含估值日之后的 Stub UFCF；折现期由真实日期和剩余现金流中点计算，不得将完整当年预测与 Stub 同时计入。

逐年展示 Revenue、增长、EBIT Margin、Tax、D&A、CapEx、ΔOperating NWC、UFCF 和折现因子。Operating NWC 的科目和符号必须与三表一致。增长和利润率由业务/分部驱动，后期向成熟状态收敛；Long-term Gross Margin 需与产品组合、利用率、价格、折旧和周期解释一致。

Non-operating Income 默认不按 Revenue 的固定百分比预测。优先拆分利息收入、权益法收益、汇兑与其他项目，或使用可解释的正常化值。UFCF 从 EBIT 出发；非经营收益不进入 UFCF，非经营资产在 Equity Bridge 仅调整一次。

## 2. WACC

`Cost of Equity = Risk-Free Rate + Beta × Equity Risk Premium`

`WACC = E/(D+E) × Cost of Equity + D/(D+E) × Cost of Debt × (1-Tax Rate)`

必须展示 Risk-Free Rate、Beta、Equity Risk Premium、Cost of Equity、Cost of Debt、Tax Rate、Debt Weight、Equity Weight、Calculated WACC、Risk Overlay/Override 与 Selected WACC。注明每个市场参数的日期和来源。权重采用市场价值；债务成本优先由实际利息支出/债务或当前边际融资成本推导。Beta 或资本结构异常时解释调整。

`Selected WACC = Calculated WACC + Documented Risk Overlay/Override`。任何非零 override 都要有来源、理由、日期和情景归属；无说明的差异为 FAIL。地缘风险溢价不是默认 Base 输入，必须检查是否与 Beta、ERP 或 Country Risk 重复；证据不足时只放入 Bear 或敏感性。

## 3. Terminal Value 与 Bridge

默认 Gordon Growth Model：

`TV = UFCF(n+1) / (WACC - g)`，且 `g < WACC`。

用 Exit Multiple Method 交叉验证，倍数需来自真正可比且成熟的公司/历史区间，不倒推一个只为匹配股价的倍数。报告终值占 EV 比例；比例过高时明确提示模型对远期假设高度敏感。

Terminal Value/EV 达到 75% 显示 `WATCH`，达到 85% 显示 `HIGH DEPENDENCE`。同时检查终年 Revenue Growth、Gross/Operating Margin、ROIC 与再投资率的经济一致性；不得只因为 `WACC > g` 就称终值合理。

DCF Bridge 必须完整展示：

1. PV of Forecast UFCF
2. PV of Terminal Value
3. Enterprise Value
4. + Cash 与非经营性资产
5. - Debt、少数股东权益与其他债权性项目
6. = Equity Value
7. ÷ Diluted Shares（包含可预见稀释）
8. = Fair Value Per Share

避免 Cash/Debt 重复计算；若基础 UFCF 已包含某类项目，在 Bridge 中不得再次调整。Bridge 使用估值日可得的最新实际或明确桥接后数据，不得在有更新季度数据时继续使用上一财年末。

## 4. Bear / Base / Bull

每个情景至少改变 Revenue Growth、Operating Margin、FCF/UFCF Margin、WACC 和 Terminal Growth。给出场景叙事、关键运营变量与证伪条件，而非只改百分比。

| 假设 | Bear | Base | Bull |
|---|---:|---:|---:|
| Revenue Growth | | | |
| Operating Margin | | | |
| FCF Margin | | | |
| WACC | | | |
| Terminal Growth | | | |
| Fair Value / Share | | | |

情景概率仅在有依据时使用；否则直接报告区间，避免把主观概率包装成精确值。

## 5. 敏感性

至少输出 5×5 的 `WACC × Terminal Growth` 每股价值矩阵，并标记 Base 单元格。WACC 和 g 的区间需围绕基础假设且满足 `WACC > g`。可按业务主要风险增加 Revenue CAGR、终年 Margin 或 Exit Multiple 的第二张敏感性表。

## 6. 不适用或需弱化 DCF 的情况

银行/保险优先股利折现、剩余收益或 P/B/ROE；REIT 优先 AFFO 与 NAV；尚无可见盈利路径的早期公司优先情景化收入/单位经济；强周期公司使用中周期收入和利润率；资源企业考虑储量/NAV。若仍提供 DCF，显著降低结论精度并加宽区间。
