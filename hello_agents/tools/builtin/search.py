import os
from typing import List
from dotenv import load_dotenv
from ..base import Tool, ToolParameter

load_dotenv()


class SearchTool(Tool):
    """Tavily 网络搜索工具"""

    def __init__(self, api_key: str = None, max_results: int = 3):
        super().__init__(
            name="search",
            description="搜索互联网获取最新信息。参数: query=搜索关键词"
        )
        key = api_key or os.getenv("TAVILY_API_KEY")
        self.max_results = max_results
        if key:
            from tavily import TavilyClient
            self._client = TavilyClient(api_key=key)
        else:
            self._client = None

    def get_parameters(self) -> List[ToolParameter]:
        return [
            ToolParameter(
                name="query",
                type="string",
                description="搜索关键词",
                required=True,
            )
        ]

    def run(self, params) -> str:
        if self._client is None:
            return "错误: TAVILY_API_KEY 未设置，请在 .env 文件中配置"

        if isinstance(params, dict):
            query = params.get("query", params.get("input", ""))
        else:
            query = str(params)

        if not query:
            return "错误: 搜索关键词不能为空"

        try:
            response = self._client.search(query=query, max_results=self.max_results)
            results = response.get("results", [])

            if not results:
                return f"未找到关于 '{query}' 的搜索结果"

            lines = [f"搜索 '{query}' 的结果：\n"]
            for i, r in enumerate(results, 1):
                title = r.get("title", "无标题")
                content = r.get("content", "")
                url = r.get("url", "")
                lines.append(f"{i}. **{title}**")
                if content:
                    lines.append(f"   {content[:300]}")
                if url:
                    lines.append(f"   来源: {url}")
                lines.append("")

            return "\n".join(lines)

        except Exception as e:
            return f"错误: 搜索失败 - {e}"
