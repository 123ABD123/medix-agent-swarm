---
name: search-similar-cases
description: Search similar historical cases from long-term memory (Mem0). Use when user asks "有类似的案例吗", "之前有人问过", "相关病例", or when context from past sessions would be helpful.
---

# Search Similar Cases（搜索相似历史案例）

用于从长期记忆 Mem0 中搜索与当前问题相似的历史会话或案例。该 Skill 适合参考过往类似问题，不用于检索当前 session 的短期对话。

## 何时使用

- 用户询问是否有类似案例、历史问题或相关病例。
- 当前问题可能受过去会话经验启发，需要跨会话参考。
- 需要从长期记忆中找相似咨询内容。

## 何时不要使用

- 用户问的是当前会话刚才说过什么，应使用 `search_history`。
- 需要医学知识、指南或最新证据时，使用对应知识检索或研究 Skill。
- 长期记忆未启用或不可用时，不应依赖该结果。

## 函数

`search_similar_cases(query: str, max_results: int = 3)`

## 参数

- `query`：必填，字符串。用于相似案例检索的当前问题或关键词。应包含核心疾病、症状、场景或用户关注点。
- `max_results`：可选，数字。最多返回相似案例数量，默认 `3`。一般无需修改。

## 返回

返回字典，常见字段包括：

- `answer`：格式化后的相似历史案例。
- `total_found`：找到的案例数量。
- `query`：原始查询内容。

## 使用建议

- 相似案例只能作为参考，不代表当前用户情况相同。
- 最终回答应避免泄露隐私信息，必要时只概括相似点和可借鉴经验。
- 如果没有结果或长期记忆未启用，应明确说明。
