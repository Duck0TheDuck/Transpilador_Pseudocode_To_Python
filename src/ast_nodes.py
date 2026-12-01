"""Definición de nodos del Árbol de Sintaxis Abstracta (AST)."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ASTNode:
    """Nodo base del AST con ubicación en el código fuente."""

    line: int = field(default=0, kw_only=True)
    column: int = field(default=0, kw_only=True)


@dataclass
class Program(ASTNode):
    """Raíz del programa (bloque entre inicio y fin)."""

    statements: list[ASTNode] = field(default_factory=list)


@dataclass
class Block(ASTNode):
    """Bloque de instrucciones."""

    statements: list[ASTNode] = field(default_factory=list)


@dataclass
class FuncDecl(ASTNode):
    """Declaración de función."""

    name: str
    params: list[str]
    body: Block
    return_type: str = "void"


@dataclass
class VarAssign(ASTNode):
    """Asignación o declaración de variable."""

    name: str
    value: ASTNode


@dataclass
class ArrayAssign(ASTNode):
    """Asignación a un elemento de lista/arreglo por índice."""

    name: str
    index: ASTNode
    value: ASTNode


@dataclass
class IfStmt(ASTNode):
    """Estructura condicional si / sino_si / sino."""

    condition: ASTNode
    then_block: Block
    elif_branches: list[tuple[ASTNode, Block]] = field(default_factory=list)
    else_block: Block | None = None


@dataclass
class WhileStmt(ASTNode):
    """Ciclo mientras ... hacer ... fin_mientras."""

    condition: ASTNode
    body: Block


@dataclass
class ForStmt(ASTNode):
    """Ciclo para <var> en <iterable> hacer ... fin_para."""

    var_name: str
    iterable: ASTNode
    body: Block


@dataclass
class ReturnStmt(ASTNode):
    """Sentencia retornar <expresion>."""

    value: ASTNode


@dataclass
class PrintStmt(ASTNode):
    """Sentencia imprimir(arg1, arg2, ...)."""

    args: list[ASTNode] = field(default_factory=list)


@dataclass
class ReadStmt(ASTNode):
    """Sentencia leer(identificador)."""

    var_name: str


@dataclass
class ExprStmt(ASTNode):
    """Expresión usada como sentencia independiente (p. ej. llamada a función)."""

    expr: ASTNode


@dataclass
class Expression(ASTNode):
    """Nodo base para expresiones con tipo inferido por el analizador semántico."""

    inferred_type: str = field(default="unknown", kw_only=True)


@dataclass
class BinaryOp(Expression):
    """Operación binaria (aritmética, relacional o lógica)."""

    operator: str
    left: ASTNode
    right: ASTNode


@dataclass
class UnaryOp(Expression):
    """Operación unaria (- o no)."""

    operator: str
    operand: ASTNode


@dataclass
class FuncCall(Expression):
    """Llamada a función como expresión."""

    name: str
    args: list[ASTNode] = field(default_factory=list)


@dataclass
class ArrayAccess(Expression):
    """Acceso a un índice de lista o cadena."""

    name: str
    index: ASTNode


@dataclass
class ListLiteral(Expression):
    """Literal de lista [e1, e2, ...]."""

    elements: list[ASTNode] = field(default_factory=list)


@dataclass
class Identifier(Expression):
    """Referencia a una variable o identificador."""

    name: str


@dataclass
class Literal(Expression):
    """Valor literal (int, float, string, bool)."""

    value: Any
    literal_type: str
