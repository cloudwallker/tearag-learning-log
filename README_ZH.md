# TeaRAG 学习进度

记录低资源 TeaRAG 检索、证据过滤与停止诊断的学习过程。

**从 BM25 检索与保留来源的图过滤，追踪 search/answer 决策、成本核算和诊断分支计划。** 研究开发当前暂停，仓库保存已有学习笔记与三题流程检查摘要。

[English](README.md) | 中文

[学习记录](notes/2026-09-30-learning-log.md) · [复现范围与局限](notes/reproduction-boundaries.md) · [实验摘要](results/smoke-summary.json)

![已实现的检索流程与待执行的诊断分支](assets/learning-map.svg)

*流程示意。诊断分支目前只完成接口准备，尚未执行。*

## 截至 2026-09-30 的进度

| 部分 | 已记录的进度 |
|---|---|
| 数据 | HotpotQA：30 题训练流程集、150 题校准集、350 题留出集；模型输入与评分标签隔离 |
| 检索流程 | 本地模型抽取三元组、BM25 检索、保留来源的知识图、Personalized PageRank 过滤 |
| 智能体循环 | 结构化 search/answer 动作，最多检索 5 次，最后一次检索后仍可回答 |
| 可观测性 | 过滤前后候选、实际可见证据、来源 ID、原响应、token、耗时和停止原因 |
| 诊断准备 | 离线审计、固定预算回看准备、四组配对分支计划的初版接口 |

官方源码固定在 [`802e859`](https://github.com/Applied-Machine-Learning-Lab/TeaRAG/commit/802e859950425390156fee8251c1ae0dcc6e0df4)。本地适配使用 Python 3.9 和已有 Llama 3 8B Q4_0 模型，尚未加载 TeaRAG 训练权重，也未复现其训练过程。

## 这阶段学到的内容

- 检索候选、PPR 选中候选和实际进入模型提示的证据是三个对象，分析遗漏时需要分别记录。
- 一个文本块被过滤后，同源三元组可能仍被保留；同源关系不能证明全部关键事实都保留下来。
- 成本统计需要包括三元组抽取和所有回答调用。本次逐题重新建图，不能把这部分成本解释为部署时已经摊销的成本。
- 严格答案不匹配可能来自表述差异；一次检索后回答错误，也不足以认定模型过早停止。

## 已有的一次最小运行

本次运行在项目暂停前结束，使用训练集前 3 题检查流程。

| 指标 | 记录值 |
|---|---:|
| 完成题目 | 3 / 3 |
| 严格答案 EM | 1 / 3 |
| 平均答案 token F1 | 0.8222 |
| 平均检索次数 | 1 |
| 输入＋输出 token | 9,167 |
| 三元组抽取 token | 7,700 |
| 在线规划与回答 token | 1,467 |
| 总耗时 | 124.98 秒 |

3 道非随机训练题用于检查链路运行。基准评价与配对停止策略实验仍待开展，摘要记录项目暂停前完成的运行。

## 验证状态与后续任务

基础实现最后记录的完整测试为 28 项通过。新增审计、回看和分支模块分别通过了 9、7、10 项合成测试，最终集成验收仍待完成。

审计仍有一项已知问题：遗漏和截断 ID 可能与证据来源或实际文本缩短不一致。下一步先补负例并修复校验，再独立审阅分支模块的最后修改，完成合成集成检查。

机制研究计划比较四组：接受原停止、回看一个过滤文本块、共同上限内追加一次检索、使用同样证据仅重新回答。实际配对执行与选择性触发规则的校准仍待开展。

## 阅读顺序与来源

1. 阅读[学习记录](notes/2026-09-30-learning-log.md)，了解思路与案例。
2. 阅读[复现范围与局限](notes/reproduction-boundaries.md)，了解适配差异和未验证结论。
3. 查看[脱敏实验摘要](results/smoke-summary.json)，核对已有数值。

主要来源：[TeaRAG 论文](https://arxiv.org/html/2511.05385v2)、[官方仓库](https://github.com/Applied-Machine-Learning-Lab/TeaRAG)、[HotpotQA](https://hotpotqa.github.io/) 与[官方答案评测脚本](https://github.com/hotpotqa/hotpot/blob/master/hotpot_evaluate_v1.py)。

整理于 2026-10-01。维护者：[cloudwallker](https://github.com/cloudwallker)。

从既有小样本记录拆解建图与在线阶段的 Token 占比及每个完成样例的平均调用次数，并保留原始样本限制。

```sh
python scripts/smoke_costs.py results/smoke-summary.json
```

总 token 数包含未完成样本消耗的部分，按完成题数分摊。若日志记录了 `kg_extraction_calls`，还会分别计算建图与其余在线调用的平均 token 消耗。这次流程检查中，建图调用 30 次、消耗 7,700 个 token，在线调用 6 次、消耗 1,467 个。缺少分阶段调用数或分母为零时，对应均值显示为 `null`。

加上 `--runs 3`，可比较同一批任务运行三次时每次重建图谱和只建一次图谱的消耗。可选字段 `reuse_scenario` 假设每轮在线用量不变，包含未完成的工作。按本日志计算，两种方案分别为 27,501 和 12,101 个 token。这里只做算术估算，未运行缓存或新推理。

## 按预算估算轮数

运行 `python scripts/smoke_costs.py results/smoke-summary.json --budget 20000`，比较每轮重建和只建一次图时可完成的整轮数。固定成本假设下没有有限上限时返回 null。仅使用已有三条样例。

## 估算定期刷新图谱的成本

`python scripts/smoke_costs.py results/smoke-summary.json --runs 5 --refresh-every 2` 假设每两轮刷新一次图谱，第 1、3、5 轮各构建一次。按这份记录估算共需 30,435 个 token，同时给出与逐轮重建、全程复用的成本差额。缺失的调用次数保留为空值。
