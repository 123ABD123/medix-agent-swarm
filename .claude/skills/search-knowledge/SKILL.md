---
name: search-knowledge
description: Search medical knowledge base. Use when user asks about medical information, disease details, or general health knowledge. Fast semantic search powered by Milvus vector database.
---

# Search Medical Knowledge（搜索医学知识库）

用于从本地医学知识库中快速检索疾病、症状、治疗、健康科普等通用医学信息。该 Skill 适合做单步知识查询，不负责复杂推理、最新文献研究或个体化诊断。

## 何时使用

- 用户询问疾病、症状、检查、治疗原则、健康知识等通用医学信息。
- 需要从 Milvus 医学知识库中快速获取相关资料。
- 当前任务是明确的单点查询，例如“高血压有哪些症状”“糖尿病是什么”。

## 何时不要使用

- 需要风险分级或紧急程度判断时，优先使用 `assess_risk`。
- 需要症状组合分析或鉴别诊断思路时，优先使用 `analyze_symptoms`。
- 需要权威指南或专家共识时，优先使用 `clinical_guideline`。
- 需要最新研究、网络搜索或多源证据综合时，优先使用 `deep_research`。

## 函数

`search_knowledge(query: str, max_results: int = 5)`

## 参数

- `query`：必填，字符串。用于检索的医学问题或关键词。应尽量具体，例如“高血压 治疗原则”“糖尿病 常见症状”。
- `max_results`：可选，数字。最多返回的检索结果数量，默认 `5`。一般无需修改；需要更广泛资料时可适当增加。

## 返回

返回字典，常见字段包括：

- `answer`：格式化后的知识库检索结果。
- `total_found`：检索到的结果数量。
- `query`：原始查询内容。

## 使用建议

- 查询词应聚焦一个主题，避免一次塞入多个无关问题。
- 工具结果是知识库材料，不等同于最终医疗建议；回答时需要结合用户问题进行解释。
- 若未检索到结果，可以换用更标准的疾病名、症状名或更具体的关键词。
