# 01 · 排查证据链引擎（triage-kit）

> 把「MES 报障靠老师傅拍脑袋」变成「七步证据链 + 短板法」：结论要么有证据，要么明说下不了。

> **In English:** An incident-triage chain for MES. Confidence equals the weakest link, not the average.
> If step 2 (forensics) yields no real data rows, the engine refuses to conclude — regardless of how strong
> the other evidence looks. Missing inputs degrade specific steps and are reported one by one, never skipped.

## 现场问题

产线报「这个条码过站不了」「记录提交了却查不到」「锁定没生效」，常见处理是凭经验推演：
换个人看、换个班次看，结论就变了；事后复盘也说不清当时凭什么下的判断。

## 核心设计（面试可讲）

1. **置信度 = 最弱环节，不是平均值。**
   取代码图 0.90、SQL 取证 1.00、基线 0.95，结论置信度仍是 0.90 —— 平均分会掩盖最不可靠的一环。
2. **步骤 2 没有真实数据行，一律不下结论。**
   这是硬门禁：没查到真实数据，其它证据再漂亮也不出结论，只报缺口。
3. **`degraded` 逐条报出，不静默跳过。**
   缺代码图就标「无 `file:line` 证据」；缺只读通道就标「无真实数据行」。降级不是失败，是诚实。
4. **只算步骤 1/2/3 的证据。**
   步骤 0/0.5 是流程、步骤 4 是裁判。若把裁判（LLM 0.30）计入，任何排查都会被永久压到门禁以下。
5. **口径卡定「应有几行」。**
   「该有却没有」要靠业务预期（一个条码每道工序一行）来判，不能靠感觉。

## 跑一下

```bash
# 证据充分：应输出「可出结论」，置信度 = 最弱环节 0.90
python packages/mes-triage-kit/demo.py --sample

# 证据不足：应输出「不下结论」，并列出 3 条阻塞理由
python packages/mes-triage-kit/demo.py --sample --weak
```

```
[可出结论] 置信度 0.90（门禁 0.6）
最弱环节：1_location
理由：证据充分，可出结论
```

## 边界（诚实说明）

- 依赖现场输入：代码图、只读 DB 通道、基线快照、模块逻辑知识库、模型。缺哪项，哪步降级。
- 术语召回对口语同义不鲁棒；改善属于项目侧（补同义词 / 语义层），不改内核词表与打分算法。
- 只读：探针仅 SELECT；改数只给语句，由人执行。

## 与内核的关系

复用内核的步骤契约、证据分级、降级矩阵与报告渲染；本包只保留排查一个形态，
越界请求（开发 / 报表）会明确拒绝并指向对应形态 —— 见 `../mes-agent-kit/demo.py` 的越界判定。
