"""Generador de código Python 3 a partir del AST y ejecutor seguro en memoria."""

import contextlib
import io
from src.ast_nodes import (
    ASTNode,
    ArrayAccess,
    ArrayAssign,
    BinaryOp,
    Block,
    ExprStmt,
    ForStmt,
    FuncCall,
    FuncDecl,
    Identifier,
    IfStmt,
    ListLiteral,
    Literal,
    PrintStmt,
    Program,
    ReadStmt,
    ReturnStmt,
    UnaryOp,
    VarAssign,
    WhileStmt,
)
from src.errors import ErrorCollector

_BUILTIN_MAP = {
    "rango": "range",
    "longitud": "len",
    "texto": "str",
    "entero": "int",
    "flotante": "float",
}

_PRECEDENCE = {
    "o": 1,
    "y": 2,
    "no": 3,
    "==": 4,
    "!=": 4,
    "<": 4,
    "<=": 4,
    ">": 4,
    ">=": 4,
    "+": 5,
    "-": 5,
    "*": 6,
    "/": 6,
    "%": 6,
    "unary-": 7,
}


class PythonCodeGenerator:
    """Transpila un AST validado de pseudocódigo a código fuente Python 3."""

    def __init__(self):
        self._lines: list[str] = []
        self._indent = 0

    def generate(self, program: Program) -> str:
        """Genera el código fuente Python completo."""
        self._lines = [
            "# Código generado automáticamente por el Transpilador Pseudocódigo -> Python",
            "",
        ]
        self._indent = 0

        for stmt in program.statements:
            self._emit_statement(stmt)

        if len(self._lines) == 2:
            self._lines.append("pass")

        return "\n".join(self._lines) + "\n"

    def _emit_line(self, text: str = "") -> None:
        if not text:
            self._lines.append("")
        else:
            self._lines.append(("    " * self._indent) + text)

    def _emit_block(self, block: Block) -> None:
        self._indent += 1
        if not block.statements:
            self._emit_line("pass")
        else:
            for stmt in block.statements:
                self._emit_statement(stmt)
        self._indent -= 1

    def _emit_statement(self, node: ASTNode) -> None:
        if isinstance(node, FuncDecl):
            params_str = ", ".join(node.params)
            self._emit_line(f"def {node.name}({params_str}):")
            self._emit_block(node.body)
            self._emit_line("")
        elif isinstance(node, VarAssign):
            self._emit_line(f"{node.name} = {self._gen_expr(node.value)}")
        elif isinstance(node, ArrayAssign):
            idx = self._gen_expr(node.index)
            val = self._gen_expr(node.value)
            self._emit_line(f"{node.name}[{idx}] = {val}")
        elif isinstance(node, IfStmt):
            self._emit_line(f"if {self._gen_expr(node.condition)}:")
            self._emit_block(node.then_block)
            for elif_cond, elif_block in node.elif_branches:
                self._emit_line(f"elif {self._gen_expr(elif_cond)}:")
                self._emit_block(elif_block)
            if node.else_block is not None:
                self._emit_line("else:")
                self._emit_block(node.else_block)
        elif isinstance(node, WhileStmt):
            self._emit_line(f"while {self._gen_expr(node.condition)}:")
            self._emit_block(node.body)
        elif isinstance(node, ForStmt):
            iterable = self._gen_expr(node.iterable)
            self._emit_line(f"for {node.var_name} in {iterable}:")
            self._emit_block(node.body)
        elif isinstance(node, ReturnStmt):
            self._emit_line(f"return {self._gen_expr(node.value)}")
        elif isinstance(node, PrintStmt):
            args_str = ", ".join(self._gen_expr(arg) for arg in node.args)
            self._emit_line(f"print({args_str})")
        elif isinstance(node, ReadStmt):
            self._emit_line(f"{node.var_name} = input()")
        elif isinstance(node, ExprStmt):
            self._emit_line(self._gen_expr(node.expr))

    def _expr_precedence(self, node: ASTNode) -> int:
        if isinstance(node, BinaryOp):
            return _PRECEDENCE.get(node.operator, 10)
        if isinstance(node, UnaryOp):
            key = "unary-" if node.operator == "-" else node.operator
            return _PRECEDENCE.get(key, 10)
        return 10

    def _gen_expr(self, node: ASTNode) -> str:
        if isinstance(node, Literal):
            if node.literal_type == "bool":
                return "True" if node.value else "False"
            if node.literal_type == "string":
                return node.value
            return str(node.value)

        if isinstance(node, Identifier):
            return node.name

        if isinstance(node, ListLiteral):
            elems = ", ".join(self._gen_expr(e) for e in node.elements)
            return f"[{elems}]"

        if isinstance(node, ArrayAccess):
            return f"{node.name}[{self._gen_expr(node.index)}]"

        if isinstance(node, FuncCall):
            target = _BUILTIN_MAP.get(node.name, node.name)
            args_str = ", ".join(self._gen_expr(a) for a in node.args)
            return f"{target}({args_str})"

        if isinstance(node, UnaryOp):
            op_prec = self._expr_precedence(node)
            operand_str = self._gen_expr(node.operand)
            if self._expr_precedence(node.operand) < op_prec:
                operand_str = f"({operand_str})"
            if node.operator == "no":
                return f"not {operand_str}"
            return f"-{operand_str}"

        if isinstance(node, BinaryOp):
            op_prec = self._expr_precedence(node)
            left_str = self._gen_expr(node.left)
            right_str = self._gen_expr(node.right)

            if self._expr_precedence(node.left) < op_prec:
                left_str = f"({left_str})"
            # Para operadores no asociativos o resta/división/módulo en hijo derecho con igual precedencia
            right_prec = self._expr_precedence(node.right)
            if right_prec < op_prec or (
                right_prec == op_prec and node.operator in {"-", "/", "%"}
            ):
                right_str = f"({right_str})"

            py_op = {"y": "and", "o": "or"}.get(node.operator, node.operator)
            return f"{left_str} {py_op} {right_str}"

        return ""


def execute_python_code(
    python_code: str,
    error_collector: ErrorCollector | None = None,
    input_fn=None,
) -> tuple[bool, str]:
    """Ejecuta el código Python generado capturando stdout y errores de ejecución."""
    stdout_buffer = io.StringIO()
    namespace: dict = {}
    if input_fn is not None:
        namespace["input"] = input_fn

    try:
        compiled = compile(python_code, "<transpilado>", "exec")
        with contextlib.redirect_stdout(stdout_buffer):
            exec(compiled, namespace)
        return True, stdout_buffer.getvalue()
    except ZeroDivisionError:
        msg = "División por cero durante la ejecución"
    except IndexError as exc:
        msg = f"Índice fuera de rango: {exc}"
    except ValueError as exc:
        msg = f"Valor inválido en tiempo de ejecución: {exc}"
    except RecursionError:
        msg = "Límite máximo de recursión excedido"
    except Exception as exc:
        msg = f"{type(exc).__name__}: {exc}"

    if error_collector is not None:
        error_collector.add_runtime(msg)
    return False, stdout_buffer.getvalue()
