from hello_agents.tools.base import Tool


def test_tool_is_abstract():
    """Tool 不能被直接实例化"""
    import pytest
    with pytest.raises(TypeError):
        Tool()


def test_concrete_tool_works():
    """具体工具可以实例化并运行"""
    class EchoTool(Tool):
        name = "echo"
        description = "回显输入内容"
        def run(self, params) -> str:
            if isinstance(params, dict):
                return params.get("input", "")
            return str(params)

    tool = EchoTool()
    assert tool.name == "echo"
    assert tool.run({"input": "hello"}) == "hello"
    assert tool.run("world") == "world"


from hello_agents.tools.registry import ToolRegistry

def _make_echo_tool():
    from hello_agents.tools.base import Tool
    class EchoTool(Tool):
        name = "echo"
        description = "回显输入"
        def run(self, params) -> str:
            if isinstance(params, dict):
                return params.get("input", "")
            return str(params)
    return EchoTool()

def test_registry_register_and_get():
    registry = ToolRegistry()
    tool = _make_echo_tool()
    registry.register(tool)
    assert "echo" in registry.tools
    assert registry.get_tool("echo") is tool

def test_registry_execute_tool():
    registry = ToolRegistry()
    registry.register(_make_echo_tool())
    result = registry.execute_tool("echo", "hello")
    assert result == "hello"

def test_registry_get_tools_description():
    registry = ToolRegistry()
    registry.register(_make_echo_tool())
    desc = registry.get_tools_description()
    assert "echo" in desc
    assert "回显输入" in desc

def test_registry_get_tool_missing():
    registry = ToolRegistry()
    assert registry.get_tool("nonexistent") is None

def test_registry_empty_description():
    registry = ToolRegistry()
    result = registry.get_tools_description()
    assert result == "暂无可用工具"


from hello_agents.tools.builtin.calculator import CalculatorTool

def test_calculator_basic():
    tool = CalculatorTool()
    assert tool.name == "calculator"
    assert tool.run("2 + 3") == "5"
    assert tool.run("10 * 5") == "50"
    assert tool.run("100 / 4") == "25"

def test_calculator_dict_params():
    tool = CalculatorTool()
    assert tool.run({"input": "2 ** 8"}) == "256"

def test_calculator_invalid_expression():
    tool = CalculatorTool()
    result = tool.run("import os")
    assert "错误" in result or "不支持" in result

def test_calculator_division_by_zero():
    tool = CalculatorTool()
    result = tool.run("1 / 0")
    assert "错误" in result


from unittest.mock import patch, MagicMock
from hello_agents.tools.builtin.search import SearchTool

def test_search_tool_name():
    tool = SearchTool()
    assert tool.name == "search"

def test_search_tool_with_dict_params():
    tool = SearchTool()
    mock_result = {
        "results": [
            {"title": "Python官网", "content": "Python是一种编程语言", "url": "https://python.org"}
        ]
    }
    with patch.object(tool, "_client") as mock_client:
        mock_client.search.return_value = mock_result
        result = tool.run({"query": "Python编程"})
    assert "Python" in result

def test_search_tool_with_string_params():
    tool = SearchTool()
    mock_result = {
        "results": [
            {"title": "测试", "content": "测试内容", "url": "https://example.com"}
        ]
    }
    with patch.object(tool, "_client") as mock_client:
        mock_client.search.return_value = mock_result
        result = tool.run("测试查询")
    assert "测试" in result

def test_search_tool_no_results():
    tool = SearchTool()
    with patch.object(tool, "_client") as mock_client:
        mock_client.search.return_value = {"results": []}
        result = tool.run("不存在的内容")
    assert "未找到" in result or result == ""
