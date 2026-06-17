"""
Agent循环引擎
实现 LLM 驱动的 Skill 调用循环
支持短期记忆集成
支持约束验证（Harness Engineering）
"""
import uuid
import json
from typing import Dict, Any, List, Optional
from loguru import logger

from .state_manager import StateManager, TaskStatus
from .llm_client import LLMResponse

# Harness Engineering: 约束验证和自动修复
try:
    from constraints import ConstraintValidator
    from validation import AutoFixer
    CONSTRAINTS_ENABLED = True
except ImportError:
    logger.warning("Constraints module not found, running without constraint validation")
    CONSTRAINTS_ENABLED = False


class AgentLoop:
    """
    Agent循环引擎
    LLM 自主决策 Skill 调用，循环直到任务完成

    功能：
    - 支持短期记忆（ShortTermMemory）
    - 自动记录每轮的 user/assistant 消息
    """

    def __init__(self, max_iterations: int = 10, short_term_memory: Optional[Any] = None, max_tool_calls: int = 2):
        """
        初始化Agent循环引擎

        Args:
            max_iterations: 最大迭代次数（防止无限循环）
            short_term_memory: 短期记忆管理器（可选）
            max_tool_calls: 最大 Skill 调用次数（硬性限制，默认2次）
        """
        self.max_iterations = max_iterations
        self.max_tool_calls = max_tool_calls
        self.state_manager = StateManager()
        self.short_term_memory = short_term_memory
        self.tool_call_count = 0

        # Harness Engineering: 约束验证器和自动修复器
        self.validator = ConstraintValidator() if CONSTRAINTS_ENABLED else None
        self.auto_fixer = AutoFixer() if CONSTRAINTS_ENABLED else None
        if CONSTRAINTS_ENABLED:
            logger.debug("✅ Constraint validation enabled")

    async def run(self, agent, input_data: Dict[str, Any], session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        执行Agent循环

        Args:
            agent: Agent实例
            input_data: 输入数据

        Returns:
            最终结果
        """
        task_id = str(uuid.uuid4())
        state = self.state_manager.create_state(
            task_id=task_id,
            agent_id=agent.agent_id,
            input_data=input_data,
            max_iterations=self.max_iterations
        )

        # 重置计数
        self.tool_call_count = 0

        logger.info(f"Starting Agent Loop for {agent.agent_id}, task_id={task_id}")

        try:
            state.status = TaskStatus.IN_PROGRESS

            # 初始化消息历史（system_prompt + 历史对话 + 用户问题）
            messages = self._initialize_messages(agent, input_data, session_id)

            # 记录用户消息到短期记忆
            if self.short_term_memory and session_id:
                user_message = messages[-1]["content"] if messages else str(input_data)
                self.short_term_memory.add_message(
                    session_id=session_id,
                    role="user",
                    content=user_message
                )
                logger.debug(f"Recorded user message to short-term memory (session={session_id})")

            # 获取 Agent 的 Skills (OpenAI format)
            tools_openai_format = agent.get_tools_for_llm()

            logger.debug(f"Agent has {len(tools_openai_format) if tools_openai_format else 0} skills available")

            # 主循环：LLM → Skill Calls → Results → LLM
            while state.should_continue():
                state.iteration += 1
                logger.debug(f"=== Iteration {state.iteration}/{state.max_iterations} ===")

                try:
                    # 调用 LLM（渐进式工具披露）
                    llm_response: LLMResponse = await self._call_llm_with_progressive_tools(
                        agent=agent,
                        messages=messages,
                        tools_openai_format=tools_openai_format,
                        temperature=agent.config.get('temperature', 0.7)
                    )

                    # 记录中间结果
                    state.add_intermediate_result({
                        'iteration': state.iteration,
                        'llm_response': {
                            'content': llm_response.content,
                            'tool_calls': [
                                {'name': tc.name, 'arguments': tc.arguments}
                                for tc in llm_response.tool_calls
                            ],
                            'finish_reason': llm_response.finish_reason
                        }
                    })

                    # 情况1: LLM 返回 tool_calls，执行 Skills
                    if llm_response.has_tool_calls():
                        # 硬性限制：检查是否已达到最大调用次数
                        if self.tool_call_count >= self.max_tool_calls:
                            logger.warning(f"⚠️ 已达到最大 Skill 调用次数限制 ({self.max_tool_calls})，强制生成最终答案")
                            # 强制要求 LLM 提供最终答案
                            messages.append({
                                'role': 'user',
                                'content': f'已完成 {self.max_tool_calls} 次信息检索。请基于已获取的信息提供最终答复。'
                            })
                            continue

                        logger.info(f"LLM requested {len(llm_response.tool_calls)} tool calls (当前已调用 {self.tool_call_count}/{self.max_tool_calls})")

                        # 添加 assistant 消息（包含 tool_calls）
                        messages.append(self._create_assistant_message_with_tools(llm_response))

                        # 记录 assistant 消息到短期记忆
                        if self.short_term_memory and session_id:
                            tool_names = [tc.name for tc in llm_response.tool_calls]
                            self.short_term_memory.add_message(
                                session_id=session_id,
                                role="assistant",
                                content=f"调用工具：{', '.join(tool_names)}"
                            )

                        # 执行每个 Skill 调用
                        for tool_call in llm_response.tool_calls:
                            # 增加计数
                            self.tool_call_count += 1
                            logger.debug(f"Executing: {tool_call.name}({tool_call.arguments}) - 第 {self.tool_call_count} 次调用")

                            # Harness Engineering: 验证调用
                            if self.validator:
                                validation_result = self.validator.validate_tool_call(
                                    agent.agent_id,
                                    tool_call.name
                                )
                                if not validation_result.get("valid"):
                                    logger.warning(
                                        f"⚠️ 约束警告: {validation_result.get('reason')}"
                                    )

                            # 执行 Skill
                            tool_result = await agent.execute_tool(
                                tool_name=tool_call.name,
                                arguments=tool_call.arguments
                            )

                            # 添加结果消息
                            messages.append(
                                agent.llm_client.create_tool_message(
                                    tool_call_id=tool_call.id,
                                    tool_name=tool_call.name,
                                    result=tool_result
                                )
                            )

                            # 记录结果到短期记忆
                            if self.short_term_memory and session_id:
                                result_summary = str(tool_result)[:200]
                                self.short_term_memory.add_message(
                                    session_id=session_id,
                                    role="tool",
                                    content=f"{tool_call.name}: {result_summary}"
                                )

                        # 继续下一轮循环
                        continue

                    # 情况2: LLM 返回文本响应，任务完成
                    else:
                        logger.info(f"LLM provided final response (no tool calls)")

                        # Harness Engineering: 验证和修复输出
                        final_answer = llm_response.content

                        if self.validator and final_answer:
                            validation_result = self.validator.validate_output(
                                agent.agent_id,
                                final_answer
                            )

                            if not validation_result.get("valid"):
                                logger.warning(
                                    f"⚠️ 输出约束违规: {validation_result.get('violations')}"
                                )

                                # 自动修复
                                if self.auto_fixer and validation_result.get("auto_fixable"):
                                    fixed_answer = self.auto_fixer.fix_output(
                                        final_answer,
                                        validation_result.get("auto_fixable", [])
                                    )
                                    if fixed_answer != final_answer:
                                        logger.info("🔧 输出已自动修复")
                                        final_answer = fixed_answer

                        # 记录最终回答到短期记忆
                        if self.short_term_memory and session_id:
                            self.short_term_memory.add_message(
                                session_id=session_id,
                                role="assistant",
                                content=final_answer or "(empty response)"
                            )
                            logger.debug(f"Recorded final answer to short-term memory (session={session_id})")

                        result = {
                            'answer': final_answer,
                            'iterations': state.iteration,
                            'agent_id': agent.agent_id
                        }

                        # 让 Agent 进行结果后处理（如提取建议等）
                        if hasattr(agent, 'post_process_result'):
                            result = await agent.post_process_result(result, final_answer)

                        state.mark_completed(result)
                        break

                except Exception as e:
                    logger.error(f"Error in iteration {state.iteration}: {e}")
                    if state.iteration >= state.max_iterations:
                        state.mark_failed(str(e))
                        break
                    # 否则继续尝试

            # 如果达到最大迭代次数但没有完成
            if not state.is_completed():
                logger.warning(f"Max iterations reached without completion")

                # 强制调用 LLM 生成最终总结
                try:
                    logger.info("Forcing LLM to provide final answer")

                    # 添加强制总结的提示
                    messages.append({
                        'role': 'user',
                        'content': '请基于以上信息，提供最终的答复。'
                    })

                    # 调用 LLM（禁用 function calling）
                    final_response = await agent.llm_client.chat_with_tools(
                        messages=messages,
                        tools=None,
                        temperature=0.7
                    )

                    result = {
                        'answer': final_response.content or '抱歉，未能完成任务',
                        'iterations': state.iteration,
                        'warning': 'max_iterations_reached'
                    }

                    # 记录最终回答到短期记忆
                    if self.short_term_memory and session_id:
                        self.short_term_memory.add_message(
                            session_id=session_id,
                            role="assistant",
                            content=result['answer']
                        )

                    state.mark_completed(result)
                    logger.info("Generated fallback answer after max iterations")

                except Exception as e:
                    logger.error(f"Failed to generate fallback answer: {e}")
                    # 降级到简单提取
                    result = {
                        'answer': '抱歉，系统在处理您的问题时遇到了问题。建议您简化问题或稍后重试。',
                        'iterations': state.iteration,
                        'warning': 'max_iterations_reached',
                        'error': str(e)
                    }
                    state.mark_completed(result)

            logger.info(f"Agent Loop finished: status={state.status.value}, iterations={state.iteration}")
            return state.final_result or {}

        except Exception as e:
            logger.error(f"Agent Loop failed: {e}")
            state.mark_failed(str(e))
            raise

    async def _call_llm_with_progressive_tools(
        self,
        agent,
        messages: List[Dict[str, Any]],
        tools_openai_format: List[Dict[str, Any]],
        temperature: float
    ) -> LLMResponse:
        """
        渐进式工具披露：
        1. 先只暴露 skill name + description，让 LLM 选择工具；
        2. 再只披露被选中 skill 的 SKILL.md 正文和完整 schema，让 LLM 生成参数；
        3. 任一阶段失败时回退到旧的完整 tools 调用逻辑。
        """
        if not tools_openai_format:
            return await agent.llm_client.chat_with_tools(
                messages=messages,
                tools=tools_openai_format,
                tool_choice="auto",
                temperature=temperature
            )

        try:
            skill_catalog = agent.skill_registry.to_tool_selection_format()
            if not skill_catalog:
                return await self._call_llm_with_full_tools(
                    agent, messages, tools_openai_format, temperature
                )

            # here - start
            selection_messages = messages + [
                self._create_skill_selection_message(skill_catalog)
            ]
            # 选择
            selection_text = await agent.llm_client.chat(
                messages=selection_messages,
                temperature=temperature,
                max_tokens=512
            )
            # 解析llm选择的skills
            selection = self._parse_skill_selection(selection_text)

            if not selection:
                logger.debug("Progressive tool selection returned invalid JSON; fallback to full tools")
                return await self._call_llm_with_full_tools(
                    agent, messages, tools_openai_format, temperature
                )

            selected_skill_name = str(selection.get("skill_name", "")).strip()
            selection_reason = selection.get("reason", "no reason")

            # 如果模型认为这次不需要调用工具，直接回答
            if selected_skill_name == "none":
                logger.info(
                    f"Progressive tool selection chose no tool ({selection_reason})"
                )
                return await agent.llm_client.chat_with_tools(
                    messages=messages,
                    tools=None,
                    temperature=temperature
                )

            # 验证skills是否真的存在于注册表中
            selected_skill = agent.skill_registry.get(selected_skill_name)
            if not selected_skill:
                logger.debug(
                    f"Progressive tool selection chose unknown skill: {selected_skill_name}; fallback to full tools"
                )
                return await self._call_llm_with_full_tools(
                    agent, messages, tools_openai_format, temperature
                )

            # find schema for the selected skill
            selected_tool_schema = next(
                (tool for tool in tools_openai_format
                 if tool.get("function", {}).get("name") == selected_skill_name),
                None
            )
            if not selected_tool_schema:
                logger.debug(
                    f"Progressive tool selection could not find schema for {selected_skill_name}; fallback to full tools"
                )
                return await self._call_llm_with_full_tools(
                    agent, messages, tools_openai_format, temperature
                )

            logger.info(
                f"Progressive tool selected: {selected_skill_name} "
                f"({selection_reason})"
            )

            # 给出完整的skills正文说明，让模型生成参数
            argument_messages = messages + [
                self._create_skill_disclosure_message(selected_skill_name, selected_skill)
            ]
            argument_response = await agent.llm_client.chat_with_tools(
                messages=argument_messages,
                tools=[selected_tool_schema],
                tool_choice="required",
                temperature=temperature
            )

            if not argument_response.has_tool_calls():
                logger.debug(
                    f"Progressive tool argument generation produced no tool call for {selected_skill_name}; "
                    "fallback to full tools"
                )
                return await self._call_llm_with_full_tools(
                    agent, messages, tools_openai_format, temperature
                )

            # 验证返回的 tool_calls 是否真的调用了被选中的工具
            valid_tool_calls = [
                tc for tc in argument_response.tool_calls
                if tc.name == selected_skill_name
            ]
            if not valid_tool_calls:
                logger.debug(
                    f"Progressive tool argument generation called a different tool; fallback to full tools"
                )
                return await self._call_llm_with_full_tools(
                    agent, messages, tools_openai_format, temperature
                )

            argument_response.tool_calls = valid_tool_calls
            return argument_response

        except Exception as e:
            logger.debug(f"Progressive tool disclosure failed, fallback to full tools: {e}")
            return await self._call_llm_with_full_tools(
                agent, messages, tools_openai_format, temperature
            )

    def _create_skill_selection_message(self, skill_catalog: List[Dict[str, str]]) -> Dict[str, str]:
        """构造第一阶段 Skill catalog 普通消息。"""
        return {
            "role": "user",
            "content": (
                "你需要根据当前用户问题判断是否需要使用一个 Skill。\n"
                "第一阶段只允许阅读下面的 Skill catalog，不要生成工具参数。\n\n"
                "可选 Skills(JSON)：\n"
                f"{json.dumps(skill_catalog, ensure_ascii=False, indent=2)}\n\n"
                "请只返回 JSON 对象，不要使用 Markdown 代码块，不要添加额外解释：\n"
                "{\n"
                "  \"skill_name\": \"某个 Skill 名称，或 none\",\n"
                "  \"reason\": \"选择该 Skill 的简短理由\"\n"
                "}"
            )
        }

    def _parse_skill_selection(self, selection_text: str) -> Optional[Dict[str, Any]]:
        """解析第一阶段 Skill 选择 JSON，兼容代码块输出。"""
        text = (selection_text or "").strip()
        if not text:
            return None

        candidates = [text]
        if "```" in text:
            for part in text.split("```"):
                candidate = part.strip()
                if candidate.startswith("json"):
                    candidate = candidate[4:].strip()
                if candidate:
                    candidates.append(candidate)

        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            candidates.append(text[start:end + 1])

        for candidate in candidates:
            try:
                parsed = json.loads(candidate)
            except json.JSONDecodeError:
                continue

            if isinstance(parsed, dict):
                return parsed

        return None

    async def _call_llm_with_full_tools(
        self,
        agent,
        messages: List[Dict[str, Any]],
        tools_openai_format: List[Dict[str, Any]],
        temperature: float
    ) -> LLMResponse:
        """旧逻辑 fallback：一次性把完整 tools schema 传给 LLM。"""
        return await agent.llm_client.chat_with_tools(
            messages=messages,
            tools=tools_openai_format,
            tool_choice="auto",
            temperature=temperature
        )

    def _create_skill_disclosure_message(self, skill_name: str, skill: Dict[str, Any]) -> Dict[str, Any]:
        """构造第二阶段只披露被选中 Skill 正文的消息。"""
        body = skill.get("body") or "（该 Skill 没有提供额外正文说明。）"
        return {
            "role": "user",
            "content": (
                f"你已经选择使用 Skill：{skill_name}。\n\n"
                "下面是该 Skill 的完整 SKILL.md 正文说明。"
                "请只根据当前用户问题和这份说明，为该 Skill 生成准确的函数调用参数；"
                "不要改用其他工具。\n\n"
                f"{body}"
            )
        }

    def _initialize_messages(self, agent, input_data: Dict[str, Any], session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """初始化消息列表，包含历史对话上下文"""
        messages = []

        # 系统提示词
        system_prompt = agent.get_system_prompt()
        if system_prompt:
            messages.append({
                'role': 'system',
                'content': system_prompt
            })

        # 加载历史对话（短期记忆）
        if self.short_term_memory and session_id:
            history = self.short_term_memory.get_history(session_id, limit=5)  # 最近5轮对话
            if history:
                logger.info(f"Loaded {len(history)} historical messages from short-term memory")
                messages.extend(history)

        # 用户输入
        user_message = agent.format_user_input(input_data)
        messages.append({
            'role': 'user',
            'content': user_message
        })

        return messages

    def _create_assistant_message_with_tools(self, llm_response: LLMResponse) -> Dict[str, Any]:
        """创建包含 tool_calls 的 assistant 消息"""
        message = {
            'role': 'assistant',
            'content': llm_response.content or None
        }

        # 添加 tool_calls（OpenAI 格式）
        if llm_response.tool_calls:
            message['tool_calls'] = [
                {
                    'id': tc.id,
                    'type': 'function',
                    'function': {
                        'name': tc.name,
                        'arguments': json.dumps(tc.arguments, ensure_ascii=False)
                    }
                }
                for tc in llm_response.tool_calls
            ]

        return message
