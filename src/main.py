"""Punto de entrada principal (CLI + menú interactivo) y pipeline del transpilador."""

import argparse
from dataclasses import dataclass
from pathlib import Path
import sys
from typing import Callable

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.ast_nodes import Program
from src.codegen import PythonCodeGenerator, execute_python_code
from src.errors import ErrorCollector
from src.lexer import Scanner
from src.parser import Parser
from src.semantic_analyzer import SemanticAnalyzer
from src.symbol_table import SymbolTable
from src.tokens import Token
from src.utils import format_ast, format_symbol_table, format_tokens

_SOURCE_EXTENSIONS = {".psc", ".txt"}


@dataclass
class CompilationResult:
    """Resultado completo de las fases del compilador/transpilador."""

    tokens: list[Token]
    ast: Program | None
    symbol_table: SymbolTable | None
    python_code: str | None
    errors: ErrorCollector


def compile_source(source: str) -> CompilationResult:
    """Ejecuta el pipeline completo: Lexer -> Parser -> Semántico -> Generación Python."""
    errors = ErrorCollector()

    # Fase 1: Análisis Léxico (Scanner manual del proyecto)
    scanner = Scanner(source, error_collector=errors)
    tokens = scanner.scan_tokens()
    if errors.has_errors("LEXER"):
        return CompilationResult(
            tokens=tokens, ast=None, symbol_table=None, python_code=None, errors=errors
        )

    # Fase 2: Análisis Sintáctico (Parser ANTLR 4 + Construcción de AST)
    parser = Parser()
    ast = parser.parse(source, errors)
    if ast is None or errors.has_errors("PARSER"):
        return CompilationResult(
            tokens=tokens, ast=None, symbol_table=None, python_code=None, errors=errors
        )

    # Fase 3: Análisis Semántico (Validación de tipos, alcances y funciones)
    analyzer = SemanticAnalyzer(errors)
    symbol_table = analyzer.analyze(ast)
    if errors.has_errors("SEMANTIC"):
        return CompilationResult(
            tokens=tokens,
            ast=ast,
            symbol_table=symbol_table,
            python_code=None,
            errors=errors,
        )

    # Fase 4: Generación de Código Python
    codegen = PythonCodeGenerator()
    python_code = codegen.generate(ast)

    return CompilationResult(
        tokens=tokens,
        ast=ast,
        symbol_table=symbol_table,
        python_code=python_code,
        errors=errors,
    )


def clean_user_path(raw: str, root_dir: Path = ROOT_DIR) -> Path:
    """Normaliza una ruta escrita o arrastrada a la terminal (quita & y comillas)."""
    text = raw.strip()
    if text.startswith("& "):
        text = text[2:].strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in {"'", '"'}:
        text = text[1:-1].strip()
    candidate = Path(text)
    if not candidate.is_absolute() and not candidate.exists():
        rel_to_root = root_dir / candidate
        if rel_to_root.exists():
            return rel_to_root
    return candidate


def discover_source_files(root_dir: Path = ROOT_DIR) -> list[tuple[str, list[Path]]]:
    """Descubre archivos .psc y .txt del proyecto agrupados por categoría."""
    groups: list[tuple[str, list[Path]]] = []

    custom_files: list[Path] = []
    input_dir = root_dir / "input"
    if input_dir.is_dir():
        custom_files.extend(
            sorted(
                p for p in input_dir.iterdir()
                if p.is_file() and p.suffix.lower() in _SOURCE_EXTENSIONS
            )
        )
    custom_files.extend(
        sorted(
            p for p in root_dir.iterdir()
            if p.is_file()
            and p.suffix.lower() in _SOURCE_EXTENSIONS
            and p.name.lower() != "requirements.txt"
        )
    )
    if custom_files:
        groups.append(("Tus archivos (.psc / .txt)", custom_files))

    known_dirs = [
        ("Ejemplos del lenguaje (examples/)", root_dir / "examples"),
        ("Pruebas válidas (tests/valid/)", root_dir / "tests" / "valid"),
        ("Pruebas con errores (tests/invalid/)", root_dir / "tests" / "invalid"),
    ]
    for label, directory in known_dirs:
        if directory.is_dir():
            files = sorted(
                p for p in directory.iterdir()
                if p.is_file() and p.suffix.lower() in _SOURCE_EXTENSIONS
            )
            if files:
                groups.append((label, files))

    return groups


def process_file(
    source_path: Path,
    *,
    output: str | None = None,
    show_tokens: bool = False,
    show_ast: bool = False,
    show_symbols: bool = False,
    run: bool = False,
    no_code: bool = False,
    no_save: bool = False,
) -> int:
    """Compila un archivo fuente, muestra las fases solicitadas y guarda/ejecuta el .py."""
    if not source_path.is_file():
        print(f"Error: No se encontró el archivo '{source_path}'", file=sys.stderr)
        return 1

    source = source_path.read_text(encoding="utf-8")
    result = compile_source(source)

    if show_tokens:
        print("=== FASE 1: TOKENS ===")
        print(format_tokens(result.tokens))
        print()

    if show_ast and result.ast is not None:
        print("=== FASE 2 y 3: AST ANOTADO ===")
        print(format_ast(result.ast))
        print()

    if show_symbols and result.symbol_table is not None:
        print("=== FASE 3: TABLA DE SÍMBOLOS ===")
        print(format_symbol_table(result.symbol_table))
        print()

    if result.errors.has_errors():
        print("=== ERRORES DE COMPILACIÓN ===")
        print(result.errors.format_all())
        return 1

    assert result.python_code is not None

    if not no_save:
        out_path = Path(output) if output else (ROOT_DIR / "output" / f"{source_path.stem}.py")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(result.python_code, encoding="utf-8")
        print(f"Código Python guardado en: {out_path}")

    if not no_code:
        print("=== FASE 4: CÓDIGO PYTHON GENERADO ===")
        print(result.python_code, end="")

    if run:
        print("=== EJECUCIÓN ===")
        ok, stdout_text = execute_python_code(result.python_code, result.errors)
        if stdout_text:
            print(stdout_text, end="" if stdout_text.endswith("\n") else "\n")
        if not ok:
            print(result.errors.format_all())
            return 1

    return 0


def _format_rel(path: Path, root_dir: Path = ROOT_DIR) -> str:
    try:
        return str(path.relative_to(root_dir))
    except ValueError:
        return str(path)


def run_interactive_menu(
    input_fn: Callable[[str], str] = input,
    root_dir: Path = ROOT_DIR,
) -> int:
    """Muestra un menú interactivo en terminal para seleccionar y traducir archivos."""
    while True:
        print("\n====================================================")
        print("      TRANSPILADOR DE PSEUDOCÓDIGO A PYTHON")
        print("====================================================")
        groups = discover_source_files(root_dir)
        indexed_files: list[Path] = []

        if groups:
            print("Archivos disponibles para traducir:")
            for label, files in groups:
                print(f"\n  {label}:")
                for file_path in files:
                    indexed_files.append(file_path)
                    idx = len(indexed_files)
                    print(f"    [{idx:>2}] {_format_rel(file_path, root_dir)}")
        else:
            print("No se encontraron archivos .psc o .txt en el proyecto.")

        print("\n  Otras opciones:")
        print("    [R] Escribir o arrastrar la ruta de otro archivo (.psc / .txt)")
        print("    [0] Salir")

        try:
            choice = input_fn("\nElige un número, 'R' o pega/arrastra la ruta de tu archivo: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSaliendo del transpilador.")
            return 0

        if choice == "0" or choice.lower() in {"salir", "q", "exit"}:
            print("Hasta luego.")
            return 0

        selected_path: Path | None = None
        if choice.isdigit():
            idx = int(choice)
            if 1 <= idx <= len(indexed_files):
                selected_path = indexed_files[idx - 1]
            else:
                print(f"Opción fuera de rango. Elige entre 1 y {len(indexed_files)}.")
                continue
        elif choice.lower() == "r":
            try:
                raw_path = input_fn("Pega o arrastra el archivo (.psc / .txt) y presiona Enter: ")
            except (EOFError, KeyboardInterrupt):
                print("\nSaliendo del transpilador.")
                return 0
            selected_path = clean_user_path(raw_path, root_dir)
        elif choice:
            maybe_path = clean_user_path(choice, root_dir)
            if maybe_path.is_file():
                selected_path = maybe_path
            else:
                print(f"Opción o ruta no válida: '{choice}'")
                continue
        else:
            continue

        if selected_path is None or not selected_path.is_file():
            print(f"No se encontró el archivo: '{selected_path}'")
            continue

        print(f"\nArchivo seleccionado: {_format_rel(selected_path, root_dir)}")
        print("¿Qué deseas hacer?")
        print("  [1] Transpilar y guardar en output/<nombre>.py")
        print("  [2] Transpilar, guardar en output/<nombre>.py y ejecutar")
        print("  [3] Mostrar todas las fases (Tokens, AST, Símbolos, Código) y ejecutar")
        print("  [0] Elegir otro archivo")

        try:
            action = input_fn("Elige una acción [1-3, 0 para volver]: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSaliendo del transpilador.")
            return 0

        if action == "0":
            continue
        if action not in {"1", "2", "3"}:
            print("Acción no válida. Selecciona 1, 2, 3 o 0.")
            continue

        print()
        process_file(
            selected_path,
            show_tokens=(action == "3"),
            show_ast=(action == "3"),
            show_symbols=(action == "3"),
            run=(action in {"2", "3"}),
        )

        try:
            again = input_fn("\n¿Deseas traducir otro archivo? (s/n): ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nSaliendo del transpilador.")
            return 0

        if again not in {"s", "si", "sí", "y", "yes"}:
            return 0


def main(argv: list[str] | None = None) -> int:
    cli = argparse.ArgumentParser(
        description=(
            "Transpilador de Pseudocódigo (español) a Python 3. "
            "Si se ejecuta sin argumentos, abre el menú interactivo en terminal."
        )
    )
    cli.add_argument(
        "archivo",
        nargs="?",
        help="Ruta al archivo de texto con pseudocódigo (.psc o .txt). Si se omite, inicia el menú interactivo.",
    )
    cli.add_argument(
        "-o",
        "--output",
        help="Ruta personalizada para guardar el código Python (por defecto: output/<nombre>.py)",
    )
    cli.add_argument("--tokens", action="store_true", help="Mostrar tabla de tokens (Fase 1)")
    cli.add_argument("--ast", action="store_true", help="Mostrar AST anotado (Fases 2 y 3)")
    cli.add_argument("--symbols", action="store_true", help="Mostrar tabla de símbolos (Fase 3)")
    cli.add_argument("--run", action="store_true", help="Ejecutar el código Python generado (Fase 4)")
    cli.add_argument(
        "--no-code",
        action="store_true",
        help="Omitir la impresión del código Python generado en consola",
    )
    cli.add_argument(
        "--no-save",
        action="store_true",
        help="No guardar automáticamente el archivo .py en output/",
    )

    args = cli.parse_args(argv)
    if not args.archivo:
        return run_interactive_menu()

    return process_file(
        clean_user_path(args.archivo),
        output=args.output,
        show_tokens=args.tokens,
        show_ast=args.ast,
        show_symbols=args.symbols,
        run=args.run,
        no_code=args.no_code,
        no_save=args.no_save,
    )


if __name__ == "__main__":
    raise SystemExit(main())
