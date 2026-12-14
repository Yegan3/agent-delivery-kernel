# 可复用 AI 交付内核 · 一内核四形态

**简体中文** | [English](README.md)

> 一个用**合成数据**从零重写的演示仓库：把「一次性的 Agent 交付」做成可复用的确定性内核，
> 再按四个真实场景裁成四个交付形态。
> **无客户名、无真实表名/字段/码值、无业务口径、无连接信息**；所有示例值均为合成。

## 这个仓库回答一个问题

同一个团队里，排查、报表、开发、平台配置四类任务，如果各写一套 Agent 规则，会得到四份互相漂移的标准：
排查说「证据不足不下结论」，报表说「先做出来再对」，开发说「凭工程常识推断」。
换个问法，同一份数据的结论就不一样。

本仓库的做法：**契约只写一份，流程按形态各走各的。**

## 四个形态（每个都有可跑 demo）

| 形态 | 一句话 | 核心机制 | 跑它 |
|---|---|---|---|
| [mes-triage-kit](packages/mes-triage-kit/) | 排查证据链 | 置信度 = 最弱环节；无数据行不下结论 | `python packages/mes-triage-kit/demo.py --sample --weak` |
| [mes-report-kit](packages/mes-report-kit/) | 报表三件套交付 | 口径确认门；代建环境 + 代打包 + 三点自检 | `python packages/mes-report-kit/demo.py --sample` |
| [mes-insight-kit](packages/mes-insight-kit/) | 管理层只读分析 | 每条结论带证据等级；不够进「待核实」 | `python packages/mes-insight-kit/demo.py --sample` |
| [mes-agent-kit](packages/mes-agent-kit/) | 四形态内核 | 步数自由、契约统一；越界拒绝 | `python packages/mes-agent-kit/demo.py --q "帮我做个看板"` |

四个 demo 都是零依赖（只用标准库）、可独立运行、带**负向用例**（该拒绝的时候确实拒绝）。

### 版本对照表（公开 demo ↔ 本地正式包）

本仓库放的是**脱敏演示**，不是生产包。目录名与生产包的 `plugin.json: name` 一致；版本列标出该 demo 对应的生产包版本。

| 公开目录 | 正式包 | 正式包版本 | 公开的是什么 |
|---|---|---|---|
| `packages/mes-agent-kit` | `mes-agent-kit` | v0.14.0 | 仅架构与契约演示 |
| `packages/mes-triage-kit` | `mes-triage-kit` | v0.1.0 | 短板法计分演示 |
| `packages/mes-report-kit` | `mes-report-kit` | v0.1.0 | 口径确认门演示 |
| `packages/mes-insight-kit` | `mes-insight-kit` | v0.1.0 | 证据分级演示 |

正式包含平台私有规范，**绝不在本仓库公开**，边界见 [docs/compliance.md](docs/compliance.md)。

## 「一内核」指什么

```
统一契约（四形态共用）
├── 统一信封：step / status / reason / data / generated_at
├── 证据分级：sql 1.00 > snapshot 0.95 > ast 0.90 > registry 0.85 > inferred 0.60 > llm 0.30
├── 短板法：结论置信度 = 最弱环节，且低于门禁只澄清不下结论
├── 降级矩阵：缺什么降什么，逐条报出，禁止静默跳过
├── 只读铁律：探针仅 SELECT，写操作由人执行
└── 能力清单：新增能力只加一条登记，内核脚本零改动
```

形态之间只差「流程定义」：排查走七步、报表走生成链、分析走结论分级、全量版走路由。
**新增形态不需要改内核。**

## 仓库结构

```
kernel 能力层
├── schemas/capabilities.yaml     声明式能力清单（差集 / 任务单的输入）
├── scripts/kernel.py             一句话入口：只读体检 / 差集 / 断点状态位 / 收口断言
└── tests/test_kernel.py          零依赖回归（只读安全 / 差集 / 断点 / 收口 / 可扩展）

四形态
├── packages/mes-triage-kit/          排查证据链（demo + README）
├── packages/mes-report-kit/          报表三件套交付
├── packages/mes-insight-kit/         管理层只读分析
└── packages/mes-agent-kit/           四形态内核与路由

工程说明
├── docs/ADR-001-monorepo.md      为什么用 monorepo 而不是四个独立仓库
├── docs/compliance.md            公开仓库的脱敏边界
└── examples/                     合成工作目录与自用实证模板
```

## 快速开始

```bash
# 内核：只读体检，不写任何文件
cp -r examples/workdir /tmp/demo-workdir
python scripts/kernel.py --workdir /tmp/demo-workdir --json

# 记录断点（只有显式 --step 才落状态）
python scripts/kernel.py --workdir /tmp/demo-workdir \
  --step example_channel:probe:blocked --note "endpoint_unreachable" --json

# 收口断言（能力未就绪时返回 blocked，不谎报完成）
python scripts/kernel.py --workdir /tmp/demo-workdir --finalize --json

# 全量回归
python -m unittest discover -s tests -v
```

## 核心取舍（面试可讲）

1. **状态拆三态，不是一个字段**：把「用户是否决定接入」（持久）和「当前通不通」（运行时）混成一格，
   探测失败就只能清空字段 → 被当成「没选过」→ 新能力静默跳过。
2. **任务单自包含**：旧会话上下文锁死在启动那一刻，光在新版规则里写指令它读不到；
   所以把流程输出成带命令与续跑点的任务单，执行方照单执行。
3. **收口不是终点，是判据**：受保护文件哈希不变、coverage 不变、能力就绪或明确 declined，三项同时满足。
4. **置信度取最小值**：平均值会让「三个强证据 + 一个瞎猜」看起来可信。
5. **越界拒绝是能力，不是缺陷**：单形态包明确说「这不是我该做的」，比勉强答一个更可靠。

## 为什么是 monorepo

四个形态共用同一份契约与内核脚本。拆成四个独立仓库，就要维护四份同步、跑四套回归、
做四遍脱敏 —— 而这正是「换项目内核改动数 = 0」这条验收标准要避免的。
决策记录见 [docs/ADR-001-monorepo.md](docs/ADR-001-monorepo.md)。
若将来确实需要独立仓库，可以用 `git subtree split` 按目录拆出，前期不必付代价。

## 证据等级说明（诚实边界）

本仓库证明的是**工程可靠性与可复用设计**（负向测试、断点续跑、收口断言、加能力零改动），
不是生产环境成效。演示数据全部合成，不含任何真实业务结果；实际成效需要上线后跟踪采集，
模板见 `examples/self-use-log.csv`。

公开仓库的脱敏边界（哪些能进、哪些绝不进）见 [docs/compliance.md](docs/compliance.md)。

## License

MIT
