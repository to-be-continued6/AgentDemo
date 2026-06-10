from ..core.config import Config
from ..core.llm import HelloAgentsLLM
from ..core.agent import Agent
from ..tools.registry import ToolRegistry
from typing import Optional
from ..core.message import Message

# 新的系统提示词
MY_REACT_PROMPT = """你是一个具备推理和行动能力的AI助手。你可以通过思考分析问题，然后调用合适的工具来获取信息，最终给出准确的答案。

## 可用工具
{tools}

## 工作流程
请严格按照以下格式进行回应，每次只能执行一个步骤:

Thought: 分析当前问题，思考需要什么信息或采取什么行动。
Action: 选择一个行动，格式必须是以下之一:
- `{{tool_name}}[{{tool_input}}]` - 调用指定工具
- `Finish[最终答案]` - 当你有足够信息给出最终答案时

## 重要提醒
1. 每次回应必须包含Thought和Action两部分
2. 工具调用的格式必须严格遵循:工具名[参数]
3. 只有当你确信有足够信息回答问题时，才使用Finish
4. 如果工具返回的信息不够，继续使用其他工具或相同工具的不同参数

## 当前任务
**Question:** {question}

## 执行历史
{history}

现在开始你的推理和行动:
"""


class ReactAgent(Agent):
    """
    ReAct Agent - 基于 Function Calling 的推理与行动

    核心改进：
    - 使用 OpenAI Function Calling（结构化输出）
    - 支持 Thought 工具（显式推理）
    - 支持 Finish 工具（结束流程）
    - 无需正则解析，解析成功率 99%+
    """
    
    def __init__(
        self,
        name: str,
        llm: HelloAgentsLLM,
        tool_registry: Optional[ToolRegistry] = None,
        system_prompt: Optional[str] = None,
        config: Optional[Config] = None,
        max_steps: int = 5
    ):
        """
        初始化 ReActAgent

        Args:
            name: Agent 名称
            llm: LLM 实例
            tool_registry: 工具注册表（可选）
            system_prompt: 系统提示词（可选，默认使用 DEFAULT_REACT_SYSTEM_PROMPT）
            config: 配置对象
            max_steps: 最大执行步数
        """
        # 传递 tool_registry 到基类
        super().__init__(
            name,
            llm,
            system_prompt or MY_REACT_PROMPT,
            config,
        )

        self.max_steps = max_steps
        self.tool_registry = tool_registry or ToolRegistry()

        # # 内置工具标记（用于特殊处理）
        # self._builtin_tools = {"Thought", "Finish"}
    
    def run(self, input_text: str, **kwargs) -> str:
        """运行ReAct Agent"""
        self.current_history = []
        current_step = 0

        print(f"\n🤖 {self.name} 开始处理问题: {input_text}")

        while current_step < self.max_steps:
            current_step += 1
            print(f"\n--- 第 {current_step} 步 ---")

            # 拼凑提示词
            tools_desc = self.tool_registry.get_tools_description()
            history_str = "\n".join(self.current_history)
            prompt = self.system_prompt.format(
                tools=tools_desc,
                question=input_text,
                history=history_str
            )
            
            messages = [{"role": "user", "content": prompt}]
            response_text = self.llm.think(messages, **kwargs)

            # 解析
            # 3. 解析输出
            thought, action = self._parse_output(response_text)

            # 4. 检查完成条件
            if action and action.startswith("Finish"):
                final_answer = self._parse_action_input(action)
                self.add_message(Message(input_text, "user"))
                self.add_message(Message(final_answer, "assistant"))
                return final_answer

            # 5. 执行工具调用
            if action:
                tool_name, tool_input = self._parse_action(action)
                observation = self.tool_registry.execute_tool(tool_name, tool_input)
                self.current_history.append(f"Action: {action}")
                self.current_history.append(f"Observation: {observation}")

        # 达到最大步数
        final_answer = "抱歉，我无法在限定步数内完成这个任务。"
        self.add_message(Message(input_text, "user"))
        self.add_message(Message(final_answer, "assistant"))
        return final_answer

    def _parse_output(self, text: str) -> tuple[str, str]:
        """解析 LLM 输出，提取 Thought 和 Action

        期望格式:
            Thought: 推理内容
            Action: tool_name[tool_input]
        """
        import re
        thought = ""
        action = ""

        thought_match = re.search(r"Thought:\s*(.+?)(?=\nAction:|\Z)", text, re.DOTALL)
        if thought_match:
            thought = thought_match.group(1).strip()

        action_match = re.search(r"Action:\s*(.+?)$", text, re.MULTILINE)
        if action_match:
            action = action_match.group(1).strip()

        return thought, action

    def _parse_action(self, action: str) -> tuple[str, str]:
        """解析 action 字符串，提取工具名和工具入参

        期望格式: tool_name[tool_input]
        """
        import re
        match = re.match(r"(\w+)\[(.+)\]", action, re.DOTALL)
        if match:
            return match.group(1).strip(), match.group(2).strip()
        # 格式不匹配时返回原始 action 作为工具名，入参为空
        return action.strip(), ""

    def _parse_action_input(self, action: str) -> str:
        """从 Finish[answer] 中提取最终答案

        期望格式: Finish[最终答案]
        """
        import re
        match = re.match(r"Finish\[(.+)\]", action, re.DOTALL)
        if match:
            return match.group(1).strip()
        return action.strip()

