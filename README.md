# Personal Investment Analyst

面向个人长期投资者的 Codex Skill：公司基本面估值、双语三表联动 DCF、ETF 估值，以及基于 IBKR 开户以来完整现金流的真实经济成本和仓位分析。

> 安装后连接用户自己的 IBKR 数据源即可使用。本仓库不包含 IBKR 登录功能、账户凭证或个人交易数据。

## 主要能力

- 最近 5 个完整财年、最近 8 个季度和最新公开财报分析；
- 英文在上、中文在下的三表联动 DCF Excel；
- 非财年末估值的最新季度、估值日桥接和 Post-Valuation Stub；
- DCF、可比公司、历史倍数及 Bear/Base/Bull 三情景；
- IBKR 开户以来全部买卖、费用、分红和公司行动的生命周期成本；
- 股数重建、历史覆盖检查及 Level A/B/C 数据完整性评级；
- ETF 成分股估值、盈利收益率、历史倍数和集中度分析。

## 安装

需要已安装 Git 和 Codex。克隆到个人 Skills 目录：

```bash
git clone https://github.com/Neroaway/personal-investment-analyst.git ~/.codex/skills/personal-investment-analyst
```

重新开始一个 Codex 对话后，可显式调用：

```text
$personal-investment-analyst 使用估值模式分析 TSM
$personal-investment-analyst 结合我的 IBKR 持仓分析 TSM
$personal-investment-analyst 计算我的 SOXX 开户以来利润摊薄成本
```

如果目标目录已经存在，请先备份自己的修改，再更新或替换；不要执行会丢失本地改动的命令。

## 连接用户自己的 IBKR 数据

本 Skill 会优先发现当前 Codex 环境中已经连接的 IBKR MCP、Plugin 或其他只读账户工具。用户也可以在本机配置 IBKR Client Portal Gateway/OAuth，或提供自己导出的 Activity Statement/Flex Query。

连接器和登录会话不是本仓库的一部分。不要把密码、双重认证码、Token、私钥或账户报表提交到 GitHub，也不要粘贴到公开 Issue。完整要求见 [IBKR 连接与隐私](references/ibkr-connection-and-privacy.md)。

没有账户连接时，公司估值和 ETF 研究仍可使用；涉及“我的持仓/成本”时，Skill 会要求提供只读数据连接或报表，而不会猜测账户数据。

## 最新财报原则

每次估值必须在运行当日从公司 Investor Relations、SEC/当地法定披露系统、Daloopa 或其他可靠来源确认最新公开财报，记录最新报告期、披露日期、来源 URL 和抓取时间。仓库示例、旧工作簿和历史对话不得作为“最新数据”。

如果发现新财报尚未纳入模型，估值校验必须失败；无法确认最新财报时，只能给出明确截至日期的暂定估值。

## 数据源与可选依赖

Skill 本体和成本计算脚本仅使用 Python 标准库。完整体验取决于用户环境中的数据能力：

- 公司与财务数据：Daloopa（如已安装）、公司 IR、SEC/当地披露系统、可靠市场数据或 Web Search；
- 实时/延迟价格：用户环境中可用的市场数据工具；
- IBKR 账户：用户自行连接的只读工具、Gateway/OAuth 或导出的 Flex Query/Activity Statement；
- Excel：支持创建和校验 `.xlsx` 的电子表格工具。

数据不可得时必须披露，不允许为填满模型而虚构数字。

## 测试

```bash
python3 -m unittest discover -s tests -v
```

测试覆盖 DCF 时点和会计口径、最新财报门槛、WACC/终值检查、IBKR 生命周期成本、完全清仓后重建仓位、分红完整性和零持仓处理。

## 隐私与免责声明

所有 IBKR 认证与账户数据应保留在用户自己的环境中。参见 [SECURITY.md](SECURITY.md)。

本项目只用于研究与决策支持，不构成投资、税务或法律建议，不承诺任何投资收益。

## License

[MIT](LICENSE)
