# Personal Investment Analyst

面向个人长期投资者的 Agent Skill：公司基本面估值、双语三表联动 DCF、ETF 估值，以及基于 IBKR 开户以来完整现金流的真实经济成本和仓位分析。

本 Skill 遵循 [Agent Skills](https://agentskills.io) 开放格式（`SKILL.md` + `scripts/` + `references/`），同一份目录可直接用于：

| 平台 | 支持情况 |
|---|---|
| Claude Code（CLI / IDE 插件 / 桌面端） | ✅ |
| Claude 网页端 / 桌面端 / 移动端（上传 ZIP） | ✅（需开启代码执行） |
| Google Antigravity（App / IDE / CLI） | ✅ |
| OpenAI Codex | ✅（`agents/openai.yaml` 为 Codex 专用元数据，其他平台忽略） |

> 安装后连接用户自己的 IBKR 数据源即可使用。本仓库不包含 IBKR 登录功能、账户凭证或个人交易数据。

## 主要能力

- 最近 5 个完整财年、最近 8 个季度和最新公开财报分析；
- 英文在上、中文在下的三表联动 DCF Excel；
- 非财年末估值的最新季度、估值日桥接和 Post-Valuation Stub；
- DCF、可比公司、历史倍数及 Bear/Base/Bull 三情景；
- IBKR 开户以来全部买卖、费用、分红和公司行动的生命周期成本（含拆股调整）；
- Flex Query XML 一键转换、股数重建、历史覆盖检查及 Level A/B/C 数据完整性评级；
- ETF 成分股估值、盈利收益率、历史倍数和集中度分析。

## 安装

目录名必须保持为 `personal-investment-analyst`（与 `SKILL.md` 中的 `name` 一致）。如果目标目录已经存在，请先备份自己的修改，再更新或替换。

### Claude Code

```bash
# 个人级（所有项目可用）
git clone https://github.com/Neroaway/personal-investment-analyst.git ~/.claude/skills/personal-investment-analyst
# 或项目级（仅当前仓库可用）
git clone https://github.com/Neroaway/personal-investment-analyst.git .claude/skills/personal-investment-analyst
```

### Claude 网页端 / 桌面端

1. 在 Settings → Capabilities 中开启代码执行与文件创建（新版设置中名为 Create and edit files）。
2. 打包：ZIP 的顶层必须是 `personal-investment-analyst/` 文件夹，而不是直接放 `SKILL.md`。

   ```bash
   cd ..   # 位于仓库的上一级目录
   zip -r personal-investment-analyst.zip personal-investment-analyst \
     -x '*/.git/*' '*/tests/*' '*/__pycache__/*'
   ```

   Windows PowerShell：`Compress-Archive -Path .\personal-investment-analyst -DestinationPath personal-investment-analyst.zip`
3. 在 Customize → Skills 中点击 “+” → Create skill → Upload a skill，上传该 ZIP。

### Google Antigravity

```bash
# 全局（App / IDE / CLI 共用）
git clone https://github.com/Neroaway/personal-investment-analyst.git ~/.gemini/config/skills/personal-investment-analyst
# 或工作区级
git clone https://github.com/Neroaway/personal-investment-analyst.git .agents/skills/personal-investment-analyst
```

旧版 Antigravity IDE 读取 `~/.gemini/antigravity/skills/`；如新路径未生效可改放该目录。CLI 中途新增 Skill 后执行 `/skills reload`。

### OpenAI Codex

```bash
git clone https://github.com/Neroaway/personal-investment-analyst.git ~/.codex/skills/personal-investment-analyst
```

## 使用

所有平台都会根据 `description` 自动匹配，直接提问即可，例如“用估值模式分析 TSM”“计算我的 SOXX 开户以来利润摊薄成本”。需要强制调用时：

| 平台 | 显式调用 |
|---|---|
| Claude Code、Antigravity App / CLI | `/personal-investment-analyst 结合我的 IBKR 持仓分析 TSM` |
| Claude 网页端 / 桌面端 | 在提问中写明“使用 personal-investment-analyst skill” |
| Codex | `$personal-investment-analyst 使用估值模式分析 TSM` |

## 连接用户自己的 IBKR 数据

本 Skill 会优先发现当前环境中已经连接的 IBKR MCP、插件或其他只读账户工具（Claude 的连接器、Antigravity 或 Codex 的 MCP 服务器配置均可）。也可以在本机配置 IBKR Client Portal Gateway/OAuth，或提供自己导出的报表：

- **Flex Query XML（推荐）**：在 IBKR 中创建 Activity Flex Query，勾选 Account Information、Trades（Execution）、Open Positions、Cash Transactions、Corporate Actions、Transfers。单次最长 365 天，请按年导出覆盖开户日至今的全部文件，交给 Skill 后会运行 `scripts/parse_ibkr_flex.py` 转换。
- **Activity Statement CSV**：可用，但需要按 `references/ibkr-data-completeness.md` 第 6 节整理字段。

连接器和登录会话不是本仓库的一部分。不要把密码、双重认证码、Token、私钥或账户报表提交到 GitHub，也不要粘贴到公开 Issue。完整要求见 [IBKR 连接与隐私](references/ibkr-connection-and-privacy.md)。

没有账户连接时，公司估值和 ETF 研究仍可使用；涉及“我的持仓/成本”时，Skill 会要求提供只读数据连接或报表，而不会猜测账户数据。

## 最新财报原则

每次估值必须在运行当日从公司 Investor Relations、SEC/当地法定披露系统、Daloopa 或其他可靠来源确认最新公开财报，记录最新报告期、披露日期、来源 URL 和抓取时间。仓库示例、旧工作簿和历史对话不得作为“最新数据”。

如果发现新财报尚未纳入模型，估值校验必须失败；无法确认最新财报时，只能给出明确截至日期的暂定估值。

## 运行依赖

- **脚本**：Python 3.9+，仅标准库，无网络访问。Windows 上若没有 `python3`，使用 `python` 或 `py -3`。
- **Excel 工作簿**：平台自带电子表格/xlsx Skill 时使用之；否则需要 `openpyxl` 写入公式，以及 LibreOffice（`soffice`）重算和渲染。缺少重算引擎时，Skill 会明确标注“公式未经计算引擎验证”。
- **公司与财务数据**：可用的专业数据 MCP（如 Daloopa）、公司 IR、SEC/当地披露系统、可靠市场数据或网页检索。
- **实时/延迟价格**：用户环境中可用的市场数据工具。

数据不可得时必须披露，不允许为填满模型而虚构数字。

## 测试

```bash
python3 -m unittest discover -s tests -v
```

测试覆盖 DCF 时点与会计口径、最新财报与防前视、WACC/终值检查、非 ADR 公司、IBKR 生命周期成本、拆股调整、费用与币种、预扣税、完全清仓后重建仓位、负持仓检测、批次去重、Flex Query 解析，以及跨平台的 frontmatter 与脚本隔离运行。

## 隐私与免责声明

所有 IBKR 认证与账户数据应保留在用户自己的环境中。参见 [SECURITY.md](SECURITY.md)。

本项目只用于研究与决策支持，不构成投资、税务或法律建议，不承诺任何投资收益。

## License

[MIT](LICENSE)
