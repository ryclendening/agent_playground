import ast
import operator

from mcp.server.fastmcp import FastMCP


mcp = FastMCP("Agent Playground Dummy MCP")

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}


def _eval_expr(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_eval_expr(node.left), _eval_expr(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_eval_expr(node.operand))
    raise ValueError("Only numeric arithmetic expressions are allowed.")


@mcp.tool()
def echo(text: str) -> str:
    """Echo text back with a playground prefix."""
    return f"dummy-mcp: {text}"


@mcp.tool()
def calculator(expression: str) -> str:
    """Evaluate a simple arithmetic expression."""
    parsed = ast.parse(expression, mode="eval")
    return str(_eval_expr(parsed.body))


@mcp.tool()
def memory_note(note: str) -> str:
    """Create a short note suitable for storing in memory."""
    return f"Memory note drafted: {note.strip()}"


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
