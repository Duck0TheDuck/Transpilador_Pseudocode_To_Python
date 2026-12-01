"""Analizador semántico: validación de tipos, alcances, funciones y símbolos."""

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
from src.symbol_table import Symbol, SymbolTable

NUMERIC_TYPES = {"int", "float"}


def _are_compatible_types(t1: str, t2: str) -> bool:
    """Determina si dos tipos son compatibles (incluyendo promoción int/float y unknown)."""
    if t1 == "unknown" or t2 == "unknown":
        return True
    if t1 == t2:
        return True
    if t1 in NUMERIC_TYPES and t2 in NUMERIC_TYPES:
        return True
    return False


def _merge_numeric(t1: str, t2: str) -> str:
    if t1 == "float" or t2 == "float":
        return "float"
    if t1 == "int" and t2 == "int":
        return "int"
    return "unknown"


class SemanticAnalyzer:
    """Recorre el AST validando alcances, declaraciones, funciones y compatibilidad de tipos."""

    def __init__(self, error_collector: ErrorCollector):
        self.errors = error_collector
        self.symbol_table = SymbolTable()
        self._current_function: Symbol | None = None
        self._return_types: list[str] = []

    def analyze(self, program: Program) -> SymbolTable:
        """Ejecuta el análisis semántico en dos pasadas sobre el AST del programa."""
        # Pasada 1: Pre-registrar declaraciones de funciones para soportar recursividad y orden libre
        for stmt in program.statements:
            if isinstance(stmt, FuncDecl):
                self._pre_register_function(stmt)

        # Pasada 2: Analizar todas las instrucciones del programa
        for stmt in program.statements:
            self._visit_statement(stmt)

        return self.symbol_table

    def _pre_register_function(self, node: FuncDecl) -> None:
        existing = self.symbol_table.global_scope.lookup_local(node.name)
        if existing is not None:
            self.errors.add_semantic(
                f"El identificador '{node.name}' ya fue declarado previamente (línea {existing.line})",
                node.line,
                node.column,
            )
            return

        seen_params: set[str] = set()
        for param in node.params:
            if param in seen_params:
                self.errors.add_semantic(
                    f"Parámetro duplicado '{param}' en la función '{node.name}'",
                    node.line,
                    node.column,
                )
            seen_params.add(param)

        func_symbol = Symbol(
            name=node.name,
            symbol_type="unknown",
            kind="function",
            line=node.line,
            column=node.column,
            params=list(node.params),
            return_type="unknown",
            min_args=len(node.params),
            max_args=len(node.params),
        )
        self.symbol_table.global_scope.define(func_symbol)

    def _visit_block(self, block: Block) -> None:
        for stmt in block.statements:
            self._visit_statement(stmt)

    def _visit_statement(self, node: ASTNode) -> None:
        if isinstance(node, FuncDecl):
            self._visit_func_decl(node)
        elif isinstance(node, VarAssign):
            self._visit_var_assign(node)
        elif isinstance(node, ArrayAssign):
            self._visit_array_assign(node)
        elif isinstance(node, IfStmt):
            self._visit_if_stmt(node)
        elif isinstance(node, WhileStmt):
            self._visit_while_stmt(node)
        elif isinstance(node, ForStmt):
            self._visit_for_stmt(node)
        elif isinstance(node, ReturnStmt):
            self._visit_return_stmt(node)
        elif isinstance(node, PrintStmt):
            for arg in node.args:
                self._eval_expr(arg)
        elif isinstance(node, ReadStmt):
            self._visit_read_stmt(node)
        elif isinstance(node, ExprStmt):
            if isinstance(node.expr, FuncCall):
                self._eval_func_call(node.expr, allow_void=True)
            else:
                self._eval_expr(node.expr)

    def _visit_func_decl(self, node: FuncDecl) -> None:
        if self._current_function is not None:
            self.errors.add_semantic(
                f"No se permite declarar la función '{node.name}' anidada dentro de otra función",
                node.line,
                node.column,
            )
            return

        func_symbol = self.symbol_table.global_scope.lookup_local(node.name)
        if func_symbol is None or func_symbol.kind != "function":
            return

        prev_function = self._current_function
        prev_returns = self._return_types
        self._current_function = func_symbol
        self._return_types = []

        self.symbol_table.enter_scope(f"funcion:{node.name}")
        for param in node.params:
            if self.symbol_table.lookup_local(param) is None:
                self.symbol_table.define(
                    Symbol(
                        name=param,
                        symbol_type="unknown",
                        kind="param",
                        line=node.line,
                        column=node.column,
                    )
                )

        self._visit_block(node.body)
        self.symbol_table.exit_scope()

        concrete_returns = [t for t in self._return_types if t != "unknown"]
        if concrete_returns:
            inferred_ret = concrete_returns[0]
            for rt in concrete_returns[1:]:
                if inferred_ret in NUMERIC_TYPES and rt in NUMERIC_TYPES:
                    inferred_ret = _merge_numeric(inferred_ret, rt)
        elif self._return_types:
            inferred_ret = "unknown"
        else:
            inferred_ret = "void"

        func_symbol.return_type = inferred_ret
        func_symbol.symbol_type = inferred_ret
        node.return_type = inferred_ret

        self._current_function = prev_function
        self._return_types = prev_returns

    def _visit_var_assign(self, node: VarAssign) -> None:
        global_sym = self.symbol_table.global_scope.lookup_local(node.name)
        if global_sym is not None and global_sym.kind == "function":
            self.errors.add_semantic(
                f"No se puede asignar un valor a la función '{node.name}'",
                node.line,
                node.column,
            )
            self._eval_expr(node.value)
            return

        val_type = self._eval_expr(node.value)
        local_sym = self.symbol_table.lookup_local(node.name)
        if local_sym is not None:
            if local_sym.kind == "function":
                self.errors.add_semantic(
                    f"No se puede asignar un valor a la función '{node.name}'",
                    node.line,
                    node.column,
                )
                return
            if not _are_compatible_types(local_sym.symbol_type, val_type):
                self.errors.add_semantic(
                    f"Incompatibilidad de tipos al reasignar '{node.name}': "
                    f"se esperaba '{local_sym.symbol_type}', pero se obtuvo '{val_type}'",
                    node.line,
                    node.column,
                )
            elif local_sym.symbol_type == "unknown" and val_type != "unknown":
                local_sym.symbol_type = val_type
            elif local_sym.symbol_type in NUMERIC_TYPES and val_type in NUMERIC_TYPES:
                local_sym.symbol_type = _merge_numeric(local_sym.symbol_type, val_type)
        else:
            self.symbol_table.define(
                Symbol(
                    name=node.name,
                    symbol_type=val_type,
                    kind="variable",
                    line=node.line,
                    column=node.column,
                )
            )

    def _visit_array_assign(self, node: ArrayAssign) -> None:
        sym = self.symbol_table.lookup(node.name)
        if sym is None:
            self.errors.add_semantic(
                f"Variable '{node.name}' no declarada antes de asignar por índice",
                node.line,
                node.column,
            )
        elif sym.kind == "function":
            self.errors.add_semantic(
                f"No se puede indexar ni asignar a la función '{node.name}'",
                node.line,
                node.column,
            )
        elif sym.symbol_type not in {"list", "unknown"}:
            self.errors.add_semantic(
                f"La variable '{node.name}' de tipo '{sym.symbol_type}' no admite asignación por índice",
                node.line,
                node.column,
            )

        idx_type = self._eval_expr(node.index)
        if idx_type not in {"int", "unknown"}:
            self.errors.add_semantic(
                f"El índice de una lista debe ser 'int', se obtuvo '{idx_type}'",
                node.index.line,
                node.index.column,
            )
        self._eval_expr(node.value)

    def _visit_if_stmt(self, node: IfStmt) -> None:
        cond_type = self._eval_expr(node.condition)
        if cond_type not in {"bool", "unknown"}:
            self.errors.add_semantic(
                f"La condición de 'si' debe ser booleana ('bool'), se obtuvo '{cond_type}'",
                node.condition.line,
                node.condition.column,
            )
        self._visit_block(node.then_block)

        for elif_cond, elif_block in node.elif_branches:
            elif_type = self._eval_expr(elif_cond)
            if elif_type not in {"bool", "unknown"}:
                self.errors.add_semantic(
                    f"La condición de 'sino_si' debe ser booleana ('bool'), se obtuvo '{elif_type}'",
                    elif_cond.line,
                    elif_cond.column,
                )
            self._visit_block(elif_block)

        if node.else_block is not None:
            self._visit_block(node.else_block)

    def _visit_while_stmt(self, node: WhileStmt) -> None:
        cond_type = self._eval_expr(node.condition)
        if cond_type not in {"bool", "unknown"}:
            self.errors.add_semantic(
                f"La condición de 'mientras' debe ser booleana ('bool'), se obtuvo '{cond_type}'",
                node.condition.line,
                node.condition.column,
            )
        self._visit_block(node.body)

    def _visit_for_stmt(self, node: ForStmt) -> None:
        iter_type = self._eval_expr(node.iterable)
        if iter_type not in {"list", "string", "unknown"}:
            self.errors.add_semantic(
                f"El ciclo 'para' requiere un iterable ('list' o 'string'), se obtuvo '{iter_type}'",
                node.iterable.line,
                node.iterable.column,
            )

        elem_type = "string" if iter_type == "string" else "unknown"
        global_sym = self.symbol_table.global_scope.lookup_local(node.var_name)
        if global_sym is not None and global_sym.kind == "function":
            self.errors.add_semantic(
                f"No se puede usar la función '{node.var_name}' como variable de iteración",
                node.line,
                node.column,
            )
        elif self.symbol_table.lookup_local(node.var_name) is None:
            self.symbol_table.define(
                Symbol(
                    name=node.var_name,
                    symbol_type=elem_type,
                    kind="variable",
                    line=node.line,
                    column=node.column,
                )
            )

        self._visit_block(node.body)

    def _visit_return_stmt(self, node: ReturnStmt) -> None:
        ret_type = self._eval_expr(node.value)
        if self._current_function is None:
            self.errors.add_semantic(
                "La instrucción 'retornar' solo puede usarse dentro de una función",
                node.line,
                node.column,
            )
            return

        if ret_type != "unknown":
            concrete_prev = [t for t in self._return_types if t != "unknown"]
            if concrete_prev:
                expected = concrete_prev[0]
                if not _are_compatible_types(expected, ret_type):
                    self.errors.add_semantic(
                        f"Tipo de retorno inconsistente en la función '{self._current_function.name}': "
                        f"se esperaba '{expected}', pero se retornó '{ret_type}'",
                        node.line,
                        node.column,
                    )
        self._return_types.append(ret_type)

    def _visit_read_stmt(self, node: ReadStmt) -> None:
        global_sym = self.symbol_table.global_scope.lookup_local(node.var_name)
        if global_sym is not None and global_sym.kind == "function":
            self.errors.add_semantic(
                f"No se puede leer entrada en la función '{node.var_name}'",
                node.line,
                node.column,
            )
            return

        if self.symbol_table.lookup_local(node.var_name) is None:
            self.symbol_table.define(
                Symbol(
                    name=node.var_name,
                    symbol_type="string",
                    kind="variable",
                    line=node.line,
                    column=node.column,
                )
            )

    def _eval_expr(self, node: ASTNode) -> str:
        if isinstance(node, Literal):
            node.inferred_type = node.literal_type
            return node.literal_type

        if isinstance(node, Identifier):
            sym = self.symbol_table.lookup(node.name)
            if sym is None:
                self.errors.add_semantic(
                    f"Variable '{node.name}' no declarada",
                    node.line,
                    node.column,
                )
                node.inferred_type = "unknown"
                return "unknown"
            if sym.kind == "function":
                self.errors.add_semantic(
                    f"La función '{node.name}' debe invocarse con paréntesis '()'",
                    node.line,
                    node.column,
                )
                node.inferred_type = "unknown"
                return "unknown"
            node.inferred_type = sym.symbol_type
            return sym.symbol_type

        if isinstance(node, ListLiteral):
            for elem in node.elements:
                self._eval_expr(elem)
            node.inferred_type = "list"
            return "list"

        if isinstance(node, ArrayAccess):
            sym = self.symbol_table.lookup(node.name)
            res_type = "unknown"
            if sym is None:
                self.errors.add_semantic(
                    f"Variable '{node.name}' no declarada",
                    node.line,
                    node.column,
                )
            elif sym.kind == "function":
                self.errors.add_semantic(
                    f"No se puede indexar la función '{node.name}'",
                    node.line,
                    node.column,
                )
            elif sym.symbol_type not in {"list", "string", "unknown"}:
                self.errors.add_semantic(
                    f"El tipo '{sym.symbol_type}' de '{node.name}' no admite indexación",
                    node.line,
                    node.column,
                )
            elif sym.symbol_type == "string":
                res_type = "string"

            idx_type = self._eval_expr(node.index)
            if idx_type not in {"int", "unknown"}:
                self.errors.add_semantic(
                    f"El índice de acceso debe ser 'int', se obtuvo '{idx_type}'",
                    node.index.line,
                    node.index.column,
                )
            node.inferred_type = res_type
            return res_type

        if isinstance(node, FuncCall):
            return self._eval_func_call(node)

        if isinstance(node, UnaryOp):
            return self._eval_unary_op(node)

        if isinstance(node, BinaryOp):
            return self._eval_binary_op(node)

        return "unknown"

    def _eval_func_call(self, node: FuncCall, allow_void: bool = False) -> str:
        arg_types = [self._eval_expr(arg) for arg in node.args]
        sym = self.symbol_table.lookup(node.name)
        if sym is None:
            self.errors.add_semantic(
                f"Función '{node.name}' no declarada",
                node.line,
                node.column,
            )
            node.inferred_type = "unknown"
            return "unknown"

        if sym.kind != "function":
            self.errors.add_semantic(
                f"'{node.name}' es una {sym.kind} y no puede ser llamada como función",
                node.line,
                node.column,
            )
            node.inferred_type = "unknown"
            return "unknown"

        min_a = sym.min_args if sym.min_args is not None else len(sym.params)
        max_a = sym.max_args if sym.max_args is not None else len(sym.params)
        n_args = len(node.args)
        if n_args < min_a or n_args > max_a:
            esperado = str(min_a) if min_a == max_a else f"entre {min_a} y {max_a}"
            self.errors.add_semantic(
                f"La función '{node.name}' esperaba {esperado} argumento(s), pero recibió {n_args}",
                node.line,
                node.column,
            )

        if sym.is_builtin:
            if node.name == "rango":
                for i, at in enumerate(arg_types):
                    if at not in {"int", "unknown"}:
                        self.errors.add_semantic(
                            f"El argumento {i + 1} de 'rango' debe ser 'int', se obtuvo '{at}'",
                            node.args[i].line,
                            node.args[i].column,
                        )
            elif node.name == "longitud" and arg_types:
                if arg_types[0] not in {"list", "string", "unknown"}:
                    self.errors.add_semantic(
                        f"'longitud' espera 'list' o 'string', se obtuvo '{arg_types[0]}'",
                        node.args[0].line,
                        node.args[0].column,
                    )

        ret_type = sym.return_type
        if ret_type == "void":
            if not allow_void:
                self.errors.add_semantic(
                    f"La función '{node.name}' no retorna ningún valor (tipo 'void')",
                    node.line,
                    node.column,
                )
            node.inferred_type = "void" if allow_void else "unknown"
            return node.inferred_type

        node.inferred_type = ret_type
        return ret_type

    def _eval_unary_op(self, node: UnaryOp) -> str:
        op_type = self._eval_expr(node.operand)
        if node.operator == "-":
            if op_type not in {"int", "float", "unknown"}:
                self.errors.add_semantic(
                    f"El operador unario '-' no es válido para tipo '{op_type}'",
                    node.line,
                    node.column,
                )
                node.inferred_type = "unknown"
                return "unknown"
            node.inferred_type = op_type
            return op_type

        if node.operator == "no":
            if op_type not in {"bool", "unknown"}:
                self.errors.add_semantic(
                    f"El operador lógico 'no' requiere tipo 'bool', se obtuvo '{op_type}'",
                    node.line,
                    node.column,
                )
            node.inferred_type = "bool"
            return "bool"

        node.inferred_type = "unknown"
        return "unknown"

    def _eval_binary_op(self, node: BinaryOp) -> str:
        lt = self._eval_expr(node.left)
        rt = self._eval_expr(node.right)
        op = node.operator

        if op == "+":
            if lt == "bool" or rt == "bool":
                self.errors.add_semantic(
                    f"Operación inválida '+' entre tipos '{lt}' y '{rt}'",
                    node.line,
                    node.column,
                )
                node.inferred_type = "unknown"
                return "unknown"
            if lt == "unknown" and rt in {"int", "float", "string", "list"}:
                node.inferred_type = rt
                return rt
            if rt == "unknown" and lt in {"int", "float", "string", "list"}:
                node.inferred_type = lt
                return lt
            if lt == "unknown" and rt == "unknown":
                node.inferred_type = "unknown"
                return "unknown"
            if lt in NUMERIC_TYPES and rt in NUMERIC_TYPES:
                res = _merge_numeric(lt, rt)
                node.inferred_type = res
                return res
            if lt == "string" and rt == "string":
                node.inferred_type = "string"
                return "string"
            if lt == "list" and rt == "list":
                node.inferred_type = "list"
                return "list"
            self.errors.add_semantic(
                f"Operación inválida '+' entre tipos '{lt}' y '{rt}'",
                node.line,
                node.column,
            )
            node.inferred_type = "unknown"
            return "unknown"

        if op in {"-", "*", "/", "%"}:
            if (lt != "unknown" and lt not in NUMERIC_TYPES) or (
                rt != "unknown" and rt not in NUMERIC_TYPES
            ):
                self.errors.add_semantic(
                    f"Operación aritmética inválida '{op}' entre tipos '{lt}' y '{rt}'",
                    node.line,
                    node.column,
                )
                node.inferred_type = "unknown"
                return "unknown"
            res = "float" if op == "/" else _merge_numeric(lt, rt)
            node.inferred_type = res
            return res

        if op in {"<", "<=", ">", ">="}:
            valid = (
                (lt in NUMERIC_TYPES or lt == "unknown")
                and (rt in NUMERIC_TYPES or rt == "unknown")
            ) or (
                (lt in {"string", "unknown"})
                and (rt in {"string", "unknown"})
                and ("string" in {lt, rt})
            )
            if not valid:
                self.errors.add_semantic(
                    f"Comparación inválida '{op}' entre tipos '{lt}' y '{rt}'",
                    node.line,
                    node.column,
                )
            node.inferred_type = "bool"
            return "bool"

        if op in {"==", "!="}:
            if not _are_compatible_types(lt, rt):
                self.errors.add_semantic(
                    f"Comparación inválida '{op}' entre tipos incompatibles '{lt}' y '{rt}'",
                    node.line,
                    node.column,
                )
            node.inferred_type = "bool"
            return "bool"

        if op in {"y", "o"}:
            if (lt not in {"bool", "unknown"}) or (rt not in {"bool", "unknown"}):
                self.errors.add_semantic(
                    f"El operador lógico '{op}' requiere operandos 'bool', se obtuvo '{lt}' y '{rt}'",
                    node.line,
                    node.column,
                )
            node.inferred_type = "bool"
            return "bool"

        node.inferred_type = "unknown"
        return "unknown"
