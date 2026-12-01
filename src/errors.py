"""Manejo centralizado y unificado de errores por fase del compilador."""

from dataclasses import dataclass


@dataclass
class CompilerError:
    """Error detectado en alguna fase del transpilador."""

    phase: str
    message: str
    line: int = 0
    column: int = 0

    def __str__(self) -> str:
        if self.line > 0 and self.column > 0:
            return f"[{self.phase}] Línea {self.line}, Columna {self.column}: {self.message}"
        if self.line > 0:
            return f"[{self.phase}] Línea {self.line}: {self.message}"
        return f"[{self.phase}] {self.message}"


class LexicalError(CompilerError):
    """Error en la fase de análisis léxico."""

    def __init__(self, message: str, line: int = 0, column: int = 0):
        super().__init__(phase="LEXER", message=message, line=line, column=column)


class SyntaxError_(CompilerError):
    """Error en la fase de análisis sintáctico (parser)."""

    def __init__(self, message: str, line: int = 0, column: int = 0):
        super().__init__(phase="PARSER", message=message, line=line, column=column)


class SemanticError(CompilerError):
    """Error en la fase de análisis semántico."""

    def __init__(self, message: str, line: int = 0, column: int = 0):
        super().__init__(phase="SEMANTIC", message=message, line=line, column=column)


class RuntimeError_(CompilerError):
    """Error ocurrido durante la ejecución del programa transpilado."""

    def __init__(self, message: str, line: int = 0, column: int = 0):
        super().__init__(phase="RUNTIME", message=message, line=line, column=column)


class ErrorCollector:
    """Acumulador de errores de todas las fases del compilador."""

    def __init__(self):
        self.errors: list[CompilerError] = []

    def add(self, error: CompilerError) -> None:
        self.errors.append(error)

    def add_lexical(self, message: str, line: int = 0, column: int = 0) -> None:
        self.errors.append(LexicalError(message=message, line=line, column=column))

    def add_syntax(self, message: str, line: int = 0, column: int = 0) -> None:
        self.errors.append(SyntaxError_(message=message, line=line, column=column))

    def add_semantic(self, message: str, line: int = 0, column: int = 0) -> None:
        self.errors.append(SemanticError(message=message, line=line, column=column))

    def add_runtime(self, message: str, line: int = 0, column: int = 0) -> None:
        self.errors.append(RuntimeError_(message=message, line=line, column=column))

    def has_errors(self, phase: str | None = None) -> bool:
        if phase is None:
            return len(self.errors) > 0
        return any(err.phase == phase for err in self.errors)

    def by_phase(self, phase: str) -> list[CompilerError]:
        return [err for err in self.errors if err.phase == phase]

    def format_all(self) -> str:
        return "\n".join(str(err) for err in self.errors)
