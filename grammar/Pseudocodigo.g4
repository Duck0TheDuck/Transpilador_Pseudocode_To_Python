grammar Pseudocodigo;

// ==========================================
// REGLAS SINTÁCTICAS (PARSER) - Minúsculas
// ==========================================

programa : KW_INICIO instruccion* KW_FIN EOF ;

instruccion : imprimir_stat
            | leer_stat
            | asignacion_arreglo
            | declaracion_var
            | declaracion_funcion
            | llamada_funcion_stat
            | si_stat
            | mientras_stat
            | para_stat
            | retornar_stat ;

imprimir_stat        : KW_IMPRIMIR DEL_PAREN_IZQ argumentos? DEL_PAREN_DER ;
leer_stat            : KW_LEER DEL_PAREN_IZQ ID DEL_PAREN_DER ;
declaracion_var      : ID OP_ASIGNACION expresion ;
asignacion_arreglo   : ID DEL_CORCH_IZQ expresion DEL_CORCH_DER OP_ASIGNACION expresion ;

declaracion_funcion  : KW_FUNCION ID DEL_PAREN_IZQ parametros? DEL_PAREN_DER instruccion* KW_FIN_FUNCION ;
parametros           : ID (DEL_COMA ID)* ;
llamada_funcion_stat : ID DEL_PAREN_IZQ argumentos? DEL_PAREN_DER ;
argumentos           : expresion (DEL_COMA expresion)* ;
retornar_stat        : KW_RETORNAR expresion ;

si_stat : KW_SI expresion KW_ENTONCES instruccion*
          (KW_SINO_SI expresion KW_ENTONCES instruccion*)*
          (KW_SINO instruccion*)?
          KW_FIN_SI ;

mientras_stat : KW_MIENTRAS expresion KW_HACER instruccion* KW_FIN_MIENTRAS ;
para_stat     : KW_PARA ID KW_EN expresion KW_HACER instruccion* KW_FIN_PARA ;

// Jerarquía de operaciones matemáticas, relacionales y lógicas (mayor a menor precedencia)
expresion : OP_RESTA expresion                                                     # ExprNegativo
          | expresion (OP_MULT | OP_DIV | OP_MODULO) expresion                     # ExprMultDivMod
          | expresion (OP_SUMA | OP_RESTA) expresion                               # ExprSumaResta
          | expresion (OP_MAYOR_IG | OP_MENOR_IG | OP_MAYOR | OP_MENOR | OP_IGUAL | OP_DIFERENTE) expresion # ExprRelacional
          | OP_NO expresion                                                        # ExprNo
          | expresion OP_Y expresion                                               # ExprY
          | expresion OP_O expresion                                               # ExprO
          | DEL_PAREN_IZQ expresion DEL_PAREN_DER                                  # ExprParen
          | ID DEL_PAREN_IZQ argumentos? DEL_PAREN_DER                             # ExprLlamadaFunc
          | ID DEL_CORCH_IZQ expresion DEL_CORCH_DER                               # ExprArreglo
          | DEL_CORCH_IZQ argumentos? DEL_CORCH_DER                                # ExprLista
          | ID                                                                     # ExprId
          | LIT_ENTERO                                                             # ExprEntero
          | LIT_FLOTANTE                                                           # ExprFlotante
          | LIT_CADENA                                                             # ExprCadena
          | LIT_VERDADERO                                                          # ExprVerdadero
          | LIT_FALSO                                                              # ExprFalso
          ;

// ==========================================
// REGLAS LÉXICAS (LEXER/TOKENS) - Mayúsculas
// ==========================================

// 1. PALABRAS RESERVADAS, OPERADORES LÓGICOS Y BOOLEANOS (Deben ir antes del ID)
KW_INICIO       : 'inicio' ;
KW_FIN          : 'fin' ;
KW_IMPRIMIR     : 'imprimir' ;
KW_LEER         : 'leer' ;
KW_FUNCION      : 'funcion' ;
KW_FIN_FUNCION  : 'fin_funcion' ;
KW_RETORNAR     : 'retornar' ;
KW_SI           : 'si' ;
KW_ENTONCES     : 'entonces' ;
KW_SINO_SI      : 'sino_si' ;
KW_SINO         : 'sino' ;
KW_FIN_SI       : 'fin_si' ;
KW_MIENTRAS     : 'mientras' ;
KW_FIN_MIENTRAS : 'fin_mientras' ;
KW_PARA         : 'para' ;
KW_EN           : 'en' ;
KW_HACER        : 'hacer' ;
KW_FIN_PARA     : 'fin_para' ;

OP_Y            : 'y' ;
OP_O            : 'o' ;
OP_NO           : 'no' ;

LIT_VERDADERO   : 'verdadero' ;
LIT_FALSO       : 'falso' ;

// 2. LITERALES, OPERADORES Y DELIMITADORES
LIT_CADENA      : '"' ~["\r\n]* '"' ;
LIT_FLOTANTE    : [0-9]+ '.' [0-9]+ ;
LIT_ENTERO      : [0-9]+ ;

OP_IGUAL        : '==' ;
OP_DIFERENTE    : '!=' ;
OP_MAYOR_IG     : '>=' ;
OP_MENOR_IG     : '<=' ;
OP_ASIGNACION   : '=' ;
OP_MAYOR        : '>' ;
OP_MENOR        : '<' ;

OP_SUMA         : '+' ;
OP_RESTA        : '-' ;
OP_MULT         : '*' ;
OP_DIV          : '/' ;
OP_MODULO       : '%' ;

DEL_PAREN_IZQ   : '(' ;
DEL_PAREN_DER   : ')' ;
DEL_CORCH_IZQ   : '[' ;
DEL_CORCH_DER   : ']' ;
DEL_COMA        : ',' ;

ID              : [a-zA-Z_][a-zA-Z0-9_]* ;

// 3. IGNORAR COMENTARIOS Y ESPACIOS
COMMENT         : '#' ~[\r\n]* -> skip ;
WS              : [ \t\r\n]+ -> skip ;
