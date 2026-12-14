# 03 · 管理层只读分析（insight-kit）

> 给领导看的数字，每条都要能回答「凭什么」；答不出来的，进「待核实」，不进结论区。

> **In English:** A read-only analysis assistant for management. Every conclusion carries an evidence level
> (SQL 1.00 → LLM 0.30). Conclusions below the gate, or without a traceable evidence reference, go into a
> separate "pending review" bucket and are never written as facts. No write path by design.

## 现场问题

周会上报一个「良率下降 3.2 个点」，领导问「哪来的」——
查库算的、还是听车间说的、还是模型猜的，混在同一页 PPT 里，久了就没人信了。

## 核心设计（面试可讲）

1. **结论必须带证据等级。**
   `sql 1.00 > snapshot 0.95 > registry 0.85 > inferred 0.60 > semantic 0.50 > llm 0.30`。
2. **低于门禁只进「待核实」。**
   0.60 以下不是「不太确定」，是「不能写成事实」；输出里单独一栏，并标「需人工复核」。
3. **缺证据引用同样降级。**
   等级再高，没有可追溯的 `evidence_ref`，也进待核实。
4. **只读，不给写路径。**
   分析助手一旦能改数，所有结论的可信度都会被质疑；写操作交给业务系统。
5. **统计口径显式输出。**
   `needs_human_review` 数量直接给出来，不藏在正文里。

## 跑一下

```bash
python packages/mes-insight-kit/demo.py --sample
```

```
结论区 2 条：
  ✅ [sql 1.00] A 线良率较上周下降 3.2 个点
  ✅ [snapshot 0.95] C 线在制品数量与工单不符
待核实 1 条（不得写成事实）：
  ⚠️ [llm] B 线停线主因是换模超时 — 证据等级 llm 低于门禁；缺证据引用
```

同一条「换模超时」的结论，在别的工具里可能直接写成结论；这里它只能待在待核实栏。

## 边界（诚实说明）

- 只做只读分析与口径解释，不做排查取证、不做报表开发、不改数据。
- 结论可信度取决于底座（字典 / catalog / 文档树）的完整度；底座缺失会如实标降级。
- 不做「预测」与「归因模型」：没有证据链支撑的相关性，一律进待核实。
