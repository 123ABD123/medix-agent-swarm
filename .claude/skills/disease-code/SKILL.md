---
name: disease-code
description: Search for ICD-10 disease codes and classifications. Use when user asks about disease coding, classification, or needs ICD-10 codes for medical records.
---

# Disease Code（疾病编码）

用于查询疾病的 ICD-10 编码和疾病分类信息。该 Skill 适合编码、分类、病历记录辅助场景，不用于诊断或治疗建议。

## 何时使用

- 用户明确询问 ICD-10 编码、疾病编码或疾病分类。
- 需要为病历、医保、统计或标准化记录查询疾病分类信息。
- 用户给出了相对明确的疾病名称。

## 何时不要使用

- 用户只是描述症状但没有明确疾病名称时，不应直接编码；可先使用 `analyze_symptoms` 或建议就医确认诊断。
- 用户需要治疗、用药、生活方式建议时，使用对应医学建议类 Skill。
- 不要根据用户症状自行确诊后再编码。

## 函数

`disease_code(disease_name: str)`

## 参数

- `disease_name`：必填，字符串。标准或接近标准的疾病名称，例如“高血压”“2型糖尿病”“急性支气管炎”。避免传入模糊症状，如“头痛”“不舒服”。

## 返回

返回字典，常见字段包括：

- `answer`：格式化后的疾病编码信息。
- `icd10_code`：ICD-10 编码，未找到时可能为空。
- `category`：疾病分类，未找到时可能为空。
- `source`：结果来源说明。

## 使用建议

- 如果用户提供的是俗称，尽量转换为更标准的疾病名称后再查询。
- 如果未找到编码，最终回答应说明可能需要更标准诊断名称或医生确认。
- 编码结果仅用于信息查询，不代表诊断成立。
