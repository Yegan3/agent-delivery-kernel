# 04 · 四模式内核（agent-kit）

> 排查 / 报表 / 开发 / 平台配置共用一套契约：步数自由、契约统一；换项目内核改动数 = 0。

> **In English:** The four-form kernel. Four delivery forms share one contract (unified envelope, evidence
> levels, weakest-link scoring, degradation matrix, read-only invariant) while owning their own workflows.
> Routing priority: triage > platform config > development > reporting. Out-of-scope requests are refused
> with a pointer to the form that should handle them.

## 为什么需要内核

四个场景如果各写一套，会得到四份互相漂移的规则：
排查说「证据不足不下结论」，报表说「先做出来再对」，开发说「凭工程常识推断」——
同一个项目里，agent 换个问法就换一套标准。

内核的做法是：**流程各走各的，契约只有一份**。

## 核心设计（面试可讲）

1. **步数自由、契约统一。**
   七步只是排查的主链；报表走生成链、开发走改动清单。四者共用统一信封、红线、降级矩阵、
   短板法、报告框架、算子池。新增形态 = 加一份流程定义，内核零改动。
2. **路由优先级：排查 > 平台配置 > 开发 > 报表。**
   现场故障最急，具体优先于泛化。
3. **内核 / profile 分层。**
   内核只放规则与流程；表名字段、口径、信号词、账号全部在项目侧 `$WORKDIR`。
   验收标准是「换项目时内核改动数 = 0」——要改内核才能适配，说明边界破了。
4. **首次接成分层收资料。**
   L0 公共层收一次（项目标识 / 源码路径 / 字典 / 只读账号键名），L1 按形态首次触发再收。
   避免「只问一个排查题，却被要求交齐四套资料」。
5. **升级补接入不靠人记得。**
   声明式能力清单 × 项目态 = 能力差集；输出自包含任务单（步骤 / 命令 / 确认门 / 续跑点），
   旧会话读不到新版规则也能照单执行。

## 跑一下

```bash
# 命中排查：路由到 mode3-triage
python packages/mes-agent-kit/demo.py --sample

# 越界：报表请求被拒绝，并指向 report-kit
python packages/mes-agent-kit/demo.py --q "帮我做个良率看板"

# 信息不足：不猜，反问补对象与现象
python packages/mes-agent-kit/demo.py --q "这个不行"
```

```
问题：这个条码为什么过站不了
路由：mode3-triage（越界：否）
置信度：1.0
```

## 单模式分叉的价值

全量包适合自用与全栈交付；但把同一个包给「只需要报表」或「只做排查」的团队，会带来路由干扰：
问报表时被带到插件开发，问配置时被带到代码定位。

所以同一内核可以裁成单形态发布（`triage-kit` / `report-kit` / `insight-kit`），
每个都保留**越界拒绝**能力——这比「什么都能答一点」更可靠。

## 边界（诚实说明）

- 内核不含任何项目值；演示用的词表与数据全部为合成。
- LLM 确认层未接入：当前是关键词粗筛 + 确定性反问；语义裁判由宿主模型按契约产出。
- 词表与召回质量属于项目侧，内核只测不调。
