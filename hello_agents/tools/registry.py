from typing import Optional, Dict, Any, Callable
from .base import Tool


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, Tool] = {}
        self._functions: dict[str, dict[str, Any]] = {}

    def register_tool(self, tool: Tool):
        """注册Tool对象"""
        if tool.name in self._tools:
            print(f"⚠️ 警告:工具 '{tool.name}' 已存在，将被覆盖。")
        self._tools[tool.name] = tool
        print(f"✅ 工具 '{tool.name}' 已注册。")
        
    def register_function(self, name: str, description: str, func: Callable[[str], str]):
        """
        直接注册函数作为工具（简便方式）

        Args:
            name: 工具名称
            description: 工具描述
            func: 工具函数，接受字符串参数，返回字符串结果
        """
        if name in self._functions:
            print(f"⚠️ 警告:工具 '{name}' 已存在，将被覆盖。")

        self._functions[name] = {
            "description": description,
            "func": func
        }
        print(f"✅ 工具 '{name}' 已注册。")

    def get_tool(self, name: str) -> Optional[Tool]:
        """获取工具，不存在返回 None"""
        return self._tools.get(name)

    def execute_tool(self, name: str, params) -> str:
        """执行工具，返回结果字符串"""
        tool = self.get_tool(name)
        if tool is None:
            return f"工具 {name} 不存在"
        return tool.run(params)

    def get_tools_description(self) -> str:
        """返回所有工具的名称和描述"""
        if not self._tools:
            return "暂无可用工具"
        lines = []
        for name, tool in self._tools.items():
            lines.append(f"- {name}: {tool.description}")
        return "\n".join(lines)
    
