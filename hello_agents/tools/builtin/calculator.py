import ast
import operator
from typing import List
from ..base import Tool, ToolParameter

# 允许的操作符白名单
_ALLOWED_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.FloorDiv: operator.floordiv,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_eval(expr: str):
    """安全地计算数学表达式，只允许数字和基本运算符"""
    try:
        tree = ast.parse(expr.strip(), mode="eval")
    except SyntaxError:
        raise ValueError(f"无效的表达式: {expr}")

    def _eval(node):
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        elif isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        elif isinstance(node, ast.BinOp):
            op_type = type(node.op)
            if op_type not in _ALLOWED_OPS:
                raise ValueError(f"不支持的操作符: {op_type.__name__}")
            return _ALLOWED_OPS[op_type](_eval(node.left), _eval(node.right))
        elif isinstance(node, ast.UnaryOp):
            op_type = type(node.op)
            if op_type not in _ALLOWED_OPS:
                raise ValueError(f"不支持的操作符: {op_type.__name__}")
            return _ALLOWED_OPS[op_type](_eval(node.operand))
        else:
            raise ValueError(f"不支持的表达式类型: {type(node).__name__}")

    return _eval(tree)


class CalculatorTool(Tool):
    """安全的数学计算工具"""

    def __init__(self):
        super().__init__(
            name="calculator",
            description="计算数学表达式，支持 +、-、*、/、**、%、// 运算。例如: 2 + 3 * 4"
        )

    def get_parameters(self) -> List[ToolParameter]:
        return [
            ToolParameter(
                name="input",
                type="string",
                description="需要计算的数学表达式，例如: 2 + 3 * 4",
                required=True,
            )
        ]

    def run(self, params) -> str:
        if isinstance(params, dict):
            expr = params.get("input", params.get("expression", ""))
        else:
            expr = str(params)

        try:
            result = _safe_eval(expr)
            # 整数结果去掉小数点
            if isinstance(result, float) and result.is_integer():
                return str(int(result))
            return str(result)
        except ZeroDivisionError:
            return "错误: 除数不能为零"
        except ValueError as e:
            return f"错误: {e}"
        except Exception as e:
            return f"错误: 计算失败 - {e}"
