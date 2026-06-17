---
name: deep-research
description: Conduct deep research combining web search, knowledge base, and evidence synthesis. Use for complex medical questions requiring latest research or comprehensive literature review.
---

# Deep Research（深度研究）

用于复杂医学问题的多源研究，结合网络搜索、医学知识库检索和证据综合生成研究报告。该 Skill 成本和耗时较高，应在确实需要综合证据或最新信息时使用。

## 何时使用

- 用户提出复杂医学问题，需要多来源证据综合。
- 需要最新研究进展、文献综述或较高置信度证据。
- 单一知识库或指南检索不足以回答问题。

## 何时不要使用

- 简单医学知识查询，优先使用 `search_knowledge`。
- 只需要临床指南或专家共识，优先使用 `clinical_guideline`。
- 只需要症状风险分级，使用 `assess_risk`。
- 不要为非常简单、低风险的问题调用该 Skill，以免增加延迟。

## 函数

`deep_research(query: str, max_iterations: int = 2)`

## 参数

- `query`：必填，字符串。需要研究的医学问题。应尽量具体，包含疾病、干预、比较对象、结局或研究方向，例如“2型糖尿病 GLP-1 药物 最新证据”。
- `max_iterations`：可选，数字。控制研究规模，默认 `2`。数值越高，搜索和检索范围越大，耗时也可能增加。

## 返回

返回字典，常见字段包括：

- `answer`：格式化后的深度研究报告。
- `findings`：关键发现列表。
- `confidence`：置信度，通常为 `high`、`medium` 或 `low`。
- `sources`：来源数量。
- `evidence_level`：证据等级。
- `status`：执行状态。
- `data_sources`：数据来源说明。

## 使用建议

- 适合 ResearchAgent 在复杂问题中使用。
- 最终回答应说明证据强度、局限性和适用范围。
- 如果工具失败或证据不足，应明确说明，不要补造结论或来源。
