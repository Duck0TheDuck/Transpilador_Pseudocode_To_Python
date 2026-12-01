"""Tabla de símbolos y manejo de alcances (scopes) para el análisis semántico."""

from dataclasses import dataclass, field


@dataclass
class Symbol:
    """Representa un símbolo (variable, parámetro o función) en la tabla de símbolos."""

    name: str
    symbol_type: str  # "int", "float", "string", "bool", "list", "void", "unknown"
    kind: str  # "variable", "param", "function"
    line: int = 0
    column: int = 0
    params: list[str] = field(default_factory=list)
    return_type: str = "void"
    is_builtin: bool = False
    min_args: int | None = None
    max_args: int | None = None


class Scope:
    """Alcance léxico con referencia al alcance padre."""

    def __init__(self, name: str, parent: "Scope | None" = None):
        self.name = name
        self.parent = parent
        self.symbols: dict[str, Symbol] = {}

    def define(self, symbol: Symbol) -> None:
        self.symbols[symbol.name] = symbol

    def lookup_local(self, name: str) -> Symbol | None:
        return self.symbols.get(name)

    def lookup(self, name: str) -> Symbol | None:
        symbol = self.symbols.get(name)
        if symbol is not None:
            return symbol
        if self.parent is not None:
            return self.parent.lookup(name)
        return None


class SymbolTable:
    """Tabla de símbolos jerárquica con registro histórico de todos los alcances."""

    def __init__(self):
        self.global_scope = Scope("global")
        self.current_scope = self.global_scope
        self.all_scopes: list[Scope] = [self.global_scope]
        self._register_builtins()

    def _register_builtins(self) -> None:
        builtins = [
            Symbol(
                name="rango",
                symbol_type="list",
                kind="function",
                params=["inicio_o_fin", "fin?", "paso?"],
                return_type="list",
                is_builtin=True,
                min_args=1,
                max_args=3,
            ),
            Symbol(
                name="longitud",
                symbol_type="int",
                kind="function",
                params=["coleccion"],
                return_type="int",
                is_builtin=True,
                min_args=1,
                max_args=1,
            ),
            Symbol(
                name="texto",
                symbol_type="string",
                kind="function",
                params=["valor"],
                return_type="string",
                is_builtin=True,
                min_args=1,
                max_args=1,
            ),
            Symbol(
                name="entero",
                symbol_type="int",
                kind="function",
                params=["valor"],
                return_type="int",
                is_builtin=True,
                min_args=1,
                max_args=1,
            ),
            Symbol(
                name="flotante",
                symbol_type="float",
                kind="function",
                params=["valor"],
                return_type="float",
                is_builtin=True,
                min_args=1,
                max_args=1,
            ),
        ]
        for sym in builtins:
            self.global_scope.define(sym)

    def enter_scope(self, name: str) -> Scope:
        new_scope = Scope(name=name, parent=self.current_scope)
        self.current_scope = new_scope
        self.all_scopes.append(new_scope)
        return new_scope

    def exit_scope(self) -> None:
        if self.current_scope.parent is not None:
            self.current_scope = self.current_scope.parent

    def define(self, symbol: Symbol) -> None:
        self.current_scope.define(symbol)

    def lookup(self, name: str) -> Symbol | None:
        return self.current_scope.lookup(name)

    def lookup_local(self, name: str) -> Symbol | None:
        return self.current_scope.lookup_local(name)
