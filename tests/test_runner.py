"""Suite de pruebas automatizada para todas las fases del transpilador."""

import contextlib
import io
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.codegen import execute_python_code
from src.main import (
    clean_user_path,
    compile_source,
    discover_source_files,
    main as cli_main,
    run_interactive_menu,
)

TESTS_DIR = Path(__file__).resolve().parent
VALID_DIR = TESTS_DIR / "valid"
INVALID_DIR = TESTS_DIR / "invalid"

EXPECTED_VALID_OUTPUTS = {
    "factorial.psc": "Factorial de 5: 120\n",
    "fibonacci.psc": "0\n1\n1\n2\n3\n5\n8\n",
    "conditionals.psc": "Puede conducir\nAprobado categoria completa\n",
    "functions.psc": "Hola Equipo\nTotal: 26\n",
    "strings_and_lists.psc": "Hola Python\nLongitud: 3\nElemento 1: 25\nSuma: 65\n",
    "complex_program.psc": "Total procesado: 43\n",
}

EXPECTED_INVALID_PHASES = {
    "lexical_errors.psc": ("LEXER", 2),
    "syntax_errors.psc": ("PARSER", 2),
    "semantic_errors.psc": ("SEMANTIC", 3),
    "type_errors.psc": ("SEMANTIC", 2),
    "undefined_variables.psc": ("SEMANTIC", 3),
}


def run_all_tests() -> int:
    passed = 0
    failed = 0

    print("=== PRUEBAS VÁLIDAS ===")
    for path in sorted(VALID_DIR.glob("*.psc")):
        source = path.read_text(encoding="utf-8")
        result = compile_source(source)
        if result.errors.has_errors() or result.python_code is None:
            print(f"[FAIL] {path.name}: errores inesperados:\n{result.errors.format_all()}")
            failed += 1
            continue

        ok, stdout_text = execute_python_code(result.python_code, result.errors)
        if not ok:
            print(f"[FAIL] {path.name}: error de ejecución:\n{result.errors.format_all()}")
            failed += 1
            continue

        expected = EXPECTED_VALID_OUTPUTS.get(path.name)
        if expected is not None and stdout_text != expected:
            print(
                f"[FAIL] {path.name}: salida distinta.\n"
                f"  Esperada: {expected!r}\n  Obtenida: {stdout_text!r}"
            )
            failed += 1
            continue

        print(f"[PASS] {path.name}")
        passed += 1

    print("\n=== PRUEBAS INVÁLIDAS (DETECCIÓN DE ERRORES) ===")
    for path in sorted(INVALID_DIR.glob("*.psc")):
        source = path.read_text(encoding="utf-8")
        result = compile_source(source)
        expected_phase, min_count = EXPECTED_INVALID_PHASES[path.name]
        phase_errors = result.errors.by_phase(expected_phase)

        if len(phase_errors) < min_count:
            print(
                f"[FAIL] {path.name}: se esperaban al menos {min_count} errores en {expected_phase}, "
                f"pero se encontraron {len(phase_errors)}.\n{result.errors.format_all()}"
            )
            failed += 1
            continue

        print(f"[PASS] {path.name} ({len(phase_errors)} error(es) en {expected_phase})")
        passed += 1

    print("\n=== PRUEBAS UNITARIAS ADICIONALES ===")
    # 1. Transpilación de leer(x) -> x = input()
    leer_src = "inicio\n    leer(nombre)\n    imprimir(nombre)\nfin\n"
    leer_res = compile_source(leer_src)
    if (
        not leer_res.errors.has_errors()
        and leer_res.python_code is not None
        and "nombre = input()" in leer_res.python_code
    ):
        print("[PASS] transpilacion_leer")
        passed += 1
    else:
        print("[FAIL] transpilacion_leer")
        failed += 1

    # 2. Error en tiempo de ejecución: división por cero
    div0_src = "inicio\n    x = 10 / 0\n    imprimir(x)\nfin\n"
    div0_res = compile_source(div0_src)
    if not div0_res.errors.has_errors() and div0_res.python_code is not None:
        ok, _ = execute_python_code(div0_res.python_code, div0_res.errors)
        if not ok and div0_res.errors.has_errors("RUNTIME"):
            print("[PASS] runtime_division_por_cero")
            passed += 1
        else:
            print("[FAIL] runtime_division_por_cero: no se detectó error RUNTIME")
            failed += 1
    else:
        print("[FAIL] runtime_division_por_cero: falló compilación previa")
        failed += 1

    # 3. Cadena sin cerrar en el lexer
    unclosed_src = 'inicio\n    texto = "hola sin cerrar\nfin\n'
    unclosed_res = compile_source(unclosed_src)
    if unclosed_res.errors.has_errors("LEXER"):
        print("[PASS] lexer_cadena_sin_cerrar")
        passed += 1
    else:
        print("[FAIL] lexer_cadena_sin_cerrar")
        failed += 1

    # 4. CLI genera automáticamente output/<nombre>.py cuando es válido
    out_factorial = ROOT_DIR / "output" / "factorial.py"
    if out_factorial.exists():
        out_factorial.unlink()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exit_code = cli_main([str(VALID_DIR / "factorial.psc"), "--no-code"])
    if (
        exit_code == 0
        and out_factorial.is_file()
        and "def factorial(n):" in out_factorial.read_text(encoding="utf-8")
    ):
        print("[PASS] cli_genera_archivo_en_output")
        passed += 1
    else:
        print("[FAIL] cli_genera_archivo_en_output")
        failed += 1
    if out_factorial.exists():
        out_factorial.unlink()

    # 5. CLI no genera archivo en output/ si el archivo tiene errores
    out_invalid = ROOT_DIR / "output" / "type_errors.py"
    if out_invalid.exists():
        out_invalid.unlink()
    buf_err = io.StringIO()
    with contextlib.redirect_stdout(buf_err):
        exit_err = cli_main([str(INVALID_DIR / "type_errors.psc")])
    if exit_err == 1 and not out_invalid.exists():
        print("[PASS] cli_no_genera_archivo_si_invalido")
        passed += 1
    else:
        print("[FAIL] cli_no_genera_archivo_si_invalido")
        failed += 1

    # 6. Ejecución con input_fn personalizado (para soporte de leer en GUI)
    leer_run_src = 'inicio\n    leer(nombre)\n    imprimir("Hola", nombre)\nfin\n'
    leer_run_res = compile_source(leer_run_src)
    if not leer_run_res.errors.has_errors() and leer_run_res.python_code is not None:
        ok, out_txt = execute_python_code(
            leer_run_res.python_code,
            leer_run_res.errors,
            input_fn=lambda *_: "Dante",
        )
        if ok and out_txt == "Hola Dante\n":
            print("[PASS] runtime_leer_con_input_fn")
            passed += 1
        else:
            print(f"[FAIL] runtime_leer_con_input_fn: ok={ok}, out={out_txt!r}")
            failed += 1
    else:
        print("[FAIL] runtime_leer_con_input_fn: error de compilación")
        failed += 1

    # 7. Menú interactivo en terminal y limpieza de rutas arrastradas
    out_hola = ROOT_DIR / "output" / "hola_mundo.py"
    if out_hola.exists():
        out_hola.unlink()
    try:
        hola_path = ROOT_DIR / "examples" / "hola_mundo.psc"
        assert clean_user_path(f'"{hola_path}"') == hola_path
        assert clean_user_path(f"& '{hola_path}'") == hola_path
        groups = discover_source_files(ROOT_DIR)
        discovered_names = {p.name for _, files in groups for p in files}
        assert "primos.psc" in discovered_names and "factorial.psc" in discovered_names

        # Simular arrastrar ruta con comillas, elegir acción 2 (transpilar+ejecutar) y salir
        inputs = iter([f'"{hola_path}"', "2", "n"])
        menu_buf = io.StringIO()
        with contextlib.redirect_stdout(menu_buf):
            menu_code = run_interactive_menu(input_fn=lambda _: next(inputs))
        menu_out = menu_buf.getvalue()

        if (
            menu_code == 0
            and out_hola.is_file()
            and "Hola mundo desde Pseudocódigo en español" in menu_out
        ):
            print("[PASS] cli_menu_interactivo")
            passed += 1
        else:
            print(f"[FAIL] cli_menu_interactivo: code={menu_code}")
            failed += 1
    except Exception as exc:
        print(f"[FAIL] cli_menu_interactivo: {exc}")
        failed += 1
    finally:
        if out_hola.exists():
            out_hola.unlink()

    total = passed + failed
    print(f"\nResumen: {passed}/{total} pruebas exitosas, {failed} fallida(s).")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(run_all_tests())
