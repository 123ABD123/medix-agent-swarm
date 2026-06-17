---
name: assess-risk
description: Assess symptom risk level (low/medium/high/emergency). Use when user describes symptoms and needs risk evaluation to determine urgency of medical attention.
---

# Assess Risk（症状风险评估）

用于根据用户描述的症状评估风险等级和就医紧急程度。该 Skill 适合做分诊和安全提醒，不用于确诊疾病。

## 何时使用

- 用户描述身体症状，需要判断是否紧急、是否需要就医。
- 用户询问“严不严重”“要不要去医院”“需不需要急诊”。
- 出现胸痛、呼吸困难、意识模糊、严重出血、剧烈头痛、持续呕吐、高热不退、突然晕厥等警示症状。

## 何时不要使用

- 用户只是询问疾病科普且没有当前症状时，使用 `search_knowledge`。
- 需要症状模式和可能疾病关联时，使用 `analyze_symptoms`。
- 需要指南或治疗标准时，使用 `clinical_guideline`。
- 不要把风险等级当作诊断结论。

## 函数

`assess_risk(symptoms: str)`

## 参数

- `symptoms`：必填，字符串。用户的症状描述。建议包含症状名称、持续时间、严重程度、伴随症状、年龄或重要病史。多个症状可以用中文逗号或英文逗号分隔，例如“胸痛, 呼吸困难, 持续30分钟”。

## 返回

返回字典，常见字段包括：

- `answer`：格式化后的风险评估结果。
- `risk_level`：风险等级，通常为 `low`、`medium`、`high` 或 `emergency`。
- `recommendation`：就医或观察建议。
- `kb_advice`：可选，来自知识库的补充建议。

## 使用建议

- 如果症状信息不足，仍可根据已有信息初步评估，但最终回答应提示补充关键信息。
- 对高风险结果，最终回答应明确建议及时就医或拨打急救电话。
- 不要输出“确诊为某病”，只说明风险和下一步建议。
