---
name: search-history
description: Search current session conversation history (short-term memory). Use when user asks "我之前问过什么", "历史对话", "上次说了什么", or needs context from earlier in the same conversation.
---

# Search Conversation History（搜索当前会话历史）

用于检索当前 session 内的短期对话历史，帮助回答“刚才说过什么”“继续上次话题”等上下文依赖问题。该 Skill 只查询当前会话，不跨会话搜索。

## 何时使用

- 用户询问当前会话中之前说过什么、问过什么或系统回答过什么。
- 用户使用“继续刚才”“上次那个问题”“你刚才说的”等依赖当前上下文的表达。
- Agent 需要回顾当前 session 的近期对话以保持连续性。

## 何时不要使用

- 需要跨会话、历史案例或长期记忆时，使用 `search_similar_cases`。
- 当前问题本身已经包含足够上下文时，不必调用。
- 不要用它检索医学知识库内容。

## 函数

`search_history(session_id: str, limit: int = 10)`

## 参数

- `session_id`：必填，字符串。当前会话 ID。通常应从输入上下文中取得，不要编造。
- `limit`：可选，数字。最多返回多少轮对话，默认 `10`。函数内部会按 user+assistant 消息扩展检索数量。

## 返回

返回字典，常见字段包括：

- `answer`：格式化后的当前会话历史。
- `total_messages`：返回的消息数量。
- `session_id`：本次查询的会话 ID。

## 使用建议

- 如果没有 `session_id`，通常不应调用该 Skill。
- 返回内容可能包含较长回答，最终回答时应提炼关键信息，而不是完整复述。
- 仅用于当前会话上下文，不代表长期病例库。
