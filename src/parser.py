"""Analizador sintáctico basado en ANTLR 4 y constructor del AST."""

from antlr4 import CommonTokenStream, InputStream
from antlr4.error.ErrorListener import ErrorListener
from antlr4.tree.Tree import TerminalNode

from src.antlr_gen.PseudocodigoLexer import PseudocodigoLexer
from src.antlr_gen.PseudocodigoParser import PseudocodigoParser
from src.antlr_gen.PseudocodigoVisitor import PseudocodigoVisitor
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


class AntlrSyntaxErrorListener(ErrorListener):
    """Captura los errores sintácticos/léxicos de ANTLR con línea y columna exactas."""

    def __init__(self, error_collector: ErrorCollector):
        super().__init__()
        self.error_collector = error_collector

    def syntaxError(self, recognizer, offendingSymbol, line, column, msg, e):
        self.error_collector.add_syntax(msg, line, column + 1)


def _pos(ctx) -> tuple[int, int]:
    if ctx is not None and getattr(ctx, "start", None) is not None:
        return ctx.start.line, ctx.start.column + 1
    return 0, 0


class ASTBuilder(PseudocodigoVisitor):
    """Convierte el árbol de análisis sintáctico de ANTLR en un AST limpio."""

    def visitPrograma(self, ctx: PseudocodigoParser.ProgramaContext) -> Program:
        line, col = _pos(ctx)
        stmts: list[ASTNode] = []
        for instr_ctx in ctx.instruccion():
            node = self.visit(instr_ctx)
            if node is not None:
                stmts.append(node)
        return Program(statements=stmts, line=line, column=col)

    def visitInstruccion(self, ctx: PseudocodigoParser.InstruccionContext) -> ASTNode | None:
        for child in ctx.getChildren():
            if not isinstance(child, TerminalNode):
                return self.visit(child)
        return None

    def visitImprimir_stat(self, ctx: PseudocodigoParser.Imprimir_statContext) -> PrintStmt:
        line, col = _pos(ctx)
        args = self.visitArgumentos(ctx.argumentos()) if ctx.argumentos() is not None else []
        return PrintStmt(args=args, line=line, column=col)

    def visitLeer_stat(self, ctx: PseudocodigoParser.Leer_statContext) -> ReadStmt:
        line, col = _pos(ctx)
        var_name = ctx.ID().getText() if ctx.ID() is not None else ""
        return ReadStmt(var_name=var_name, line=line, column=col)

    def visitDeclaracion_var(self, ctx: PseudocodigoParser.Declaracion_varContext) -> VarAssign:
        line, col = _pos(ctx)
        name = ctx.ID().getText()
        value = self.visit(ctx.expresion())
        return VarAssign(name=name, value=value, line=line, column=col)

    def visitAsignacion_arreglo(
        self, ctx: PseudocodigoParser.Asignacion_arregloContext
    ) -> ArrayAssign:
        line, col = _pos(ctx)
        name = ctx.ID().getText()
        index = self.visit(ctx.expresion(0))
        value = self.visit(ctx.expresion(1))
        return ArrayAssign(name=name, index=index, value=value, line=line, column=col)

    def visitDeclaracion_funcion(
        self, ctx: PseudocodigoParser.Declaracion_funcionContext
    ) -> FuncDecl:
        line, col = _pos(ctx)
        name = ctx.ID().getText()
        params = self.visitParametros(ctx.parametros()) if ctx.parametros() is not None else []
        stmts = [self.visit(i) for i in ctx.instruccion()]
        body_stmts = [s for s in stmts if s is not None]
        body = Block(statements=body_stmts, line=line, column=col)
        return FuncDecl(name=name, params=params, body=body, line=line, column=col)

    def visitParametros(self, ctx: PseudocodigoParser.ParametrosContext) -> list[str]:
        return [tok.getText() for tok in ctx.ID()]

    def visitLlamada_funcion_stat(
        self, ctx: PseudocodigoParser.Llamada_funcion_statContext
    ) -> ExprStmt:
        line, col = _pos(ctx)
        name = ctx.ID().getText()
        args = self.visitArgumentos(ctx.argumentos()) if ctx.argumentos() is not None else []
        call = FuncCall(name=name, args=args, line=line, column=col)
        return ExprStmt(expr=call, line=line, column=col)

    def visitArgumentos(self, ctx: PseudocodigoParser.ArgumentosContext) -> list[ASTNode]:
        return [self.visit(e) for e in ctx.expresion()]

    def visitRetornar_stat(self, ctx: PseudocodigoParser.Retornar_statContext) -> ReturnStmt:
        line, col = _pos(ctx)
        value = self.visit(ctx.expresion())
        return ReturnStmt(value=value, line=line, column=col)

    def visitSi_stat(self, ctx: PseudocodigoParser.Si_statContext) -> IfStmt:
        line, col = _pos(ctx)
        children = list(ctx.getChildren())

        then_cond: ASTNode | None = None
        then_stmts: list[ASTNode] = []
        elif_branches: list[tuple[ASTNode, Block]] = []
        else_stmts: list[ASTNode] | None = None

        mode = "si"
        current_elif_cond: ASTNode | None = None
        current_elif_stmts: list[ASTNode] = []

        for child in children:
            if isinstance(child, TerminalNode):
                tok_type = child.symbol.type
                if tok_type == PseudocodigoParser.KW_SINO_SI:
                    if mode == "sino_si" and current_elif_cond is not None:
                        elif_branches.append(
                            (
                                current_elif_cond,
                                Block(
                                    statements=current_elif_stmts,
                                    line=current_elif_cond.line,
                                    column=current_elif_cond.column,
                                ),
                            )
                        )
                    mode = "sino_si"
                    current_elif_cond = None
                    current_elif_stmts = []
                elif tok_type == PseudocodigoParser.KW_SINO:
                    if mode == "sino_si" and current_elif_cond is not None:
                        elif_branches.append(
                            (
                                current_elif_cond,
                                Block(
                                    statements=current_elif_stmts,
                                    line=current_elif_cond.line,
                                    column=current_elif_cond.column,
                                ),
                            )
                        )
                    mode = "sino"
                    else_stmts = []
            elif isinstance(child, PseudocodigoParser.ExpresionContext):
                expr_node = self.visit(child)
                if mode == "si":
                    then_cond = expr_node
                elif mode == "sino_si":
                    current_elif_cond = expr_node
            elif isinstance(child, PseudocodigoParser.InstruccionContext):
                stmt_node = self.visit(child)
                if stmt_node is None:
                    continue
                if mode == "si":
                    then_stmts.append(stmt_node)
                elif mode == "sino_si":
                    current_elif_stmts.append(stmt_node)
                elif mode == "sino" and else_stmts is not None:
                    else_stmts.append(stmt_node)

        if mode == "sino_si" and current_elif_cond is not None:
            elif_branches.append(
                (
                    current_elif_cond,
                    Block(
                        statements=current_elif_stmts,
                        line=current_elif_cond.line,
                        column=current_elif_cond.column,
                    ),
                )
            )

        then_block = Block(statements=then_stmts, line=line, column=col)
        else_block = (
            Block(statements=else_stmts, line=line, column=col)
            if else_stmts is not None
            else None
        )
        return IfStmt(
            condition=then_cond,
            then_block=then_block,
            elif_branches=elif_branches,
            else_block=else_block,
            line=line,
            column=col,
        )

    def visitMientras_stat(self, ctx: PseudocodigoParser.Mientras_statContext) -> WhileStmt:
        line, col = _pos(ctx)
        condition = self.visit(ctx.expresion())
        stmts = [s for s in (self.visit(i) for i in ctx.instruccion()) if s is not None]
        body = Block(statements=stmts, line=line, column=col)
        return WhileStmt(condition=condition, body=body, line=line, column=col)

    def visitPara_stat(self, ctx: PseudocodigoParser.Para_statContext) -> ForStmt:
        line, col = _pos(ctx)
        var_name = ctx.ID().getText()
        iterable = self.visit(ctx.expresion())
        stmts = [s for s in (self.visit(i) for i in ctx.instruccion()) if s is not None]
        body = Block(statements=stmts, line=line, column=col)
        return ForStmt(var_name=var_name, iterable=iterable, body=body, line=line, column=col)

    def visitExprNegativo(self, ctx: PseudocodigoParser.ExprNegativoContext) -> UnaryOp:
        line, col = _pos(ctx)
        return UnaryOp(operator="-", operand=self.visit(ctx.expresion()), line=line, column=col)

    def visitExprMultDivMod(self, ctx: PseudocodigoParser.ExprMultDivModContext) -> BinaryOp:
        line, col = _pos(ctx)
        op = ctx.getChild(1).getText()
        return BinaryOp(
            operator=op,
            left=self.visit(ctx.expresion(0)),
            right=self.visit(ctx.expresion(1)),
            line=line,
            column=col,
        )

    def visitExprSumaResta(self, ctx: PseudocodigoParser.ExprSumaRestaContext) -> BinaryOp:
        line, col = _pos(ctx)
        op = ctx.getChild(1).getText()
        return BinaryOp(
            operator=op,
            left=self.visit(ctx.expresion(0)),
            right=self.visit(ctx.expresion(1)),
            line=line,
            column=col,
        )

    def visitExprRelacional(self, ctx: PseudocodigoParser.ExprRelacionalContext) -> BinaryOp:
        line, col = _pos(ctx)
        op = ctx.getChild(1).getText()
        return BinaryOp(
            operator=op,
            left=self.visit(ctx.expresion(0)),
            right=self.visit(ctx.expresion(1)),
            line=line,
            column=col,
        )

    def visitExprNo(self, ctx: PseudocodigoParser.ExprNoContext) -> UnaryOp:
        line, col = _pos(ctx)
        return UnaryOp(operator="no", operand=self.visit(ctx.expresion()), line=line, column=col)

    def visitExprY(self, ctx: PseudocodigoParser.ExprYContext) -> BinaryOp:
        line, col = _pos(ctx)
        return BinaryOp(
            operator="y",
            left=self.visit(ctx.expresion(0)),
            right=self.visit(ctx.expresion(1)),
            line=line,
            column=col,
        )

    def visitExprO(self, ctx: PseudocodigoParser.ExprOContext) -> BinaryOp:
        line, col = _pos(ctx)
        return BinaryOp(
            operator="o",
            left=self.visit(ctx.expresion(0)),
            right=self.visit(ctx.expresion(1)),
            line=line,
            column=col,
        )

    def visitExprParen(self, ctx: PseudocodigoParser.ExprParenContext) -> ASTNode:
        return self.visit(ctx.expresion())

    def visitExprLlamadaFunc(self, ctx: PseudocodigoParser.ExprLlamadaFuncContext) -> FuncCall:
        line, col = _pos(ctx)
        name = ctx.ID().getText()
        args = self.visitArgumentos(ctx.argumentos()) if ctx.argumentos() is not None else []
        return FuncCall(name=name, args=args, line=line, column=col)

    def visitExprArreglo(self, ctx: PseudocodigoParser.ExprArregloContext) -> ArrayAccess:
        line, col = _pos(ctx)
        name = ctx.ID().getText()
        index = self.visit(ctx.expresion())
        return ArrayAccess(name=name, index=index, line=line, column=col)

    def visitExprLista(self, ctx: PseudocodigoParser.ExprListaContext) -> ListLiteral:
        line, col = _pos(ctx)
        elems = self.visitArgumentos(ctx.argumentos()) if ctx.argumentos() is not None else []
        return ListLiteral(elements=elems, line=line, column=col)

    def visitExprId(self, ctx: PseudocodigoParser.ExprIdContext) -> Identifier:
        line, col = _pos(ctx)
        return Identifier(name=ctx.ID().getText(), line=line, column=col)

    def visitExprEntero(self, ctx: PseudocodigoParser.ExprEnteroContext) -> Literal:
        line, col = _pos(ctx)
        return Literal(value=int(ctx.LIT_ENTERO().getText()), literal_type="int", line=line, column=col)

    def visitExprFlotante(self, ctx: PseudocodigoParser.ExprFlotanteContext) -> Literal:
        line, col = _pos(ctx)
        return Literal(
            value=float(ctx.LIT_FLOTANTE().getText()), literal_type="float", line=line, column=col
        )

    def visitExprCadena(self, ctx: PseudocodigoParser.ExprCadenaContext) -> Literal:
        line, col = _pos(ctx)
        return Literal(value=ctx.LIT_CADENA().getText(), literal_type="string", line=line, column=col)

    def visitExprVerdadero(self, ctx: PseudocodigoParser.ExprVerdaderoContext) -> Literal:
        line, col = _pos(ctx)
        return Literal(value=True, literal_type="bool", line=line, column=col)

    def visitExprFalso(self, ctx: PseudocodigoParser.ExprFalsoContext) -> Literal:
        line, col = _pos(ctx)
        return Literal(value=False, literal_type="bool", line=line, column=col)


class Parser:
    """Ejecuta el análisis sintáctico con ANTLR 4 y construye el AST."""

    def parse(self, source: str, error_collector: ErrorCollector) -> Program | None:
        input_stream = InputStream(source)
        antlr_lexer = PseudocodigoLexer(input_stream)
        antlr_lexer.removeErrorListeners()
        listener = AntlrSyntaxErrorListener(error_collector)
        antlr_lexer.addErrorListener(listener)

        token_stream = CommonTokenStream(antlr_lexer)
        antlr_parser = PseudocodigoParser(token_stream)
        antlr_parser.removeErrorListeners()
        antlr_parser.addErrorListener(listener)

        tree = antlr_parser.programa()
        if error_collector.has_errors("PARSER"):
            return None

        return ASTBuilder().visitPrograma(tree)
