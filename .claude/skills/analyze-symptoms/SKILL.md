---
name: analyze-symptoms
description: Analyze symptom patterns and potential disease associations. Use when user describes multiple symptoms and needs pattern analysis or differential diagnosis suggestions.
---

# Analyze Symptoms（症状模式分析）

用于分析多个症状之间的模式、涉及的身体系统和可能相关疾病。该 Skill 提供鉴别诊断思路，不提供确诊结论。

## 何时使用

- 用户描述多个症状，需要判断症状之间是否有关联。
- 需要分析症状涉及的身体系统，例如呼吸、消化、神经、心血管等。
- 需要生成可能疾病方向或鉴别诊断提示。

## 何时不要使用

- 只需要判断紧急程度时，优先使用 `assess_risk`。
- 只需要疾病科普时，使用 `search_knowledge`。
- 需要 ICD-10 编码时，使用 `disease_code`。
- 不要把该 Skill 返回的 possible diseases 当成确诊。

## 函数

`analyze_symptoms(symptoms: str)`

## 参数

- `symptoms`：必填，字符串。用户的症状组合描述。建议包含主要症状、伴随症状、持续时间、诱因或加重缓解因素。多个症状可以用逗号分隔，例如“头痛, 发热, 咳嗽, 乏力”。

## 返回

返回字典，常见字段包括：

- `answer`：格式化后的症状模式分析。
- `patterns`：识别出的症状模式或涉及系统。
- `possible_diseases`：可能相关的疾病方向。
- `kb_insights`：可选，知识库补充信息。

## 使用建议

- 适合在症状较多或跨系统时调用。
- 若同时存在高危症状，应先或同时进行风险评估，并在最终回答中优先处理安全风险。
- 最终回答应使用“可能”“需要进一步检查”等措辞，避免明确诊断。
