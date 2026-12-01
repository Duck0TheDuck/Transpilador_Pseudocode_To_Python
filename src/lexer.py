"""Analizador léxico (Scanner) para pseudocódigo en español."""

import re
from src.errors import ErrorCollector
from src.token_type import TokenType
from src.tokens import Token


class Scanner:
    """Escanea el código fuente y genera la lista de tokens."""

    def __init__(self, source: str, error_collector: ErrorCollector | None = None):
        self.source = source
        self.error_collector = error_collector
        self.tokens: list[Token] = []
        self.linea = 1
        self.columna = 1
        self.posicion = 0
        self.indent_stack = [0]  # Pila para rastrear niveles de espacio

        # Diccionario de Palabras Reservadas (Keywords), Operadores Lógicos y Booleanos
        self.keywords = {
            "si": TokenType.KW_SI,
            "entonces": TokenType.KW_ENTONCES,
            "sino_si": TokenType.KW_SINO_SI,
            "sino": TokenType.KW_SINO,
            "fin_si": TokenType.KW_FIN_SI,
            "mientras": TokenType.KW_MIENTRAS,
            "fin_mientras": TokenType.KW_FIN_MIENTRAS,
            "para": TokenType.KW_PARA,
            "en": TokenType.KW_EN,
            "hacer": TokenType.KW_HACER,
            "fin_para": TokenType.KW_FIN_PARA,
            "funcion": TokenType.KW_FUNCION,
            "fin_funcion": TokenType.KW_FIN_FUNCION,
            "retornar": TokenType.KW_RETORNAR,
            "imprimir": TokenType.KW_IMPRIMIR,
            "leer": TokenType.KW_LEER,
            "inicio": TokenType.KW_INICIO,
            "fin": TokenType.KW_FIN,
            "y": TokenType.OP_Y,
            "o": TokenType.OP_O,
            "no": TokenType.OP_NO,
            "verdadero": TokenType.LIT_VERDADERO,
            "falso": TokenType.LIT_FALSO,
        }

        self._patrones = [
            (TokenType.LIT_CADENA, re.compile(r'"[^"\r\n]*"')),
            (TokenType.LIT_FLOTANTE, re.compile(r'\d+\.\d+')),
            (TokenType.LIT_ENTERO, re.compile(r'\d+')),
            (TokenType.OP_IGUAL, re.compile(r'==')),
            (TokenType.OP_DIFERENTE, re.compile(r'!=')),
            (TokenType.OP_MAYOR_IG, re.compile(r'>=')),
            (TokenType.OP_MENOR_IG, re.compile(r'<=')),
            (TokenType.OP_ASIGNACION, re.compile(r'=')),
            (TokenType.OP_MAYOR, re.compile(r'>')),
            (TokenType.OP_MENOR, re.compile(r'<')),
            (TokenType.OP_SUMA, re.compile(r'\+')),
            (TokenType.OP_RESTA, re.compile(r'-')),
            (TokenType.OP_MULT, re.compile(r'\*')),
            (TokenType.OP_DIV, re.compile(r'/')),
            (TokenType.OP_MODULO, re.compile(r'%')),
            (TokenType.DEL_PAREN_IZQ, re.compile(r'\(')),
            (TokenType.DEL_PAREN_DER, re.compile(r'\)')),
            (TokenType.DEL_CORCH_IZQ, re.compile(r'\[')),
            (TokenType.DEL_CORCH_DER, re.compile(r'\]')),
            (TokenType.DEL_COMA, re.compile(r',')),
            (TokenType.ID, re.compile(r'[a-zA-Z_][a-zA-Z0-9_]*')),
        ]

    def _reportar_error(self, mensaje: str, columna: int) -> None:
        if self.error_collector is not None:
            self.error_collector.add_lexical(mensaje, self.linea, columna)
        else:
            print(f"Error Léxico: {mensaje} en línea {self.linea}, columna {columna}")

    def scan_tokens(self) -> list[Token]:
        """Escanea todo el código fuente línea por línea y devuelve la lista de tokens."""
        lineas = self.source.splitlines()

        for num_linea, contenido in enumerate(lineas, 1):
            self.linea = num_linea
            recortada = contenido.lstrip()
            if not recortada or recortada.startswith("#"):
                continue

            # --- Lógica de Indentación (TOKEN_INDENT / TOKEN_DEDENT) ---
            espacios = len(contenido) - len(recortada)
            if espacios > self.indent_stack[-1]:
                self.indent_stack.append(espacios)
                self.tokens.append(Token(TokenType.TOKEN_INDENT, espacios, self.linea, 1, 0))
            elif espacios < self.indent_stack[-1]:
                while espacios < self.indent_stack[-1]:
                    self.indent_stack.pop()
                    self.tokens.append(Token(TokenType.TOKEN_DEDENT, espacios, self.linea, 1, 0))

            # --- Análisis de la línea (Tokens individuales) ---
            self._procesar_linea(recortada.rstrip(), offset_espacios=espacios)

        # Al final, cerrar todas las indentaciones abiertas y añadir EOF
        while len(self.indent_stack) > 1:
            self.indent_stack.pop()
            self.tokens.append(Token(TokenType.TOKEN_DEDENT, 0, self.linea, 1, 0))

        self.tokens.append(Token(TokenType.TOKEN_EOF, "EOF", self.linea, 1, 0))
        return self.tokens

    def _procesar_linea(self, texto: str, offset_espacios: int = 0) -> None:
        cursor = 0
        while cursor < len(texto):
            if texto[cursor].isspace():
                cursor += 1
                continue

            # Ignorar comentarios de línea fuera de cadenas
            if texto[cursor] == "#":
                break

            # Detectar cadena sin cerrar en la línea actual
            if texto[cursor] == '"' and '"' not in texto[cursor + 1 :]:
                columna_error = offset_espacios + cursor + 1
                lexema = texto[cursor:]
                self._reportar_error("Cadena de texto sin cerrar", columna_error)
                self.tokens.append(
                    Token(TokenType.TOKEN_ERROR, lexema, self.linea, columna_error, cursor)
                )
                break

            match_found = False
            for tipo, regex in self._patrones:
                match = regex.match(texto, cursor)
                if match:
                    valor = match.group(0)
                    if tipo == TokenType.ID and valor in self.keywords:
                        tipo = self.keywords[valor]

                    columna_real = offset_espacios + cursor + 1
                    nuevo_token = Token(tipo, valor, self.linea, columna_real, cursor)
                    self.tokens.append(nuevo_token)
                    cursor = match.end()
                    match_found = True
                    break

            if not match_found:
                columna_error = offset_espacios + cursor + 1
                simbolo = texto[cursor]
                self._reportar_error(f"Símbolo desconocido '{simbolo}'", columna_error)
                self.tokens.append(
                    Token(TokenType.TOKEN_ERROR, simbolo, self.linea, columna_error, cursor)
                )
                cursor += 1
