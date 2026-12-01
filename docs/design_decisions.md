# Decisiones de Diseño — Transpilador Pseudocódigo a Python

# 1. Arquitectura General del Compilador

El transpilador implementa un pipeline clásico de cuatro fases desacopladas, orquestadas desde `src/main.py` mediante `compile_source()` y un recolector unificado de errores (`ErrorCollector` en `src/errors.py`):

```mermaid
flowchart LR
    A["Código Fuente (.psc)"] --> B["Fase 1: Lexer<br/>(src/lexer.py)"]
    B -->|"Lista de Tokens"| C["Fase 2: Parser ANTLR 4<br/>(src/parser.py)"]
    C -->|"AST (src/ast_nodes.py)"| D["Fase 3: Analizador Semántico<br/>(src/semantic_analyzer.py + symbol_table.py)"]
    D -->|"AST Anotado + Tabla de Símbolos"| E["Fase 4: Generador Python<br/>(src/codegen.py)"]
    E -->|"Código Python 3 (.py)"| F["Salida / Ejecución"]
```

# 2. Delimitación de Bloques y Gramática (ANTLR 4)

- Se adoptó la delimitación explícita de bloques mediante palabras reservadas en español (`inicio` / `fin`, `entonces` / `fin_si`, `hacer` / `fin_mientras`, `hacer` / `fin_para`, `fin_funcion`) en lugar de depender de indentación sensible a espacios en la fase sintáctica.
- Esto permite que la gramática formal en [grammar/Pseudocodigo.g4](grammar/Pseudocodigo.g4) sea libre de contexto y compatible directamente con **ANTLR 4.13.2**, manteniendo al mismo tiempo los tokens `TOKEN_INDENT` y `TOKEN_DEDENT` en el escáner manual ([src/lexer.py](src/lexer.py)) para trazabilidad léxica.
- Los operadores lógicos (`y`, `o`, `no`) y literales booleanos (`verdadero`, `falso`) se colocaron antes de la regla `ID` en `Pseudocodigo.g4` y en el diccionario `self.keywords` de `Scanner` para evitar ambigüedad con identificadores.

# 3. Árbol de Producciones de la Gramática

```mermaid
flowchart TD
    P["programa: inicio instruccion* fin EOF"] --> I["instruccion"]
    I --> S1["imprimir_stat"]
    I --> S2["leer_stat"]
    I --> S3["declaracion_var"]
    I --> S4["asignacion_arreglo"]
    I --> S5["declaracion_funcion"]
    I --> S6["llamada_funcion_stat"]
    I --> S7["si_stat (si / sino_si / sino / fin_si)"]
    I --> S8["mientras_stat (mientras ... hacer ... fin_mientras)"]
    I --> S9["para_stat (para ID en expr hacer ... fin_para)"]
    I --> S10["retornar_stat"]
    S3 --> E["expresion"]
    E --> E1["Unario (- , no)"]
    E --> E2["Multiplicativo (* , / , %)"]
    E --> E3["Aditivo (+ , -)"]
    E --> E4["Relacional (<, <=, >, >=, ==, !=)"]
    E --> E5["Lógico (y , o)"]
    E --> E6["Átomos (ID, literales, listas, llamadas, paréntesis)"]
```

# 4. Sistema de Tipos, Alcances y Tabla de Símbolos

- **Dos pasadas en `SemanticAnalyzer`**:
  1. **Pasada 1**: Pre-registra todas las funciones definidas en el módulo global (`FuncDecl`), habilitando recursividad y llamadas sin importar el orden de declaración.
  2. **Pasada 2**: Valida instrucciones, infiere y anota `inferred_type` en cada expresión del AST (`int`, `float`, `string`, `bool`, `list`, `void`, `unknown`).
- **Alcance léxico**: Cada función abre un alcance `funcion:<nombre>` en `SymbolTable`, registrando parámetros y variables locales, mientras mantiene acceso de lectura a variables globales y funciones integradas (`rango`, `longitud`, `texto`, `entero`, `flotante`).
- **Reglas de compatibilidad**:
  - Se permite promoción implícita `int` ↔ `float` en aritmética y comparaciones.
  - Se rechazan operaciones inválidas como `int + string` o condiciones no booleanas.
  - Se verifica consistencia de tipos en `retornar` dentro de una misma función y se prohíbe reasignar o indexar identificadores de función.
  - Llamar a funciones `void` como sentencia independiente (`ExprStmt`) está permitido, pero usarlas dentro de una expresión que espera un valor genera error semántico.

# 5. Manejo Unificado de Errores

Cada fase reporta a través de `ErrorCollector` con formato uniforme:

- `[LEXER] Línea X, Columna Y: ...` (caracteres desconocidos, cadenas sin cerrar).
- `[PARSER] Línea X, Columna Y: ...` (errores sintácticos capturados por `AntlrSyntaxErrorListener` con recuperación de ANTLR para reportar múltiples errores en una sola pasada).
- `[SEMANTIC] Línea X, Columna Y: ...` (variables/funciones no declaradas, aridad incorrecta, errores de tipo, asignación a función).
- `[RUNTIME] ...` (división por cero, índices fuera de rango o excepciones durante `--run`).

# 6. Traducción de Pseudocódigo a Python 3

| Pseudocódigo | Python 3 |
| :--- | :--- |
| `funcion f(a, b) ... fin_funcion` | `def f(a, b):` |
| `si cond entonces ... sino_si ... sino ... fin_si` | `if cond: ... elif ...: ... else:` |
| `mientras cond hacer ... fin_mientras` | `while cond:` |
| `para x en expr hacer ... fin_para` | `for x in expr:` |
| `imprimir(a, b)` / `leer(x)` | `print(a, b)` / `x = input()` |
| `y`, `o`, `no`, `verdadero`, `falso` | `and`, `or`, `not`, `True`, `False` |
| `rango`, `longitud`, `texto`, `entero`, `flotante` | `range`, `len`, `str`, `int`, `float` |
