"""Utilidades de formateo para tokens, AST y tabla de símbolos."""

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
from src.symbol_table import SymbolTable
from src.tokens import Token


def format_tokens(tokens: list[Token]) -> str:
    """Formatea la lista de tokens como tabla legible."""
    header = f"{'Línea':<7} | {'Col':<5} | {'Tipo':<20} | Valor"
    sep = "-" * 60
    rows = [header, sep]
    for tok in tokens:
        rows.append(f"{tok.linea:<7} | {tok.columna:<5} | {tok.type.name:<20} | {tok.value}")
    return "\n".join(rows)


def format_ast(node: ASTNode, indent: int = 0) -> str:
    """Devuelve una representación en árbol legible del AST anotado."""
    pad = "  " * indent

    if isinstance(node, Program):
        lines = [f"{pad}Program"]
        for stmt in node.statements:
            lines.append(format_ast(stmt, indent + 1))
        return "\n".join(lines)

    if isinstance(node, Block):
        lines = [f"{pad}Block"]
        for stmt in node.statements:
            lines.append(format_ast(stmt, indent + 1))
        return "\n".join(lines)

    if isinstance(node, FuncDecl):
        params = ", ".join(node.params)
        lines = [
            f"{pad}FuncDecl(name={node.name}, params=[{params}], return_type={node.return_type})"
        ]
        lines.append(format_ast(node.body, indent + 1))
        return "\n".join(lines)

    if isinstance(node, VarAssign):
        return f"{pad}VarAssign(name={node.name})\n{format_ast(node.value, indent + 1)}"

    if isinstance(node, ArrayAssign):
        return (
            f"{pad}ArrayAssign(name={node.name})\n"
            f"{pad}  index:\n{format_ast(node.index, indent + 2)}\n"
            f"{pad}  value:\n{format_ast(node.value, indent + 2)}"
        )

    if isinstance(node, IfStmt):
        lines = [f"{pad}IfStmt"]
        lines.append(f"{pad}  condition:\n{format_ast(node.condition, indent + 2)}")
        lines.append(f"{pad}  then:\n{format_ast(node.then_block, indent + 2)}")
        for idx, (cond, blk) in enumerate(node.elif_branches, 1):
            lines.append(f"{pad}  elif[{idx}]:\n{format_ast(cond, indent + 2)}")
            lines.append(format_ast(blk, indent + 2))
        if node.else_block is not None:
            lines.append(f"{pad}  else:\n{format_ast(node.else_block, indent + 2)}")
        return "\n".join(lines)

    if isinstance(node, WhileStmt):
        return (
            f"{pad}WhileStmt\n"
            f"{pad}  condition:\n{format_ast(node.condition, indent + 2)}\n"
            f"{pad}  body:\n{format_ast(node.body, indent + 2)}"
        )

    if isinstance(node, ForStmt):
        return (
            f"{pad}ForStmt(var={node.var_name})\n"
            f"{pad}  iterable:\n{format_ast(node.iterable, indent + 2)}\n"
            f"{pad}  body:\n{format_ast(node.body, indent + 2)}"
        )

    if isinstance(node, ReturnStmt):
        return f"{pad}ReturnStmt\n{format_ast(node.value, indent + 1)}"

    if isinstance(node, PrintStmt):
        lines = [f"{pad}PrintStmt"]
        for arg in node.args:
            lines.append(format_ast(arg, indent + 1))
        return "\n".join(lines)

    if isinstance(node, ReadStmt):
        return f"{pad}ReadStmt(var={node.var_name})"

    if isinstance(node, ExprStmt):
        return f"{pad}ExprStmt\n{format_ast(node.expr, indent + 1)}"

    if isinstance(node, BinaryOp):
        return (
            f"{pad}BinaryOp(op='{node.operator}', type={node.inferred_type})\n"
            f"{format_ast(node.left, indent + 1)}\n"
            f"{format_ast(node.right, indent + 1)}"
        )

    if isinstance(node, UnaryOp):
        return (
            f"{pad}UnaryOp(op='{node.operator}', type={node.inferred_type})\n"
            f"{format_ast(node.operand, indent + 1)}"
        )

    if isinstance(node, FuncCall):
        lines = [f"{pad}FuncCall(name={node.name}, type={node.inferred_type})"]
        for arg in node.args:
            lines.append(format_ast(arg, indent + 1))
        return "\n".join(lines)

    if isinstance(node, ArrayAccess):
        return (
            f"{pad}ArrayAccess(name={node.name}, type={node.inferred_type})\n"
            f"{format_ast(node.index, indent + 1)}"
        )

    if isinstance(node, ListLiteral):
        lines = [f"{pad}ListLiteral(type={node.inferred_type})"]
        for elem in node.elements:
            lines.append(format_ast(elem, indent + 1))
        return "\n".join(lines)

    if isinstance(node, Identifier):
        return f"{pad}Identifier(name={node.name}, type={node.inferred_type})"

    if isinstance(node, Literal):
        return f"{pad}Literal(value={node.value!r}, type={node.inferred_type})"

    return f"{pad}{type(node).__name__}"


def format_symbol_table(symbol_table: SymbolTable) -> str:
    """Formatea todos los alcances y símbolos de la tabla de símbolos."""
    header = (
        f"{'Alcance':<22} | {'Nombre':<16} | {'Clase':<10} | "
        f"{'Tipo':<10} | {'Retorno':<10} | {'Params':<20} | Línea"
    )
    sep = "-" * 105
    rows = [header, sep]

    for scope in symbol_table.all_scopes:
        for sym in scope.symbols.values():
            params_str = ", ".join(sym.params) if sym.params else "-"
            ret_str = sym.return_type if sym.kind == "function" else "-"
            linea_str = "builtin" if sym.is_builtin else str(sym.line)
            rows.append(
                f"{scope.name:<22} | {sym.name:<16} | {sym.kind:<10} | "
                f"{sym.symbol_type:<10} | {ret_str:<10} | {params_str:<20} | {linea_str}"
            )
    return "\n".join(rows)
