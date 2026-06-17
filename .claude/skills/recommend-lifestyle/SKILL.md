---
name: recommend-lifestyle
description: Provide lifestyle and medication guidance based on disease or symptoms. Use when user asks about diet, exercise, sleep advice, or basic medication guidance for specific conditions.
---

# Recommend Lifestyle（生活方式建议）

用于根据疾病名称、症状或健康问题检索生活方式建议，覆盖饮食、运动、睡眠、日常管理和基础用药注意事项。该 Skill 提供的是通用健康管理建议，不能替代医生的个体化处方。

## 何时使用

- 用户询问饮食、运动、睡眠、生活习惯、日常护理或慢病管理建议。
- 用户提到明确疾病或症状，并希望知道“平时怎么注意”。
- 需要从知识库中检索生活方式相关内容。

## 何时不要使用

- 用户存在胸痛、呼吸困难、昏厥等高危症状时，应先使用 `assess_risk` 或建议及时就医。
- 用户需要疾病编码时，使用 `disease_code`。
- 用户需要临床诊疗标准、指南证据时，使用 `clinical_guideline`。
- 不要把该 Skill 的结果当成具体药物处方或确诊依据。

## 函数

`recommend_lifestyle(diagnosis: str)`

## 参数

- `diagnosis`：必填，字符串。疾病名称、症状名称或健康问题。建议使用较标准、简洁的表达，例如“高血压”“2型糖尿病”“咳嗽”“失眠”。如果用户只是描述症状，可以提炼为最核心的问题再传入。

## 返回

返回字典，常见字段包括：

- `answer`：格式化后的生活方式建议。
- `diagnosis`：本次检索使用的疾病或症状名称。
- `categories`：建议类别，例如饮食、运动、生活方式、用药注意。
- `source`：结果来源说明。

## 使用建议

- 优先传入单个核心疾病或症状，避免把整段长病史直接作为 `diagnosis`。
- 若用户需要个体化用药剂量、停药或换药建议，应提醒咨询医生，不要自行给出具体处方。
- 最终回答应结合用户背景说明“适用范围”和“需要就医的情况”。
