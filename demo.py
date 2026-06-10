# demo.py
"""
SimpleAgent 使用示例

展示如何用 Python 代码组装并使用 SimpleAgent。
运行方式: uv run python demo.py
"""
from hello_agents.core.llm import HelloAgentsLLM
from hello_agents.agents.simple_agent import SimpleAgent
from hello_agents.tools.registry import ToolRegistry
from hello_agents.tools.builtin.calculator import CalculatorTool
from hello_agents.tools.builtin.search import SearchTool


def main():
    # 1. 初始化 LLM（从 .env 读取配置）
    llm = HelloAgentsLLM()

    # 2. 注册工具
    registry = ToolRegistry()
    registry.register(CalculatorTool())
    registry.register(SearchTool())

    # 3. 创建 Agent
    agent = SimpleAgent(
        name="DemoAgent",
        llm=llm,
        system_prompt="你是一个有用的AI助手，可以进行数学计算和网络搜索。",
        tool_registry=registry,
    )

    print("\n" + "="*50)
    print("SimpleAgent Demo - 输入 'quit' 退出")
    print("="*50 + "\n")

    # 示例问题
    demo_questions = [
        "你好，请介绍一下你自己",
        "计算 123 * 456 是多少？",
        "搜索一下 Python 3.12 有哪些新特性",
    ]

    for question in demo_questions:
        print(f"\n用户: {question}")
        print("-" * 40)
        response = agent.run(question)
        print(f"\nAgent: {response}")
        print("=" * 50)
        input("\n按 Enter 继续下一个问题...")


if __name__ == "__main__":
    main()
