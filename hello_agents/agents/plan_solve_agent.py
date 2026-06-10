"""Plan and Solve Agent实现 - 分解规划与逐步执行的智能体"""

import ast
import re
from typing import Optional, List, Dict
from ..core.agent import Agent
from ..core.llm import HelloAgentsLLM
from ..core.config import Config
from ..core.message import Message
from ..tools.registry import ToolRegistry

# 默认规划器提示词模板
DEFAULT_PLANNER_PROMPT = """
你是一个顶级的AI规划专家。你的任务是将用户提出的复杂问题分解成一个由多个简单步骤组成的行动计划。
请确保计划中的每个步骤都是一个独立的、可执行的子任务，并且严格按照逻辑顺序排列。
你的输出必须是一个Python列表，其中每个元素都是一个描述子任务的字符串。

问题: {question}

请严格按照以下格式输出你的计划:
```python
["步骤1", "步骤2", "步骤3", ...]
```
"""

# 工具调用格式说明（注入到执行器提示词）
TOOL_USAGE_SECTION = """
## 可用工具
{tools_description}

## 工具调用格式
需要使用工具时，请使用以下格式：
`[TOOL_CALL:{{tool_name}}:{{parameters}}]`
例如：`[TOOL_CALL:calculator:2+3*4]` 或 `[TOOL_CALL:search:Python最新版本]`
工具结果会自动插入，你可基于结果继续作答。
"""

# 默认执行器提示词模板
DEFAULT_EXECUTOR_PROMPT = """
你是一位顶级的AI执行专家。你的任务是严格按照给定的计划，一步步地解决问题。
你将收到原始问题、完整的计划、以及到目前为止已经完成的步骤和结果。
请你专注于解决"当前步骤"，并仅输出该步骤的最终答案，不要输出任何额外的解释或对话。

# 原始问题:
{question}

# 完整计划:
{plan}

# 历史步骤与结果:
{history}

# 当前步骤:
{current_step}

请仅输出针对"当前步骤"的回答:
"""


class Planner:
    """规划器 - 负责将复杂问题分解为简单步骤"""

    def __init__(
        self, llm_client: HelloAgentsLLM, prompt_template: Optional[str] = None
    ):
        self.llm_client = llm_client
        self.prompt_template = (
            prompt_template if prompt_template else DEFAULT_PLANNER_PROMPT
        )

    def plan(self, question: str, **kwargs) -> List[str]:
        """
        生成执行计划

        Args:
            question: 要解决的问题
            **kwargs: LLM调用参数

        Returns:
            步骤列表
        """
        messages = [
            {"role": "user", "content": self.prompt_template.format(question=question)}
        ]
        print("--- 正在生成计划 ---")
        response_text = self.llm_client.think(messages, **kwargs) or ""
        print(f"✅ 计划已生成:\n{response_text}")
        return self._parse_output(response_text)

    def _parse_output(self, response: str) -> List[str]:
        try:
            # 提取Python代码块中的列表
            # plan_str = response_text.split("```python")[1].split("```")[0].strip()
            # plan = ast.literal_eval(plan_str)
            plan = ast.literal_eval(response)
            return plan if isinstance(plan, list) else []
        except (ValueError, SyntaxError, IndexError) as e:
            print(f"❌ 解析计划时出错: {e}")
            print(f"❌ 解析计划时出错: {response}")
            return []
        except Exception as e:
            print(f"❌ 解析计划时发生未知错误: {e}")
            return []


class Executor:
    """执行器 - 负责按计划逐步执行"""

    def __init__(
        self, llm_client: HelloAgentsLLM, prompt_template: Optional[str] = None, tool_registry: Optional[ToolRegistry] = None,
    ):
        self.llm_client = llm_client
        self.prompt_template = (
            prompt_template if prompt_template else DEFAULT_EXECUTOR_PROMPT
        )
        self.tool_registry = tool_registry

    def execute(self, question: str, plan: List[str], **kwargs) -> str:
        """
        按计划执行任务

        Args:
            question: 原始问题
            plan: 执行计划
            **kwargs: LLM调用参数

        Returns:
            最终答案
        """
        history = []
        answer = None

        # 构建工具描述（注入到 prompt）
        tools_desc = ""
        if self.tool_registry:
            tools_desc = self.tool_registry.get_tools_description()

        for i, step in enumerate(plan):
            # 构建提示词，有工具时注入工具使用说明
            base_content = self.prompt_template.format(
                question=question,
                plan=plan,
                history="\n".join(history),
                current_step=step,
            )
            if self.tool_registry and tools_desc and tools_desc != "暂无可用工具":
                tool_section = TOOL_USAGE_SECTION.format(tools_description=tools_desc)
                content = base_content + tool_section
            else:
                content = base_content

            messages = [{"role": "user", "content": content}]
            print(f"--- 执行第 {i + 1}/{len(plan)} 步: {step} ---")
            response = self.llm_client.think(messages, **kwargs)
            print(f"原始响应: {response}")

            # 检测并执行工具调用
            if self.tool_registry:
                response = self._handle_tool_calls(response)

            history.append(f"步骤{i + 1}[{step}]: {response}")

            if i == len(plan) - 1:
                answer = response

        # plan 为空时兜底：直接让 LLM 回答
        if not plan or answer is None:
            print("⚠️ 计划为空或执行失败，直接回答")
            messages = [{"role": "user", "content": question}]
            answer = self.llm_client.think(messages, **kwargs)

        return answer

    def _handle_tool_calls(self, response: str) -> str:
        """检测响应中的工具调用并执行，将结果替换回响应"""
        pattern = r"\[TOOL_CALL:([^\]]+):([^\]]+)\]"
        matches = list(re.finditer(pattern, response))
        if not matches:
            return response

        print(f"🔧 检测到 {len(matches)} 个工具调用")
        result = response
        for match in matches:
            tool_name = match.group(1).strip()
            parameters = match.group(2).strip()
            tool_result = self.tool_registry.execute_tool(tool_name, parameters)
            print(f"  ✅ {tool_name}({parameters}) => {tool_result}")
            result = result.replace(match.group(0), f"[工具结果: {tool_result}]")
        return result


class PlanAndSolveAgent(Agent):
    def __init__(
        self,
        name: str,
        llm: HelloAgentsLLM,
        system_prompt: str | None = None,
        config: Config | None = None,
        custom_prompts: Optional[Dict[str, str]] = None,
        tool_registry: Optional[ToolRegistry] = None,
        enable_tool_calling: bool = True,
    ):
        """
        初始化PlanAndSolveAgent

        Args:
            name: Agent名称
            llm: LLM实例
            system_prompt: 系统提示词
            config: 配置对象
            custom_prompts: 自定义提示词模板 {"planner": "", "executor": ""}
        """
        super().__init__(name, llm, system_prompt, config)

        # 设置提示词模板：用户自定义优先，否则使用默认模板
        if custom_prompts:
            planner_prompt = custom_prompts.get("planner")
            executor_prompt = custom_prompts.get("executor")
        else:
            planner_prompt = None
            executor_prompt = None

        # enable_tool_calling=False 时忽略传入的 tool_registry
        effective_registry = tool_registry if enable_tool_calling else None
        self.planner = Planner(self.llm, planner_prompt)
        self.executor = Executor(self.llm, executor_prompt, effective_registry)

    def run(self, input_text: str, **kwargs) -> str:
        plan = self.planner.plan(input_text, **kwargs)
        answer = self.executor.execute(input_text, plan, **kwargs)
        return answer
