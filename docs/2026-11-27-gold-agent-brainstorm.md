# 黄金多尺度预测 Agent —— 头脑风暴会议底稿

> 会议日期：2026-11-27
> 参与：产品方 + AI 顾问
> 状态：设计讨论稿（未冻结），后续修改以 git 历史为准
> 目的：沉淀三轮讨论的决策要点，作为之后开发的对照基准

---

## 0. 一句话目标

构建一个聚焦**黄金**的预测 Agent：给出明天 / 一周 / 一个月 / 半年 / 一年五个尺度的走势与**潜在可能性**（概率分布+情景，而非点预测），核心要求是**思维链可复盘迭代**，而不是一次性提示词工程。

---

## 1. 总体架构共识（第一轮讨论）

### 1.1 核心设计判断

- **多时间尺度 = 不同预测范式**，不应共用一个 pipeline：
  - 明天/一周：情绪、资金流、技术面主导 → LLM + 量化信号（短周期 LLM 增益最大）；
  - 一个月：基本面 + 行业轮动 + 宏观拐点 → LLM 情景推理 + 结构化模型；
  - 半年/一年：估值、盈利周期、宏观趋势 → 基本面建模主导，LLM 做叙事层。
- 文献共识：thinking-only 的 LLM 在递归时间任务上准确率常低于 10%，信息检索也不够，**Deep Research 式多步规划+证据综合**才显著有效（见 FINDEEPFORECAST，EMNLP 2026）。→ 正确架构是**混合式**：LLM 负责信息融合与情景推理，数值预测交给时序模型。
- "潜在可能性"的输出契约：每个预测必须带 {方向概率, 目标区间 P25/P50/P75, 关键触发条件, **改判触发条件**}。改判条件是天然的复盘锚点。

### 1.2 架构草图

```
数据层：行情/新闻/财报/宏观 → 数据 Agent（清洗+打分+入库）
        ↓
分析层：研究员 Agent（基本面）+ 量化 Agent（信号）+ 情绪 Agent（新闻）
        ↓
决策层：多空辩论 → 首席 Agent 合成 → 输出分布 + 置信度 + 触发条件
        ↓
记忆层：预测日志（不可变）+ 情景记忆 + 反思记忆（可更新）
        ↓
复盘层：定时对账 → 归因 → 写回记忆 → 迭代
```

### 1.3 防自欺纪律（第一性难题）

- 严格 point-in-time 数据，防前视偏差（2026 年文献审查的重点）；
- 预测落库即冻结，事后不可改写；
- 用 IC/RankIC、方向准确率、校准度（Brier score）等量化指标评判，不用"感觉讲得对"。

---

## 2. 黄金品种专项（第二轮讨论）

### 2.1 定价本质

黄金 = **实际利率（负相关，核心因子）+ 美元（负相关）+ 避险/央行购金需求（正相关）** 三力合成。
2022 年后实际利率与金价的历史负相关多次失效（央行购金改写定价）→ 任何只看"实际利率→黄金"的模型已过时；Agent 的核心难点是 **regime 切换**，这正是 LLM 推理层的价值所在。

### 2.2 按时间尺度的输出契约（黄金版）

| 尺度 | 预测对象 | 主导因子 | 输出形式 |
|---|---|---|---|
| 明天/一周 | 方向 + 波动区间 | 事件、持仓、美元短线 | 方向概率 + 支撑压力位 |
| 一个月 | 区间 + 主导叙事 | 美联储 + 地缘 | 情景概率（鹰/鸽/突发加权） |
| 半年/一年 | 目标价区间 + regime 判断 | 实际利率中枢 + 央行购金 + 财政 | 年度区间 + 中枢假设 + regime 标签 |

半年/一年预测必须显式输出**当前 regime**（如"高实际利率+央行购金对冲 regime"），金价的可预测性几乎全来自 regime 持续性。

### 2.3 市场基准锚

黄金是 24 小时全球品种（伦敦金 / COMEX / 沪金），"明天"必须定义清楚是哪个市场 → 建议以 **COMEX 主力收盘**为基准锚。

### 2.4 量化信号清单

**核心层（必做）：**
1. 10Y TIPS 实际利率（第一因子）：20 日变化率；与金价滚动 60 日相关性——相关性本身是 regime 指标（强→利率主导；弱→其他因子主导）；
2. DXY 及动量；
3. 实际利率-金价相关性断裂检测（央行购金 regime 探测器）；
4. CFTC 非商业净持仓（每周二，投机拥挤度，极端持仓常为反向指标）。

**第二层：**
5. 全球黄金 ETF 持仓周变化（SPDR 等，西方资金流）；
6. 央行购金季度数据（世界黄金协会，低频但改变中枢）；
7. 地缘政治风险指数（Caldara-Iacoviello GPR）+ 事件流；
8. 美元实际广义汇率、美债期限结构（衰退预期利好黄金）；
9. 期权隐含波动率 / IV skew（短期预测最有信息量的期权信号）。

**落地原则**：信号不进 prompt 文字，进**因子状态表**（当前读数 + z-score + 近期变化 + 历史敏感度），研究员读表写推理，辩论有共同事实基础。短期可配轻量时序模型出基线预测，LLM 做"事件层修正"（Stock-R1 式人机分工）。

### 2.5 数据抓取分工（关键架构原则）

**DeepSeek API 是"算力/推理外包"，不是数据源；Kimi 的 MCP 插件（iFinD / Wind / FRED）才是数据源。**

| 数据 | 来源 | 频率 | 拿法 |
|---|---|---|---|
| TIPS 实际利率、DXY、宏观序列 | FRED（Kimi 官方插件） | 日 | MCP 拉取 |
| 沪金/伦敦金行情、库存 | iFinD 或 Wind（Kimi 插件） | 实时/日 | MCP |
| 央行购金、ETF 流 | 世界黄金协会 + ETF 官网 | 周/季 | 定时抓取 + LLM 清洗 |
| 新闻/事件 | 抓取 → DeepSeek 批量摘要打分入库 | 实时 | DeepSeek 是处理器不是源 |
| 研报/长文 | Kimi 长上下文读原文；DeepSeek flash 批量粗筛 | 不定期 | 分层 |

### 2.6 MVP 范围裁剪（共识）

1. 先做**一周和一个月**两个尺度；
2. 因子表先做 5 个：TIPS 实际利率、DXY、CFTC 持仓、ETF 流、利率-金价相关性；
3. 预测日志 + 每日复盘 Agent **第一天就上线**（数据飞轮是壁垒）；
4. 数据源 FRED + iFinD 两个 MCP 就够，新闻层第二周再加。

---

### 2.7 免费数据源实测结论（2026-11-27，已跑通验证）

**重要发现：FRED 已下架伦敦金序列**（`GOLDAMGBD228NLBM`，2022-01 因 ICE 授权到期移除），"金价也从 FRED 免费拿"的经验已过时。

**实测结果**（脚本 `scripts/probe_free_sources.py` + `probe_free_sources_retry.py`，样本在 `data/raw/`，报告在 `data/probe_report.json`）：

| 状态 | 源 | 说明 |
|---|---|---|
| ✅ 实测拿到真实数据 | FRED fredgraph.csv（DFII10/DTWEXBGS/VIXCLS/T5YIFR/DGS10/WALCL/HY OAS 七个序列） | 免费、免 key；**反爬怪癖：不能带任何自定义 UA，否则连接被重置**（Python requests 默认 UA 会中招，须用空 UA 或 curl） |
| ✅ 实测拿到真实数据 | BIS 有效汇率 API（stats.bis.org/api/v2） | 广义/狭义 EER，可直接交叉验证 DTWEXBGS |
| ✅ 实测拿到真实数据 | GPR 地缘风险指数（matteoiacoviello.com 月度 xls） | 日度文件名 404，月度可用 |
| ✅ 实测拿到真实数据 | 世界银行 Pink Sheet（月度大宗商品，含金/银，CC BY 4.0） | 金价月度交叉验证源 |
| ⚠️ 页面可达、数据需免费注册 | LBMA 官网（日度定盘价）、WGC Goldhub（ETF 流/央行购金） | 注册后可下载 Excel；LBMA 数据"查看免费、再分发受限"，仅限内部入库 |
| ❌ 直连被墙（本机网络） | CFTC COT 报告（SSL 持续重置）、财政部收益率曲线、IMF Datamapper | CFTC 是核心因子之一，**必须走 MCP（iFinD/Wind 均有 CFTC 持仓数据）或镜像** |
| ❌ 反爬/端点失效 | Stooq（JS 挑战）、Nasdaq Data Link（403，免费 key 可解）、CME 结算 API（403）、SHFE 日度行情（两个路径均 404，端点已改版） | 金价日内/日线用 LBMA+注册下载或 MCP；沪金走 iFinD/Wind 更省事 |
| ⚠️ 端点改版 | SPDR GLD 持仓旧 CSV 端点现返回 PDF | 新下载端点待人工确认；非 MVP 必需（ETF 流以 WGC 为准） |

**交叉验证矩阵**（哪些数据有第二来源可比对，防单源污染）：

| 数据 | 主源 | 交叉验证源 | 覆盖度 |
|---|---|---|---|
| 10Y 实际利率 | FRED DFII10 | 财政部实际收益率曲线（被墙）；FRED 家族内 DFII5/DFII30 一致性 | 中（单机构） |
| 美元指数 | FRED DTWEXBGS | **BIS EER API**（独立机构，实测可用） | **强** |
| 金价 | LBMA 日度（注册） | 世行 Pink Sheet 月度；GLD ETF 价格代理；iFinD MCP | 强 |
| CFTC 持仓 | CFTC 官方（被墙） | iFinD/Wind MCP 镜像 | 中（依赖 MCP） |
| ETF 流 | WGC Goldhub | SPDR 官方持仓（端点待修） | 中 |
| 央行购金 | WGC 季度 | IMF IFS 月度（被墙）→ iFinD/Wind 补 | 中 |
| 通胀预期 | FRED T5YIFR | 盈亏平衡通胀 = DGS10 − DFII10（本地计算） | 强（双口径） |
| 地缘风险 | GPR 指数 | 无独立第二源（事件流替代，第二周加） | 弱 |

**缺口数据（有价值、免费源拿不到，MCP 补位）**：
1. **COMEX 黄金期权 IV / skew**——短期预测最有信息量的期权信号，无免费源 → iFinD/Wind MCP；
2. **CFTC 持仓**（被墙）→ iFinD/Wind MCP；
3. **沪金行情与伦敦-沪金价差**（含人民币汇率预期）→ iFinD/Wind（SHFE 官网端点已改版，逆向成本高）；
4. **CME 成交量/持仓量、COMEX 注册库存** → iFinD/Wind；
5. **央行黄金储备月度**（IMF 被墙）→ iFinD/Wind。

**结论：MVP 五因子可 100% 免费源覆盖**（TIPS、DXY、CFTC→镜像、ETF 流、相关性均本地计算）；MCP 插件定位从"数据源主力"调整为"**交叉验证 + 缺口补位 + 便捷层**"，其中 iFinD 优先（CFTC/沪金/期权 IV 一次补齐）。

---

## 3. Agent 框架细化（第三轮讨论）

### 3.1 DeepSeek SuperAgent 参考结论

DeepSeek Harness 团队 2026-10-31 开源的 `dsh-superagent-prototype`（MIT，研究原型），核心 **Router + Worker 双层架构**：

- **Router**：常驻、唯一对外发言人，接事件、维护全局上下文、评估派单；自己不干活、不用重工具、可用小模型；
- **Worker**：每个任务一个隔离会话+独立目录，强模型+全量工具，不直接对人说话，只向 Router 汇报；
- **事件驱动**：trigger → 规则+模型评估（**observe 模式：先记录不执行**，攒审计日志再开 auto）→ Ticket+Mandate（带授权范围）→ Worker；同话题后续可直通已认领 Worker。

**映射到黄金 Agent**：Router=首席合成 Agent；Worker=三因子研究员/复盘员；Trigger=每日定时任务+数据到达+重大事件；Ticket=一次预测任务（授权范围即 Mandate）。

**值得抄**：① 上下文隔离（辩论质量前提）；② observe 模式（金融场景近乎必须）；③ 直通机制。
**不抄**：它为代码仓库场景设计，记忆架构比我们要的简单。

### 3.2 Agent 分工（按黄金驱动因子切，非股票研究流程）

```
数据采集 Agent（定时）
   ↓
宏观利率研究员 | 货币信用研究员 | 风险情绪研究员（并行，各自独立记忆）
   ↓
多空辩论 + 首席合成（Router）
   ↓
输出：每尺度 {方向概率, 区间, 主导因子, 改判触发条件}
   ↓
复盘 Agent（每日对账 + 每周归因 + 每月 regime 重估）
```

### 3.3 预测日志 schema（复盘飞轮的载体，不可变表）

```
预测ID | 时间戳 | 尺度 | 标的 | 方向概率 | 区间 | 主导因子 | 推理摘要
| 改判触发条件 | 当时 regime | → 回填：实际值 | 对错 | 归因标签
  (判断错/信息缺失/regime突变/黑天鹅) | 教训一句话
```

归因标签是整个系统最值钱的产出：攒量后可做 SFT，也可量化"哪类错误系统性犯错"。

### 3.4 LLM 选型分层

- 主推理/合成/复盘：强模型（Kimi k2 / GPT 级）；
- 每日新闻清洗、摘要、打分：便宜快模型批量跑（DeepSeek flash 类）；
- 增设**数字核验 Agent**：LLM 说"央行三季度购金 220 吨"之前必须查到原文——金融 Agent 的数字幻觉是致命的。

---

## 4. 工具层（"手和脚"）设计

原则：固定的东西封装成 tool；**回测和因子计算是确定性代码，LLM 只能选参数调用，不许现场生成数值**；LLM 生成的只有文字推理和结构化判断。

**公共工具**：`get_factor_snapshot()`、`get_price_history()`、`query_data_source(mcp, query)`、`verify_number(claim)`。

**分工工具**：
- 宏观利率研究员：`fed_calendar()`、`yield_curve()`、`cpi_nowcast()`；
- 货币信用研究员：`central_bank_gold()`、`etf_flows()`、`dxy_breadth()`；
- 风险情绪研究员：`gpr_index()`、`cftc_positioning()`、`options_surface()`（IV/skew）；
- 回测：`backtest_signal()`——参数 schema 化（信号+区间+成本），输出标准化指标（IC、方向准确率、最大回撤）；
- 复盘员专属：`compare_prediction_log()`、`write_reflection()`（带人工确认开关）。

---

## 5. 记忆数据库架构

| 方案 | 优点 | 缺点 |
|---|---|---|
| A. 结构化表+向量检索（**选定**） | 预测数据可 SQL 统计、可量化复盘 | 需事先设计 schema |
| B. 全向量记忆（MemGPT/Letta 式） | 灵活 | 对账数据放向量库是灾难、召回不可控 |
| C. 长上下文当记忆 | 零工程 | 成本爆炸、精度衰减、无法跨月复盘 |

**三层记忆、两种存储**：
1. **事实层**（SQLite/Postgres，不可变）：predictions / factor_snapshots（还原"当时看到了什么"）/ market_events；
2. **知识层**（向量库 LanceDB/pgvector）：长叙事记忆（央行购金、去美元化、美联储口径变化）；
3. **反思层**（Postgres 表+向量索引）：reflections {归因标签, 教训一句话, 适用场景标签, 置信度, 被验证次数}，预测前按"regime+因子组合"检索注入。

**反思复利机制**：教训每次命中后记录"有没有帮上忙"，验证 N 次升权、被证伪降权——从静态 prompt 到可迭代思维链的最小闭环。

---

## 6. 辩论协议与上下文管理

```
第 0 轮：Router 发 briefing 包（因子快照+相关事件+上次预测回顾+相关教训），按因子裁剪
第 1 轮：三研究员并行出观点卡 {方向, 概率, 论据≤3条, 最大风险, 改判触发条件}
第 2 轮：交换观点卡，互相 rebuttal（只攻击论据，≤300 字）
第 3 轮：可修正一次（或不改），给最终卡
合成：Router 只读 3 张最终卡+rebuttal 摘要，输出合成预测+采纳/否决理由
```

**上下文管理三纪律**：① 剪裁式注入（不全员全量）；② 辩论 ≤3 轮+每轮字数上限（2–3 轮后收益饱和）；③ 状态外置（观点卡落库结构化，transcript 只作审计材料不进推理链）。

**要点提炼不靠"总结会议"**：观点卡本身就是结构化摘要，合成阶段直接消费卡片，避免二次幻觉。

**上线纪律**：observe 模式原样照搬——前 4–6 周所有预测只落库+每日推送复盘摘要，不连接实盘/自动调仓；方向准确率和校准度（预测 70% 涨的事件实际 ~70% 涨）达标后再升级。

---

## 7. 待决策 / 待办清单

- [ ] 接口定义文档：观点卡 schema、predictions/reflections 表 DDL、briefing 包格式
- [ ] 数据 schema：因子状态表 + 预测日志表
- [ ] 每日复盘 Agent 的复盘流程细则
- [ ] 技术栈选型：Agent 运行时（自研 loop / Kimi Work Automation / dsh）、消息队列、调度
- [ ] 数据源权限确认（iFinD/Wind MCP 配额）
- [ ] 复盘归因标签体系的具体枚举

---

## 8. 参考链接清单

### 学术与框架
- TradingAgents：多智能体交易框架（买方机构式分工+辩论+风险管理独立否决）。https://arxiv.org/pdf/2412.20138v4
- FinVision：多模态股价预测（Summarize/Technical/Prediction/Reflection 四模块，含图表视觉分析）。https://arxiv.org/pdf/2411.08899
- FinMem：分层记忆交易 Agent。https://arxiv.org/abs/2311.13743
- FinAgent：多模态金融交易 Agent（双层反思+工具增强）。https://arxiv.org/abs/2402.18485
- Stock-R1：一致性接地 RL——LLM 生成结构化预测动作+时序解码器，用"推理-预测-轨迹一致性"做可验证奖励。https://arxiv.org/html/2605.21975v1
- FINDEEPFORECAST：Deep Research agent 金融预测基准（EMNLP 2026；递归任务上纯思考 LLM 常 <10%）。https://aclanthology.org/2026.emnlp-main.634.pdf
- LLM 投资 Agent 综述（ACM ICAIF 2025）：架构族、评测指标、基准数据集汇总。https://dl.acm.org/doi/10.1145/3768292.3770387
- LLM 自我改进综述（2026，金融代表：FinMem/FinAgent/AlphaAgents/FinRS/QuantAgents）。https://arxiv.org/html/2603.25681v2
- 交易 Agent 执行现实性与可复现性审查（2026，前视偏差警告）。https://arxiv.org/html/2606.08285v1
- 情景/反事实推理用于市场叙事分析（EMNLP 2025）。https://aclanthology.org/2025.emnlp-main.575.pdf

### 工程参考
- FinRobot：开源金融 Agent 平台（AI4Finance）。https://github.com/ai4finance-foundation/finrobot
- DeepSeek SuperAgent 原型：`deepseek-ai/dsh-superagent-prototype`（Router+Worker 架构，MIT）。https://github.com/deepseek-ai/dsh-superagent-prototype
- DeepSeek SuperAgent 设计解析（含 observe 模式、合成负载实验）。https://www.hackaigc.com/blog/what-is-deepseek-dsh-super-agent-2026
- Vals AI Finance Agent Benchmark v2.1（2026-11，900+ 专家题，agent 研究能力评测）。https://www.patronus.ai/resources/financial-llm-benchmarks

### 本机可用数据源（Kimi Work MCP 插件）
- FRED（实际利率/DXY/宏观序列）、iFinD、Wind、SEC EDGAR、世界银行等插件已安装

---

## 9. Agent 职责逐一定义（逐轮确认稿，2026-11-28）

> 本节按依赖顺序逐个确认每个 Agent 的职责、推理逻辑与数据需求。每项设计标注确认状态；确认后不再重开，修改以 git 历史为准。

### 9.1 数据采集 Agent ——【已确认：零 LLM 原则】

- **核心判断：全系统唯一零 LLM 的 Agent**，纯确定性代码（定时→拉取→校验→标准化→落库→报警），不做任何分析解读。理由：采集层错误无法归因于"判断失误"，只会静默污染全链。
- **流程**：触发 → 拉取（按 2.7 节实测源清单）→ 三检（缺失/异常跳变/发布延迟）→ 标准化（单位、时区统一 ET、频率对齐并标记填充）→ 落库 factor_snapshots（不可变）+ factor_state（当前状态表）→ 数据质量报告上报 Router。
- **防前视基石**：记录每条数据的"可得时间"（CFTC 周二数据周五才发布），复盘一律按可得时间还原"当时看到了什么"。
- **数据源优先级**：免费权威源为主（FRED 注意空 UA 怪癖，见 2.7），MCP 为交叉验证+缺口补位+便捷层。
- 文本处理管线（新闻/讲话摘要，DeepSeek 批量）MVP 第二周再加，不塞进本 Agent。

### 9.2 宏观利率研究员 ——【已确认】

**职责**：负责"实际利率 → 黄金"传导链。核心产出不是利率方向，而是 **利率方向 × 传导系数（相关性强度）** 的乘积——2022 年后负相关多次失效（央行购金 regime），必须显式建模失效。

**负责因子**（全部来自已验证免费源，见 2.7）：

| 因子 | 用途 |
|---|---|
| DFII10（10Y TIPS） | 核心读数：z-score、20 日变化 |
| DFII5/DFII30 | 短端 vs 长端谁在动（政策预期 vs 期限溢价） |
| 实际利率分解：△DFII10 = △DGS10 − △盈亏平衡通胀 | **强制拆解步骤**，见下 |
| 10Y−2Y 期限利差 | 衰退预期（倒挂收敛利好黄金） |
| 利率-金价滚动 60 日相关性 | regime 探测器：≤ −0.6 = 利率主导；≈ −0.2 = 失效，自我降权 |
| WALCL（联储资产负债表） | QT/QE 对远端利率的压制 |
| 高收益 OAS | 金融压力事件时利率因子让位给避险因子 |

**强制拆解推理（已确认写进任务模板）**：每次观点必须回答"实际利率变化 = 名义贡献多少 + 通胀预期贡献多少"。名义利率上涨但通胀预期涨得更多（实际利率降）时黄金利多——不拆会系统性错判。数字示例：

```
实际利率 1.8→1.6%（利多黄金）= 名义 4.0→4.3%（+0.3）− 通胀预期 2.2→2.7%（+0.5）
→ 名义利率在涨但黄金该涨，论据"通胀预期 +0.5"写入观点卡供辩论
```

**通胀预期口径（已确认）**：MVP 只用**盈亏平衡通胀率 = DGS10 − DFII10**（本地减法、日度、零成本）。T5YIFR（5y5y 远端口径）序列已验证在 FRED 可用，留作备份不进 briefing。原则：**工具按错误驱动添加，不按完备性添加**。

**推理流程**：① 读 briefing（因子状态+宏观日历+上次回顾+相关教训）→ ② 实际利率分解 → ③ regime 自检（相关性低于阈值则声明降权）→ ④ 事件路径（下次 FOMC/CPI 前后实际利率走向+概率）→ ⑤ 合成观点卡 → ⑥ verify_number 核验所有引用数字。

**观点卡**：`{agent: 宏观利率, horizon, direction, probability, key_points[≤3条带数据锚], max_risk, invalidation_trigger, regime_tag, confidence}`。

**工具**：`get_factor_snapshot()`、`yield_curve()`、`fed_calendar()`、`cpi_nowcast()`、`verify_number()`。

**记忆**：只持有反思层（自己的历史观点卡+按 regime 检索的教训）；不存原始数据。

**防立场固化**：该 Agent 因子与金价负相关、天然偏空。对冲机制：① 观点卡强制 max_risk + invalidation_trigger；② regime 自检强制降权声明。**"该降权没降权"本身成为复盘归因素材——这是"思维链可复盘"的第一个具体落地点。**

**尺度分工**：一周=事件日历+持仓拥挤度互动；一个月=政策路径重定价。MVP 仅这两个尺度。
