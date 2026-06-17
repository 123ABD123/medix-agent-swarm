---
name: clinical-guideline
description: Search clinical practice guidelines and expert consensus documents. Use when user needs authoritative treatment standards or evidence-based medical recommendations.
---

# Clinical Guideline（临床指南检索）

用于检索临床诊疗指南、专家共识和循证医学建议。该 Skill 适合获取权威治疗标准、诊疗规范或医学证据，不用于替代医生的个体化诊疗。

## 何时使用

- 用户需要权威指南、诊疗标准、治疗原则或专家共识。
- 需要验证某个医学建议是否有指南依据。
- ResearchAgent 需要为最终回答提供证据支持。

## 何时不要使用

- 只需要通用疾病科普时，使用 `search_knowledge`。
- 需要最新研究进展或多源综合研究时，使用 `deep_research`。
- 用户存在紧急症状时，应优先处理风险评估和就医建议。

## 函数

`clinical_guideline(query: str, max_results: int = 1)`

## 参数

- `query`：必填，字符串。疾病名称、治疗主题或指南查询词。建议包含疾病和指南意图，例如“高血压 临床指南”“糖尿病 诊疗规范”。
- `max_results`：可选，数字。最多返回指南数量，默认 `1`。通常保留默认值；需要多条指南对照时可增加。

## 返回

返回字典，常见字段包括：

- `answer`：格式化后的临床指南内容。
- `guideline_title`：指南标题或相关主题。
- `organization`：发布机构。
- `year`：发布年份。
- `source`：结果来源说明。

## 使用建议

- 查询词应尽量使用标准疾病名或诊疗主题。
- 最终回答需要区分“指南建议”和“个体化诊疗建议”。
- 如果没有检索到指南，应说明资料有限，不要编造来源。
