"""
统一的 Skills 注册（自动发现）
所有 Worker Agents 共享
"""
from core.skill_loader import discover_skills
from core.skill_registry import SkillParameter
from pathlib import Path
from loguru import logger
import inspect
import re


class SkillRegistryMixin:
    """
    统一注册所有 Skills（自动发现模式）

    所有 Worker Agents (ConsultationAgent, DiagnosticAgent, ResearchAgent)
    都继承这个 Mixin，避免重复代码
    """

    def register_all_skills(self):
        """
        自动扫描并注册所有 Skills

        Skills 会从 .claude/skills/ 目录自动发现，
        无需手动维护列表
        """
        project_root = Path(__file__).parent.parent
        discovered = discover_skills(project_root)

        # 自动注册所有发现的 skills
        for skill_info in discovered:
            function_name = skill_info["function_name"]
            metadata = skill_info["metadata"]
            func = skill_info["function"]

            # 从 metadata 获取描述
            description = metadata.get("description", f"Skill: {skill_info['name']}")

            # 优先从 SKILL.md 正文解析参数；解析失败时回退到函数签名推断
            parameters = self._parse_skill_parameters_from_body(skill_info)
            if not parameters:
                parameters = self._infer_skill_parameters(skill_info)

            # 注册到 SkillRegistry
            self.skill_registry.register(
                name=function_name,
                function=func,
                description=description,
                parameters=parameters,
                body=skill_info.get("body", "")
            )
            logger.info(f"✅ Registered skill: {function_name}")

        logger.info(f"Total {len(discovered)} skills registered")

    def _parse_skill_parameters_from_body(self, skill_info: dict) -> list:
        """
        从 SKILL.md 正文的 “## 参数” 段落解析参数。

        返回值保持为 List[SkillParameter]，确保不影响 SkillRegistry 后续逻辑。
        解析失败或参数名与函数签名不一致时返回空列表，由调用方回退到函数签名推断。
        """
        body = skill_info.get("body") or ""
        if not body:
            return []

        parameter_section = self._extract_markdown_section(body, "参数")
        if not parameter_section:
            return []

        func = skill_info["function"]
        sig = inspect.signature(func)
        valid_param_names = {
            name for name in sig.parameters
            if name not in ["self", "args", "kwargs"]
        }

        parameters = []
        for line in parameter_section.splitlines():
            parsed = self._parse_parameter_line(line)
            if not parsed:
                continue

            param_name, param_type, description, required = parsed
            if param_name not in valid_param_names:
                logger.warning(
                    f"Skipping parameter '{param_name}' in {skill_info['name']}: "
                    "not found in function signature"
                )
                continue

            parameters.append(SkillParameter(
                param_name,
                param_type,
                description,
                required
            ))

        missing_required = []
        for param_name, param in sig.parameters.items():
            if param_name in ["self", "args", "kwargs"]:
                continue
            if param.default == inspect.Parameter.empty and param_name not in [p.name for p in parameters]:
                missing_required.append(param_name)

        if missing_required:
            logger.warning(
                f"Parsed parameters for {skill_info['name']} missing required "
                f"function parameters: {missing_required}; fallback to signature inference"
            )
            return []

        return parameters

    def _extract_markdown_section(self, body: str, heading: str) -> str:
        """提取指定二级标题下的正文内容。"""
        pattern = rf"^##\s+{re.escape(heading)}\s*$"
        match = re.search(pattern, body, flags=re.MULTILINE)
        if not match:
            return ""

        start = match.end()
        next_heading = re.search(r"^##\s+", body[start:], flags=re.MULTILINE)
        end = start + next_heading.start() if next_heading else len(body)
        return body[start:end].strip()

    def _parse_parameter_line(self, line: str):
        """
        解析形如：
        - `query`：必填，字符串。用于检索的医学问题或关键词。
        """
        line = line.strip()
        if not line.startswith("-"):
            return None

        match = re.match(r"^-\s*`(?P<name>[^`]+)`\s*[：:]\s*(?P<details>.+)$", line)
        if not match:
            return None

        param_name = match.group("name").strip()
        details = match.group("details").strip()
        required = "必填" in details and "可选" not in details
        param_type = self._map_parameter_type(details)
        description = self._clean_parameter_description(details)

        return param_name, param_type, description, required

    def _map_parameter_type(self, details: str) -> str:
        """将 SKILL.md 正文开头声明的中文类型映射为 OpenAI tool schema 类型。"""
        normalized = re.sub(r"^(必填|可选)[，,。\s]*", "", details).strip()
        type_token = re.split(r"[，,。\s]", normalized, maxsplit=1)[0].lower()

        type_map = {
            "布尔": "boolean",
            "布尔值": "boolean",
            "boolean": "boolean",
            "整数": "integer",
            "integer": "integer",
            "数字": "number",
            "number": "number",
            "数组": "array",
            "列表": "array",
            "array": "array",
            "对象": "object",
            "object": "object",
            "字符串": "string",
            "string": "string",
        }
        return type_map.get(type_token, "string")

    def _clean_parameter_description(self, details: str) -> str:
        """去掉必填/可选/类型前缀，保留给 LLM 使用的参数语义说明。"""
        description = re.sub(
            r"^(必填|可选)[，,。\s]*",
            "",
            details
        )
        description = re.sub(
            r"^(字符串|数字|整数|布尔值|布尔|对象|数组|列表|string|number|integer|boolean|object|array)[，,。\s]*",
            "",
            description,
            flags=re.IGNORECASE
        )
        return description.strip() or details.strip()

    def _infer_skill_parameters(self, skill_info: dict) -> list:
        """
        从 skill 信息推断参数

        Args:
            skill_info: skill 信息字典

        Returns:
            [SkillParameter(...), ...]
        """
        func = skill_info["function"]

        # 获取函数签名
        sig = inspect.signature(func)
        parameters = []

        for param_name, param in sig.parameters.items():
            # 跳过 self 和特殊参数
            if param_name in ["self", "args", "kwargs"]:
                continue

            # 判断是否必需
            required = param.default == inspect.Parameter.empty

            # 推断类型（简单规则）
            param_type = "string"
            if "count" in param_name or "limit" in param_name or "max" in param_name or "iterations" in param_name:
                param_type = "number"

            # 生成描述
            param_desc = param_name.replace('_', ' ').title()

            parameters.append(SkillParameter(
                param_name,
                param_type,
                param_desc,
                required
            ))

        return parameters
