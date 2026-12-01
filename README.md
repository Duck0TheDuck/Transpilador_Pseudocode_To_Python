# Transpilador Pseudocódigo a Python

Compilador y transpilador educativo que traduce pseudocódigo estructurado en español (`.psc`) a código Python 3 ejecutable. Incluye analizador léxico, analizador sintáctico con ANTLR 4 y construcción de AST, análisis semántico con tabla de símbolos y generación/ejecución de código Python.

## Información del Curso

- **Materia:** Programación de Sistemas de Base 2
- **Institución:** Universidad Autónoma de Tamaulipas
- **Semestre:** 9°M
- **Profesor:** Muñoz Quintero Dante Adolfo

## Integrantes del Equipo

| Nombre | Matrícula |
| :--- | :--- |
| Posadas Perez Isaac Sayeg | a2213332197 |
| Díaz Rosas Kevin Jesus | a2213332154 |
| Sánchez Morales Sergio Israel | a2213332209 |
| Vega González Jesús Alejandro | a2213339033 |

## Descripción del Lenguaje

El lenguaje es un pseudocódigo imperativo en español con bloques delimitados por palabras clave explícitas (`inicio`/`fin`, `si ... entonces ... fin_si`, `mientras ... hacer ... fin_mientras`, `para ... en ... hacer ... fin_para`, `funcion ... fin_funcion`). Soporta tipos `int`, `float`, `string`, `bool` y `list`, expresiones aritméticas, relacionales y lógicas, así como funciones recursivas y funciones integradas (`rango`, `longitud`, `texto`, `entero`, `flotante`).

**Ejemplo (`.psc`):**

```text
inicio
    funcion factorial(n)
        si n <= 1 entonces
            retornar 1
        sino
            retornar n * factorial(n - 1)
        fin_si
    fin_funcion

    resultado = factorial(5)
    imprimir("Factorial de 5:", resultado)
fin
```

## Fases del Compilador

1. **Lexer** (`src/lexer.py`) — Tokenización y detección de errores léxicos ✅
2. **Parser** (`src/parser.py`, ANTLR 4 + `src/ast_nodes.py`) — Análisis sintáctico y construcción de AST ✅
3. **Análisis Semántico** (`src/semantic_analyzer.py` + `src/symbol_table.py`) — Validación de tipos, alcances y llamadas a funciones ✅
4. **Generación de Código / Ejecución** (`src/codegen.py`) — Transpilación a Python 3 y ejecución opcional ✅

## Cómo Ejecutar

### Requisitos

- Python 3.12+
- Dependencias en `requirements.txt` (`antlr4-python3-runtime==4.13.2`)

### Instalación

```powershell
pip install -r requirements.txt
```

*(Opcional, solo si modificas `grammar/Pseudocodigo.g4` para regenerar el parser ANTLR 4):*

```powershell
cd grammar
java -jar antlr-4.13.2-complete.jar -Dlanguage=Python3 -visitor -o ../src/antlr_gen Pseudocodigo.g4
```

### Compilar, Transpilar y Ejecutar

Puedes pasar cualquier archivo de texto (`.psc` o `.txt`) que contenga pseudocódigo. Si el código pasa todas las fases sin errores, se genera automáticamente su archivo Python equivalente en `output/<nombre>.py`.

```powershell
# Forma más sencilla (Menú interactivo en terminal: elige de la lista o arrastra tu .psc / .txt)
python src/main.py

# Transpilar un archivo (.psc o .txt) directamente y generar output/<nombre>.py automáticamente
python src/main.py tests/valid/factorial.psc

# Transpilar, guardar en output/factorial.py y ejecutar inmediatamente
python src/main.py tests/valid/factorial.psc --run

# Ver todas las fases (tokens, AST anotado, tabla de símbolos, código y ejecución)
python src/main.py tests/valid/complex_program.psc --tokens --ast --symbols --run

# Guardar el código Python generado en otra ruta personalizada
python src/main.py examples/primos.psc -o mi_ruta/primos.py

# Mostrar o ejecutar sin guardar archivo en output/
python src/main.py examples/primos.psc --run --no-save

# Ejecutar toda la suite de pruebas (válidas, inválidas y runtime)
python tests/test_runner.py
```

## Estructura del Proyecto

```text
Transpilador_Pseudocode_To_Python/
├── README.md
├── .gitignore
├── requirements.txt
├── src/
│   ├── main.py                  # Punto de entrada CLI, menú interactivo y pipeline unificado
│   ├── token_type.py            # Enum TokenType
│   ├── tokens.py                # Clase Token y clasificadores
│   ├── lexer.py                 # Analizador léxico (Scanner)
│   ├── parser.py                # Parser ANTLR 4 + ASTBuilder
│   ├── ast_nodes.py             # Definición de nodos del AST
│   ├── symbol_table.py          # Tabla de símbolos y alcances
│   ├── semantic_analyzer.py     # Analizador semántico (2 pasadas)
│   ├── codegen.py               # Generador de código Python 3 y ejecutor
│   ├── errors.py                # Manejo unificado de errores por fase
│   ├── utils.py                 # Formateo de tokens, AST y tabla de símbolos
│   └── antlr_gen/               # Lexer, Parser y Visitor generados por ANTLR 4
├── grammar/
│   ├── Pseudocodigo.g4          # Gramática formal ANTLR 4
│   └── antlr-4.13.2-complete.jar
├── tests/
│   ├── valid/                   # 6 programas válidos (.psc)
│   ├── invalid/                 # 5 programas inválidos por fase (.psc)
│   └── test_runner.py           # Suite de pruebas automatizada
├── docs/
│   ├── design_decisions.md      # Decisiones de diseño y diagramas Mermaid
│   ├── architecture.png         # Diagrama de arquitectura (4 fases)
│   ├── grammar_diagram.png      # Diagrama de producciones de la gramática
│   ├── capturas/                # Evidencia visual de ejecución (MCM de dos números)
└── examples/
    ├── hola_mundo.psc
    ├── primos.psc
    └── estadisticas_lista.psc
```

## Tokens Reconocidos

- **Palabras Reservadas:** `inicio`, `fin`, `si`, `entonces`, `sino_si`, `sino`, `fin_si`, `mientras`, `fin_mientras`, `para`, `en`, `hacer`, `fin_para`, `funcion`, `fin_funcion`, `retornar`, `imprimir`, `leer`
- **Operadores Aritméticos:** `+`, `-`, `*`, `/`, `%`
- **Operadores Relacionales y Asignación:** `=`, `==`, `!=`, `>`, `<`, `>=`, `<=`
- **Operadores Lógicos:** `y`, `o`, `no`
- **Literales y Tipos:** enteros (`LIT_ENTERO`), flotantes (`LIT_FLOTANTE`), cadenas (`LIT_CADENA`), booleanos (`verdadero`, `falso`), identificadores (`ID`)
- **Delimitadores y Comentarios:** `(`, `)`, `[`, `]`, `,` y comentarios `# ...`

## Reportes de Error

El compilador reporta errores con ubicación exacta (`Línea`, `Columna`) y fase en todo el pipeline:

```text
[LEXER] Línea 2, Columna 12: Símbolo desconocido '@'
[PARSER] Línea 2, Columna 15: mismatched input 'si' expecting ')'
[SEMANTIC] Línea 6, Columna 11: La función 'sumar' esperaba 2 argumento(s), pero recibió 1
[SEMANTIC] Línea 9, Columna 16: Operación inválida '+' entre tipos 'int' y 'string'
[RUNTIME] División por cero durante la ejecución
```
