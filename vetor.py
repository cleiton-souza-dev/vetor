#!/usr/bin/env python3
"""
Vetor v0.5 — uma linguagem de programação própria e bilíngue
(português e inglês, intercambiáveis no mesmo programa), para criar
o sistema completo: frontend (telas) + backend + banco, num arquivo
só, e para quem está aprendendo. / Vetor v0.5 — a bilingual
programming language (Portuguese and English, interchangeable in the
same program) for building the complete system: frontend + backend +
database, in a single file.

Uso:
    python3 vetor.py exemplos/ola.vt
    python3 vetor.py exemplos/backend.vt
    python3 vetor.py exemplos/api-completa.vt
    python3 vetor.py exemplos/loja.vt      (tela + API + banco juntos)

Implementação: interpretador em Python puro (lexer + parser + avaliador),
sem dependências externas. Servidor HTTP, banco SQLite, hash de senha e
concorrência usam só a biblioteca padrão do Python por baixo. As telas
(pagina { ... }) são compiladas para HTML/CSS/JavaScript e servidas
pelo próprio servidor da Vetor.
"""

import base64
import hashlib
import hmac
import html
import json
import math
import mimetypes
import os
import queue
import random
import re
import secrets
import shutil
import sqlite3
import sys
import struct
import threading
import time
import zlib
import urllib.error
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, unquote, urlparse

VERSAO = "0.5.0"

# Idioma das mensagens de erro: "pt" (padrão) ou "en".
# Detectado do arquivo (diretiva // idioma: en / // language: en
# ou idioma predominante das palavras-chave) em rodar_codigo().
IDIOMA = "pt"


# ---------------------------------------------------------------------------
# Erros
# ---------------------------------------------------------------------------

# Tradução das mensagens de erro mais comuns para inglês (v0.5 bilíngue).
# As mensagens nascem em português; quando IDIOMA == "en", são traduzidas
# por padrões, sempre mantendo o número da linha.
_TRADUCOES_ERRO = [
    (r"a variável '(.+?)' não existe \(criou com 'var (.+?) = \.\.\.'\?\)",
     r"variable '\1' does not exist (did you create it with 'var \2 = ...'?)"),
    (r"resto de divisão por zero não existe", "modulo by zero does not exist"),
    (r"divisão por zero não existe", "division by zero does not exist"),
    (r"divisão por zero", "division by zero"),
    (r"texto sem fechar as aspas", "unterminated string (missing closing quote)"),
    (r"caractere que não conheço: '(.+?)'", r"unknown character: '\1'"),
    (r"não entendi o que vem aqui: (.+)", r"I did not understand what comes here: \1"),
    (r"o fim do arquivo", "the end of the file"),
    (r"esperava '(.+?)' para abrir o bloco, mas achei (.+)",
     r"expected '\1' to open the block, but found \2"),
    (r"esperava '(.+?)' para fechar o bloco, mas achei (.+)",
     r"expected '\1' to close the block, but found \2"),
    (r"esperava (.+), mas achei (.+)", r"expected \1, but found \2"),
    (r"depois de 'var' vem o nome da variável", "after 'var' comes the variable name"),
    (r"depois de 'funcao' vem o nome da função", "after 'function' comes the function name"),
    (r"depois de ':' vem o tipo \(numero, texto, booleano, lista, mapa\)",
     "after ':' comes the type (number, string, boolean, list, map)"),
    (r"tipo '(.+?)' não conheço; use numero, texto, booleano, lista, mapa, nulo ou qualquer",
     r"unknown type '\1'; use number, string, boolean, list, map, null or any"),
    (r"foi declarada como (.+?), mas recebeu (.+)",
     r"was declared as \1, but received \2"),
    (r"a variável '(.+?)'", r"variable '\1'"),
    (r"o parâmetro '(.+?)'", r"parameter '\1'"),
    (r"o retorno de '(.+?)'", r"the return value of '\1'"),
    (r"(.+?)\(\) espera (\d+) valor\(es\), mas recebeu (\d+)",
     r"\1() expects \2 value(s), but received \3"),
    (r"'retorna' só pode ser usado dentro de uma função",
     "'return' can only be used inside a function"),
    (r"não achei o arquivo para importar: '(.+?)'",
     r"could not find the file to import: '\1'"),
    (r"não consegui ler '(.+?)' para importar: (.+)",
     r"could not read '\1' to import: \2"),
    (r"é comando de tela e só pode ser usado dentro de pagina",
     "is a screen command and can only be used inside page"),
    (r"comando de tela desconhecido: (.+)", r"unknown screen command: \1"),
    (r"'pagina' não pode ficar dentro de outra pagina",
     "'page' cannot be inside another page"),
    (r"só dá para guardar valor numa variável, num item de lista ou num campo",
     "you can only assign to a variable, a list item or a field"),
    (r"depois do bloco de 'tenta' vem 'pega erro \{ \.\.\. \}'",
     "after the 'try' block comes 'catch error { ... }'"),
    (r"depois de 'tenta' vem 'pega erro \{ \.\.\. \}', mas achei '(.+?)'",
     r"after 'try' comes 'catch error { ... }', but found '\1'"),
    (r"depois de 'pega' vem o nome do erro, ex\.: pega erro",
     "after 'catch' comes the error name, e.g.: catch error"),
    (r"depois de 'para' vem o nome da variável", "after 'for' comes the variable name"),
    (r"esperava 'em' \(exemplo: para item em lista\)",
     "expected 'in' (example: for item in list)"),
    (r"depois de 'rota' vem o método \(GET, POST\.\.\.\)",
     "after 'route' comes the method (GET, POST...)"),
    (r'a chave do mapa é um texto, ex\.: \{"nome": "Cleiton"\}',
     'a map key is a string, e.g.: {"name": "Cleiton"}'),
    (r"esperava ':' entre a chave e o valor do mapa",
     "expected ':' between the map key and value"),
    (r"não consegui transformar '(.+?)' em número",
     r"could not convert '\1' to a number"),
    (r"índice (.+?) fora da lista \(a lista tem (\d+) item\(ns\)\)",
     r"index \1 out of range (the list has \2 item(s))"),
    (r"o campo '(.+?)' não existe neste mapa", r"field '\1' does not exist in this map"),
    (r"não dá para (somar|subtrair|multiplicar|dividir|comparar) (.+?) com (.+)",
     r"cannot combine \2 with \3 using that operation"),
    (r"isso não é uma função, é (.+?); só função se chama com \(\)",
     r"that is not a function, it is a \1; only functions are called with ()"),
    (r"mas achei", "but found"),
    (r"esperava", "expected"),
]


def traduzir_erro(mensagem):
    """Traduz uma mensagem de erro do português para inglês (padrões)."""
    if IDIOMA != "en":
        return mensagem
    for padrao, substituto in _TRADUCOES_ERRO:
        mensagem = re.sub(padrao, substituto, mensagem)
    if "was declared as" in mensagem:
        for pt, en in (("numero", "number"), ("texto", "string"),
                       ("booleano", "boolean"), ("lista", "list"),
                       ("mapa", "map"), ("nulo", "null")):
            mensagem = re.sub(r"\b" + pt + r"\b", en, mensagem)
    return mensagem


class ErroVetor(Exception):
    """Erro da linguagem, com mensagem no idioma do programa e linha."""

    def __init__(self, mensagem, linha=None):
        self.mensagem = traduzir_erro(mensagem)
        self.linha = linha
        if IDIOMA == "en":
            prefixo = f"Error on line {linha}" if linha else "Error"
        else:
            prefixo = f"Erro na linha {linha}" if linha else "Erro"
        super().__init__(f"{prefixo}: {self.mensagem}")


class Retorno(Exception):
    def __init__(self, valor):
        self.valor = valor


class Resposta(Exception):
    def __init__(self, conteudo, tipo_conteudo, status=200):
        self.conteudo = conteudo
        self.tipo_conteudo = tipo_conteudo
        self.status = status


class Lancamento(Exception):
    """Erro lançado pelo programa com 'lanca', capturado por 'tenta/pega'."""

    def __init__(self, valor, linha=None):
        self.valor = valor
        self.linha = linha
        super().__init__(formatar(valor) if "formatar" in globals() else str(valor))


class Canal:
    """Canal de comunicação entre tarefas, no espírito dos canais do Go."""

    def __init__(self):
        self.fila = queue.Queue()


# ---------------------------------------------------------------------------
# Lexer — transforma o texto do programa em tokens
# ---------------------------------------------------------------------------

PALAVRAS_CHAVE = {
    "var", "funcao", "retorna", "se", "senao", "enquanto", "para", "em",
    "verdadeiro", "falso", "nulo", "e", "ou", "nao",
    "rota", "responde", "responde_json",
    "tarefa", "tenta", "lanca", "importa",
    "pagina",
}

# v0.5 bilíngue: palavras-chave em inglês, equivalentes e intercambiáveis
# com as de português no mesmo programa (function = funcao, if = se...).
PALAVRAS_CHAVE_EN = {
    "function": "funcao", "fn": "funcao", "return": "retorna",
    "if": "se", "else": "senao", "while": "enquanto",
    "for": "para", "in": "em",
    "true": "verdadeiro", "false": "falso", "null": "nulo",
    "and": "e", "or": "ou", "not": "nao",
    "route": "rota", "respond": "responde", "respond_json": "responde_json",
    "task": "tarefa", "try": "tenta", "throw": "lanca",
    "import": "importa", "page": "pagina",
}

# Comandos de tela, válidos só dentro de pagina { ... }.
# São lidos pelo nome (como 'pega'), para não roubar nomes do programa.
COMANDOS_TELA = {
    "titulo", "subtitulo", "texto", "botao", "campo", "cartao", "linha",
    "imagem", "link", "estado", "ao_abrir",
}

# Comandos de tela em inglês -> nome canônico em português.
COMANDOS_TELA_EN = {
    "title": "titulo", "subtitle": "subtitulo", "text": "texto",
    "button": "botao", "field": "campo", "input": "campo",
    "card": "cartao", "row": "linha", "image": "imagem",
    "state": "estado", "on_open": "ao_abrir",
}
COMANDOS_TELA = COMANDOS_TELA | set(COMANDOS_TELA_EN)

# Tipos em inglês -> nome canônico em português.
TIPOS_EN = {
    "number": "numero", "string": "texto", "boolean": "booleano",
    "list": "lista", "map": "mapa", "any": "qualquer",
}

TIPOS_CONHECIDOS = {"numero", "texto", "booleano", "lista", "mapa", "nulo", "qualquer"}


class Token:
    __slots__ = ("tipo", "valor", "linha")

    def __init__(self, tipo, valor, linha):
        self.tipo = tipo
        self.valor = valor
        self.linha = linha

    def __repr__(self):
        return f"Token({self.tipo}, {self.valor!r}, linha {self.linha})"


def tokenizar(codigo):
    tokens = []
    i = 0
    linha = 1
    n = len(codigo)

    while i < n:
        c = codigo[i]

        if c == "\n":
            linha += 1
            i += 1
            continue
        if c in " \t\r":
            i += 1
            continue

        # Comentários: // até o fim da linha, ou # até o fim da linha
        if codigo.startswith("//", i) or c == "#":
            while i < n and codigo[i] != "\n":
                i += 1
            continue

        # Números: 42 ou 3.14
        if c.isdigit():
            inicio = i
            while i < n and codigo[i].isdigit():
                i += 1
            if i < n and codigo[i] == "." and i + 1 < n and codigo[i + 1].isdigit():
                i += 1
                while i < n and codigo[i].isdigit():
                    i += 1
                tokens.append(Token("NUMERO", float(codigo[inicio:i]), linha))
            else:
                tokens.append(Token("NUMERO", int(codigo[inicio:i]), linha))
            continue

        # Textos: "olá" ou 'olá'
        if c in "\"'":
            aspas = c
            linha_inicio = linha
            i += 1
            partes = []
            fechou = False
            while i < n:
                ch = codigo[i]
                if ch == aspas:
                    fechou = True
                    i += 1
                    break
                if ch == "\n":
                    break
                if ch == "\\" and i + 1 < n:
                    esc = codigo[i + 1]
                    partes.append({"n": "\n", "t": "\t", "r": "\r", "\\": "\\",
                                   '"': '"', "'": "'"}.get(esc, esc))
                    i += 2
                    continue
                partes.append(ch)
                i += 1
            if not fechou:
                raise ErroVetor(
                    "texto sem fechar as aspas", linha_inicio)
            tokens.append(Token("TEXTO", "".join(partes), linha_inicio))
            continue

        # Nomes e palavras-chave (aceita acentos: função, nome, preço...)
        if c.isalpha() or c == "_":
            inicio = i
            while i < n and (codigo[i].isalnum() or codigo[i] == "_"):
                i += 1
            palavra = codigo[inicio:i]
            if palavra in PALAVRAS_CHAVE:
                tokens.append(Token(palavra.upper(), palavra, linha))
            elif palavra in PALAVRAS_CHAVE_EN:
                canonica = PALAVRAS_CHAVE_EN[palavra]
                tokens.append(Token(canonica.upper(), palavra, linha))
            else:
                tokens.append(Token("NOME", palavra, linha))
            continue

        # Símbolos de dois caracteres
        dois = codigo[i:i + 2]
        if dois in ("==", "!=", "<=", ">="):
            tokens.append(Token(dois, dois, linha))
            i += 2
            continue

        # Símbolos de um caractere
        if c in "+-*/%(){}[],:=<>.;":
            tokens.append(Token(c, c, linha))
            i += 1
            continue

        raise ErroVetor(f"caractere que não conheço: '{c}'", linha)

    tokens.append(Token("FIM", None, linha))
    return tokens


# ---------------------------------------------------------------------------
# Parser — transforma tokens numa árvore de comandos (AST)
# Cada nó é uma tupla: (tipo, ..., linha)
# ---------------------------------------------------------------------------

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.contexto_pagina = 0  # > 0 dentro de pagina { ... }

    def atual(self):
        return self.tokens[self.pos]

    def espiar(self, distancia=1):
        idx = min(self.pos + distancia, len(self.tokens) - 1)
        return self.tokens[idx]

    def avancar(self):
        tok = self.tokens[self.pos]
        if tok.tipo != "FIM":
            self.pos += 1
        return tok

    def verificar(self, *tipos):
        return self.atual().tipo in tipos

    def aceitar(self, *tipos):
        if self.verificar(*tipos):
            return self.avancar()
        return None

    def esperar(self, tipo, mensagem):
        if self.verificar(tipo):
            return self.avancar()
        tok = self.atual()
        achado = "o fim do arquivo" if tok.tipo == "FIM" else f"'{tok.valor}'"
        raise ErroVetor(f"{mensagem}, mas achei {achado}", tok.linha)

    # ---- programa e blocos ----

    def analisar_programa(self):
        comandos = []
        while not self.verificar("FIM"):
            comandos.append(self.comando())
        return comandos

    def bloco(self):
        self.esperar("{", "esperava '{' para abrir o bloco")
        comandos = []
        while not self.verificar("}", "FIM"):
            comandos.append(self.comando())
        self.esperar("}", "esperava '}' para fechar o bloco")
        return comandos

    def bloco_pagina(self):
        """Bloco de tela: comandos como titulo/botao valem aqui dentro."""
        self.contexto_pagina += 1
        try:
            return self.bloco()
        finally:
            self.contexto_pagina -= 1

    def bloco_codigo(self):
        """Bloco de código comum (clique, ao_abrir, função): sem tela."""
        salvo = self.contexto_pagina
        self.contexto_pagina = 0
        try:
            return self.bloco()
        finally:
            self.contexto_pagina = salvo

    def tipo_opcional(self):
        """Lê ': numero' depois de variável/parâmetro/função, se houver."""
        if not self.aceitar(":"):
            return None
        if self.verificar("NULO"):  # : nulo / : null
            self.avancar()
            return "nulo"
        tok = self.esperar(
            "NOME", "depois de ':' vem o tipo (numero, texto, booleano, lista, mapa)")
        tipo = TIPOS_EN.get(tok.valor, tok.valor)
        if tipo not in TIPOS_CONHECIDOS:
            raise ErroVetor(
                f"tipo '{tok.valor}' não conheço; use numero, texto, "
                f"booleano, lista, mapa, nulo ou qualquer", tok.linha)
        return tipo

    # ---- comandos ----

    def comando(self):
        tok = self.atual()

        if self.aceitar(";"):
            return ("vazio", tok.linha)

        if self.aceitar("VAR"):
            nome = self.esperar("NOME", "depois de 'var' vem o nome da variável")
            tipo_declarado = self.tipo_opcional()
            if self.aceitar("="):
                valor = self.expressao()
            else:
                valor = ("nulo", tok.linha)
            return ("var", nome.valor, valor, tipo_declarado, tok.linha)

        if self.aceitar("FUNCAO"):
            nome = self.esperar("NOME", "depois de 'funcao' vem o nome da função")
            self.esperar("(", "esperava '(' depois do nome da função")
            parametros = []  # lista de (nome, tipo_ou_None)
            if not self.verificar(")"):
                while True:
                    param = self.esperar("NOME", "esperava o nome do parâmetro")
                    parametros.append((param.valor, self.tipo_opcional()))
                    if not self.aceitar(","):
                        break
            self.esperar(")", "esperava ')' fechando os parâmetros")
            tipo_retorno = self.tipo_opcional()
            corpo = self.bloco_codigo()
            return ("funcao", nome.valor, parametros, tipo_retorno, corpo, tok.linha)

        if self.aceitar("TAREFA"):
            corpo = self.bloco_codigo()
            return ("tarefa", corpo, tok.linha)

        if self.aceitar("TENTA"):
            corpo = self.bloco()
            # 'pega' também é função embutida, então aqui é lido como nome.
            palavra = self.esperar(
                "NOME", "depois do bloco de 'tenta' vem 'pega erro { ... }'")
            if palavra.valor not in ("pega", "catch"):
                raise ErroVetor(
                    f"depois de 'tenta' vem 'pega erro {{ ... }}', "
                    f"mas achei '{palavra.valor}'", palavra.linha)
            nome_erro = self.esperar(
                "NOME", "depois de 'pega' vem o nome do erro, ex.: pega erro")
            corpo_pega = self.bloco()
            return ("tenta", corpo, nome_erro.valor, corpo_pega, tok.linha)

        if self.aceitar("LANCA"):
            return ("lanca", self.expressao(), tok.linha)

        if self.aceitar("IMPORTA"):
            caminho = self.esperar(
                "TEXTO", 'depois de \'importa\' vem o arquivo entre aspas, '
                         'ex.: importa "util.vt"')
            return ("importa", caminho.valor, tok.linha)

        if self.aceitar("SE"):
            condicao = self.expressao()
            entao = self.bloco()
            senao = []
            if self.aceitar("SENAO"):
                if self.verificar("SE"):
                    senao = [self.comando()]
                else:
                    senao = self.bloco()
            return ("se", condicao, entao, senao, tok.linha)

        if self.aceitar("ENQUANTO"):
            condicao = self.expressao()
            corpo = self.bloco()
            return ("enquanto", condicao, corpo, tok.linha)

        if self.aceitar("PARA"):
            nome = self.esperar("NOME", "depois de 'para' vem o nome da variável")
            self.esperar("EM", "esperava 'em' (exemplo: para item em lista)")
            iteravel = self.expressao()
            corpo = self.bloco()
            return ("para", nome.valor, iteravel, corpo, tok.linha)

        if self.aceitar("RETORNA"):
            if self.verificar("}", ";", "FIM"):
                return ("retorna", ("nulo", tok.linha), tok.linha)
            return ("retorna", self.expressao(), tok.linha)

        if self.aceitar("RESPONDE_JSON"):
            valor = self.expressao()
            status = self.expressao() if self.aceitar(",") else ("numero", 200, tok.linha)
            return ("responde_json", valor, status, tok.linha)

        if self.aceitar("RESPONDE"):
            valor = self.expressao()
            status = self.expressao() if self.aceitar(",") else ("numero", 200, tok.linha)
            return ("responde", valor, status, tok.linha)

        if self.aceitar("ROTA"):
            metodo = self.esperar(
                "NOME", "depois de 'rota' vem o método (GET, POST...)")
            caminho = self.esperar(
                "TEXTO", 'depois do método vem o caminho entre aspas, ex.: "/api"')
            corpo = self.bloco_codigo()
            return ("rota", metodo.valor.upper(), caminho.valor, corpo, tok.linha)

        if self.aceitar("PAGINA"):
            if self.contexto_pagina > 0:
                raise ErroVetor(
                    "'pagina' não pode ficar dentro de outra pagina", tok.linha)
            caminho = self.esperar(
                "TEXTO", 'depois de \'pagina\' vem o endereço entre aspas, '
                         'ex.: pagina "/" { ... }')
            corpo = self.bloco_pagina()
            return ("pagina", caminho.valor, corpo, tok.linha)

        # Comandos de tela: titulo, texto, botao, campo... (só na pagina)
        if tok.tipo == "NOME" and tok.valor in COMANDOS_TELA \
                and self.espiar().tipo != "(":
            if self.contexto_pagina == 0:
                if self.espiar().tipo in ("TEXTO", "NUMERO", "{", "NOME"):
                    raise ErroVetor(
                        f"'{tok.valor}' é comando de tela e só pode ser usado "
                        f"dentro de pagina \"/\" {{ ... }}", tok.linha)
            else:
                return self.comando_tela()

        # Expressão ou atribuição: x = 10, lista[0] = 5, imprime(x)...
        expr = self.expressao()
        if self.aceitar("="):
            if expr[0] not in ("nome", "indice", "campo"):
                raise ErroVetor(
                    "só dá para guardar valor numa variável, "
                    "num item de lista ou num campo", tok.linha)
            valor = self.expressao()
            return ("atribuir", expr, valor, tok.linha)
        return ("expressao", expr, tok.linha)

    def comando_tela(self):
        """Comandos dentro de pagina { ... }: a tela em português."""
        tok = self.avancar()  # o nome do comando: titulo, botao, campo...
        nome = COMANDOS_TELA_EN.get(tok.valor, tok.valor)

        if nome in ("titulo", "subtitulo", "texto", "imagem"):
            return (nome, self.expressao(), tok.linha)

        if nome == "link":
            texto_link = self.expressao()
            destino = self.expressao()
            return ("link", texto_link, destino, tok.linha)

        if nome == "botao":
            rotulo = self.expressao()
            corpo_clique = None
            if self.verificar("NOME") and self.atual().valor in ("ao_clicar", "on_click"):
                self.avancar()
                corpo_clique = self.bloco_codigo()
            return ("botao", rotulo, corpo_clique, tok.linha)

        if nome == "campo":
            variavel = self.esperar(
                "NOME", "depois de 'campo' vem o nome da variável, "
                        "ex.: campo nome \"Seu nome\"")
            placeholder = None
            if self.verificar("TEXTO"):
                placeholder = self.avancar().valor
            tipo_campo = "texto"
            if self.verificar("NOME") and self.atual().valor in ("tipo", "type"):
                self.avancar()
                tipo_tok = self.esperar(
                    "NOME", "depois de 'tipo' vem texto, numero, senha ou email")
                tipo_campo = {"text": "texto", "number": "numero",
                              "password": "senha"}.get(
                                  tipo_tok.valor, tipo_tok.valor)
                if tipo_campo not in ("texto", "numero", "senha", "email"):
                    raise ErroVetor(
                        f"tipo de campo '{tipo_tok.valor}' não conheço; "
                        f"use texto, numero, senha ou email", tipo_tok.linha)
            return ("campo", variavel.valor, placeholder, tipo_campo, tok.linha)

        if nome == "estado":
            variavel = self.esperar(
                "NOME", "depois de 'estado' vem o nome da variável, "
                        "ex.: estado contador = 0")
            self.esperar("=", "esperava '=' com o valor inicial do estado, "
                               "ex.: estado contador = 0")
            return ("estado", variavel.valor, self.expressao(), tok.linha)

        if nome == "ao_abrir":
            return ("ao_abrir", self.bloco_codigo(), tok.linha)

        if nome in ("cartao", "linha"):
            return (nome, self.bloco_pagina(), tok.linha)

        raise ErroVetor(f"comando de tela desconhecido: {nome}", tok.linha)

    # ---- expressões (da menor para a maior prioridade) ----

    def expressao(self):
        return self.expr_ou()

    def expr_ou(self):
        expr = self.expr_e()
        while self.verificar("OU"):
            op = self.avancar()
            direita = self.expr_e()
            expr = ("ou", expr, direita, op.linha)
        return expr

    def expr_e(self):
        expr = self.expr_igualdade()
        while self.verificar("E"):
            op = self.avancar()
            direita = self.expr_igualdade()
            expr = ("e", expr, direita, op.linha)
        return expr

    def expr_igualdade(self):
        expr = self.expr_comparacao()
        while self.verificar("==", "!="):
            op = self.avancar()
            direita = self.expr_comparacao()
            expr = ("binaria", op.tipo, expr, direita, op.linha)
        return expr

    def expr_comparacao(self):
        expr = self.expr_soma()
        while self.verificar("<", ">", "<=", ">="):
            op = self.avancar()
            direita = self.expr_soma()
            expr = ("binaria", op.tipo, expr, direita, op.linha)
        return expr

    def expr_soma(self):
        expr = self.expr_produto()
        while self.verificar("+", "-"):
            op = self.avancar()
            direita = self.expr_produto()
            expr = ("binaria", op.tipo, expr, direita, op.linha)
        return expr

    def expr_produto(self):
        expr = self.expr_unaria()
        while self.verificar("*", "/", "%"):
            op = self.avancar()
            direita = self.expr_unaria()
            expr = ("binaria", op.tipo, expr, direita, op.linha)
        return expr

    def expr_unaria(self):
        tok = self.atual()
        if self.aceitar("NAO"):
            return ("nao", self.expr_unaria(), tok.linha)
        if self.aceitar("-"):
            return ("negativo", self.expr_unaria(), tok.linha)
        return self.expr_posfixa()

    def expr_posfixa(self):
        expr = self.expr_primaria()
        while True:
            tok = self.atual()
            if self.aceitar("("):
                argumentos = []
                if not self.verificar(")"):
                    argumentos.append(self.expressao())
                    while self.aceitar(","):
                        argumentos.append(self.expressao())
                self.esperar(")", "esperava ')' fechando a chamada")
                expr = ("chamada", expr, argumentos, tok.linha)
            elif self.aceitar("["):
                indice = self.expressao()
                self.esperar("]", "esperava ']' fechando o índice")
                expr = ("indice", expr, indice, tok.linha)
            elif self.aceitar("."):
                campo = self.esperar("NOME", "depois do '.' vem o nome do campo")
                expr = ("campo", expr, campo.valor, tok.linha)
            else:
                return expr

    def expr_primaria(self):
        tok = self.atual()

        if self.aceitar("NUMERO"):
            return ("numero", tok.valor, tok.linha)
        if self.aceitar("TEXTO"):
            return ("texto", tok.valor, tok.linha)
        if self.aceitar("VERDADEIRO"):
            return ("booleano", True, tok.linha)
        if self.aceitar("FALSO"):
            return ("booleano", False, tok.linha)
        if self.aceitar("NULO"):
            return ("nulo", tok.linha)
        if self.aceitar("NOME"):
            return ("nome", tok.valor, tok.linha)

        if self.aceitar("("):
            expr = self.expressao()
            self.esperar(")", "esperava ')'")
            return expr

        if self.aceitar("["):
            itens = []
            if not self.verificar("]"):
                itens.append(self.expressao())
                while self.aceitar(","):
                    if self.verificar("]"):
                        break
                    itens.append(self.expressao())
            self.esperar("]", "esperava ']' fechando a lista")
            return ("lista", itens, tok.linha)

        if self.aceitar("{"):
            pares = []
            if not self.verificar("}"):
                pares.append(self.par_mapa())
                while self.aceitar(","):
                    if self.verificar("}"):
                        break
                    pares.append(self.par_mapa())
            self.esperar("}", "esperava '}' fechando o mapa")
            return ("mapa", pares, tok.linha)

        achado = "o fim do arquivo" if tok.tipo == "FIM" else f"'{tok.valor}'"
        raise ErroVetor(
            f"não entendi o que vem aqui: {achado}", tok.linha)

    def par_mapa(self):
        chave = self.atual()
        if self.aceitar("TEXTO", "NOME"):
            nome_chave = chave.valor
        else:
            raise ErroVetor(
                'a chave do mapa é um texto, ex.: {"nome": "Cleiton"}',
                chave.linha)
        self.esperar(":", "esperava ':' entre a chave e o valor do mapa")
        return (nome_chave, self.expressao())


# ---------------------------------------------------------------------------
# Ambiente de variáveis (escopos encadeados)
# ---------------------------------------------------------------------------

class Ambiente:
    def __init__(self, pai=None):
        self.valores = {}
        self.tipos = {}  # nome -> tipo declarado (só quando a pessoa declara)
        self.pai = pai

    def definir(self, nome, valor, tipo_declarado=None):
        self.valores[nome] = valor
        if tipo_declarado:
            self.tipos[nome] = tipo_declarado
        elif nome in self.tipos:
            del self.tipos[nome]

    def buscar(self, nome, linha):
        if nome in self.valores:
            return self.valores[nome]
        if self.pai is not None:
            return self.pai.buscar(nome, linha)
        raise ErroVetor(
            f"a variável '{nome}' não existe (criou com 'var {nome} = ...'?)",
            linha)

    def atribuir(self, nome, valor, linha):
        if nome in self.valores:
            tipo_declarado = self.tipos.get(nome)
            if tipo_declarado:
                conferir_tipo(tipo_declarado, valor, linha,
                              f"a variável '{nome}'")
            self.valores[nome] = valor
            return
        if self.pai is not None:
            self.pai.atribuir(nome, valor, linha)
            return
        raise ErroVetor(
            f"a variável '{nome}' não existe (criou com 'var {nome} = ...'?)",
            linha)


class FuncaoVetor:
    def __init__(self, nome, parametros, tipo_retorno, corpo, ambiente):
        self.nome = nome
        self.parametros = parametros  # lista de (nome, tipo_ou_None)
        self.tipo_retorno = tipo_retorno
        self.corpo = corpo
        self.ambiente = ambiente


class FuncaoEmbutida:
    def __init__(self, nome, funcao):
        self.nome = nome
        self.funcao = funcao  # recebe (interpretador, argumentos, linha)


# ---------------------------------------------------------------------------
# Formatação de valores para mostrar na tela
# ---------------------------------------------------------------------------

def formatar(valor):
    if valor is None:
        return "null" if IDIOMA == "en" else "nulo"
    if valor is True:
        return "true" if IDIOMA == "en" else "verdadeiro"
    if valor is False:
        return "false" if IDIOMA == "en" else "falso"
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    if isinstance(valor, list):
        return "[" + ", ".join(formatar(v) for v in valor) + "]"
    if isinstance(valor, dict):
        itens = ", ".join(f'"{k}": {formatar(v)}' for k, v in valor.items())
        return "{" + itens + "}"
    if isinstance(valor, (FuncaoVetor, FuncaoEmbutida)):
        rotulo = "function" if IDIOMA == "en" else "funcao"
        return f"<{rotulo} {valor.nome}>"
    if isinstance(valor, Canal):
        return "<channel>" if IDIOMA == "en" else "<canal>"
    return str(valor)


def nome_tipo(valor):
    if valor is None:
        return "nulo"
    if isinstance(valor, bool):
        return "booleano"
    if isinstance(valor, (int, float)):
        return "numero"
    if isinstance(valor, str):
        return "texto"
    if isinstance(valor, list):
        return "lista"
    if isinstance(valor, dict):
        return "mapa"
    if isinstance(valor, Canal):
        return "canal"
    return "funcao"


def conferir_tipo(tipo_declarado, valor, linha, quem):
    """Tipo opcional estilo Rust/TypeScript, conferido ao rodar."""
    if not tipo_declarado or tipo_declarado == "qualquer":
        return
    tipo_real = nome_tipo(valor)
    if tipo_real != tipo_declarado:
        raise ErroVetor(
            f"{quem} foi declarada como {tipo_declarado}, "
            f"mas recebeu {tipo_real} ({formatar(valor)})", linha)


def eh_verdadeiro(valor):
    # Na Vetor, só 'falso' e 'nulo' são falsos. Simples de lembrar.
    return valor is not False and valor is not None


def para_json(valor):
    if isinstance(valor, list):
        return [para_json(v) for v in valor]
    if isinstance(valor, dict):
        return {str(k): para_json(v) for k, v in valor.items()}
    if isinstance(valor, (str, int, float, bool)) or valor is None:
        return valor
    return formatar(valor)


# ---------------------------------------------------------------------------
# Interpretador
# ---------------------------------------------------------------------------

class Interpretador:
    def __init__(self, diretorio_programa=None):
        self.global_ = Ambiente()
        self.rotas = {}          # (metodo, caminho) -> corpo da rota
        self.paginas = {}        # caminho -> corpo da pagina (tela)
        self.cor_tema = "#2563eb"
        self.app_info = None     # app("Nome", "#cor"): app instalável (PWA)
        self.modo_exportar_app = None  # pasta destino (--exportar-app)
        self.caminho_programa = None
        self.app_exportado = False
        self.porta = None
        self._local = threading.local()  # dentro_de_rota por thread
        self.banco_atual = None
        self.banco_trava = threading.Lock()
        self.ultimo_id_banco = None
        self.linhas_afetadas_banco = 0
        self.tarefas = []        # threads criadas com 'tarefa { ... }'
        self.erros_tarefa = []
        self.pasta_estatica = None
        self.diretorio_programa = diretorio_programa or os.getcwd()
        self._pilha_diretorios = [self.diretorio_programa]
        self._importados = set()
        self._instalar_embutidas()

    @property
    def dentro_de_rota(self):
        return getattr(self._local, "dentro_de_rota", 0)

    @dentro_de_rota.setter
    def dentro_de_rota(self, valor):
        self._local.dentro_de_rota = valor

    # ---- funções embutidas ----

    def _instalar_embutidas(self):
        def embutida(nome, funcao):
            self.global_.definir(nome, FuncaoEmbutida(nome, funcao))

        def imprime(interp, args, linha):
            print(" ".join(formatar(a) for a in args), flush=True)
            return None

        def tamanho(interp, args, linha):
            self._conferir_args("tamanho", args, 1, linha)
            valor = args[0]
            if isinstance(valor, (str, list, dict)):
                return len(valor)
            raise ErroVetor(
                f"tamanho() funciona com texto, lista ou mapa, "
                f"não com {nome_tipo(valor)}", linha)

        def adiciona(interp, args, linha):
            self._conferir_args("adiciona", args, 2, linha)
            if not isinstance(args[0], list):
                raise ErroVetor(
                    "adiciona(lista, valor): o primeiro valor tem que ser uma lista",
                    linha)
            args[0].append(args[1])
            return args[0]

        def texto(interp, args, linha):
            self._conferir_args("texto", args, 1, linha)
            return formatar(args[0])

        def numero(interp, args, linha):
            self._conferir_args("numero", args, 1, linha)
            valor = args[0]
            if isinstance(valor, bool):
                raise ErroVetor("numero() não converte booleano", linha)
            if isinstance(valor, (int, float)):
                return valor
            try:
                return int(str(valor).strip())
            except ValueError:
                try:
                    return float(str(valor).strip().replace(",", "."))
                except ValueError:
                    raise ErroVetor(
                        f"não consegui transformar '{valor}' em número", linha)

        def tipo(interp, args, linha):
            self._conferir_args("tipo", args, 1, linha)
            nome = nome_tipo(args[0])
            if IDIOMA == "en":
                return {"numero": "number", "texto": "string",
                        "booleano": "boolean", "lista": "list",
                        "mapa": "map", "nulo": "null",
                        "funcao": "function", "canal": "channel"}.get(nome, nome)
            return nome

        def verifica(interp, args, linha):
            if len(args) not in (1, 2):
                raise ErroVetor(
                    "verifica(condicao, mensagem) recebe 1 ou 2 valores", linha)
            mensagem = formatar(args[1]) if len(args) == 2 else "verificação"
            if not eh_verdadeiro(args[0]):
                raise ErroVetor(f"verificação falhou: {mensagem}", linha)
            print(f"✓ {mensagem}")
            return True

        def pega(interp, args, linha):
            if len(args) not in (2, 3):
                raise ErroVetor("pega(mapa, chave, padrao) recebe 2 ou 3 valores", linha)
            if not isinstance(args[0], dict):
                return args[2] if len(args) == 3 else None
            return args[0].get(args[1], args[2] if len(args) == 3 else None)

        def tem(interp, args, linha):
            self._conferir_args("tem", args, 2, linha)
            return isinstance(args[0], dict) and args[1] in args[0] and args[0][args[1]] is not None

        def banco(interp, args, linha):
            self._conferir_args("banco", args, 1, linha)
            if not isinstance(args[0], str) or not args[0]:
                raise ErroVetor('banco("dados.db"): o nome do arquivo é um texto', linha)
            try:
                conexao = sqlite3.connect(args[0], check_same_thread=False)
            except sqlite3.Error as erro:
                raise ErroVetor(f"não consegui abrir o banco '{args[0]}': {erro}", linha)
            conexao.row_factory = sqlite3.Row
            with interp.banco_trava:
                if interp.banco_atual is not None:
                    interp.banco_atual.close()
                interp.banco_atual = conexao
            return True

        def _parametros_banco(nome, args, linha):
            if len(args) not in (1, 2):
                raise ErroVetor(f"{nome}(sql, [valores]) recebe 1 ou 2 valores", linha)
            if not isinstance(args[0], str):
                raise ErroVetor(f"{nome}(sql): o comando SQL é um texto", linha)
            valores = args[1] if len(args) == 2 else []
            if not isinstance(valores, list):
                raise ErroVetor(f"{nome}(sql, [valores]): os valores vão numa lista", linha)
            convertidos = []
            for valor in valores:
                if isinstance(valor, bool):
                    convertidos.append(1 if valor else 0)
                elif isinstance(valor, (list, dict)):
                    convertidos.append(json.dumps(para_json(valor), ensure_ascii=False))
                else:
                    convertidos.append(valor)
            return args[0], convertidos

        def _exigir_banco(nome, linha):
            if self.banco_atual is None:
                raise ErroVetor(f"abra o banco antes de {nome}(): banco(\"dados.db\")", linha)
            return self.banco_atual

        def executa(interp, args, linha):
            sql, valores = _parametros_banco("executa", args, linha)
            conexao = _exigir_banco("executa", linha)
            try:
                with interp.banco_trava:
                    cursor = conexao.execute(sql, valores)
                    conexao.commit()
                    interp.ultimo_id_banco = cursor.lastrowid
                    interp.linhas_afetadas_banco = cursor.rowcount
            except sqlite3.Error as erro:
                raise ErroVetor(f"erro no banco de dados: {erro}", linha)
            if sql.strip().lower().startswith("insert"):
                return interp.ultimo_id_banco
            return interp.linhas_afetadas_banco

        def consulta(interp, args, linha):
            sql, valores = _parametros_banco("consulta", args, linha)
            conexao = _exigir_banco("consulta", linha)
            try:
                with interp.banco_trava:
                    linhas = conexao.execute(sql, valores).fetchall()
            except sqlite3.Error as erro:
                raise ErroVetor(f"erro no banco de dados: {erro}", linha)
            return [dict(linha_banco) for linha_banco in linhas]

        def ultimo_id(interp, args, linha):
            self._conferir_args("ultimo_id", args, 0, linha)
            return interp.ultimo_id_banco

        def linhas_afetadas(interp, args, linha):
            self._conferir_args("linhas_afetadas", args, 0, linha)
            return interp.linhas_afetadas_banco

        def servidor(interp, args, linha):
            self._conferir_args("servidor", args, 1, linha)
            porta = args[0]
            if not isinstance(porta, int) or isinstance(porta, bool) \
                    or not (1 <= porta <= 65535):
                raise ErroVetor(
                    "servidor(porta): a porta é um número de 1 a 65535, "
                    "exemplo: servidor(8080)", linha)
            interp.porta = porta
            return None

        def iniciar(interp, args, linha):
            self._conferir_args("iniciar", args, 0, linha)
            if interp.modo_exportar_app:
                interp.exportar_app(interp.modo_exportar_app, linha)
                return None
            interp.iniciar_servidor(linha)
            return None

        # ---- concorrência estilo Go: canais e espera ----

        def canal_novo(interp, args, linha):
            self._conferir_args("canal_novo", args, 0, linha)
            return Canal()

        def envia(interp, args, linha):
            self._conferir_args("envia", args, 2, linha)
            if not isinstance(args[0], Canal):
                raise ErroVetor(
                    "envia(canal, valor): o primeiro valor é um canal "
                    "criado com canal_novo()", linha)
            args[0].fila.put(args[1])
            return None

        def recebe(interp, args, linha):
            self._conferir_args("recebe", args, 1, linha)
            if not isinstance(args[0], Canal):
                raise ErroVetor(
                    "recebe(canal): o valor é um canal criado com canal_novo()",
                    linha)
            return args[0].fila.get()

        def espera_tarefas(interp, args, linha):
            self._conferir_args("espera_tarefas", args, 0, linha)
            interp.esperar_tarefas(linha)
            return None

        def espera(interp, args, linha):
            self._conferir_args("espera", args, 1, linha)
            if not isinstance(args[0], (int, float)) or isinstance(args[0], bool):
                raise ErroVetor("espera(segundos): os segundos são um número", linha)
            time.sleep(max(0, args[0]))
            return None

        # ---- datas e hora ----

        def agora(interp, args, linha):
            self._conferir_args("agora", args, 0, linha)
            return time.time()

        def formata_data(interp, args, linha):
            if len(args) not in (1, 2):
                raise ErroVetor(
                    'formata_data(agora()) ou formata_data(agora(), "%d/%m/%Y")',
                    linha)
            formato = args[1] if len(args) == 2 else "%d/%m/%Y %H:%M:%S"
            if not isinstance(formato, str):
                raise ErroVetor("o formato da data é um texto", linha)
            valor = args[0]
            try:
                if isinstance(valor, (int, float)) and not isinstance(valor, bool):
                    momento = datetime.fromtimestamp(valor)
                else:
                    momento = datetime.fromisoformat(str(valor))
            except (ValueError, OverflowError, OSError):
                raise ErroVetor(
                    f"não entendi essa data: {formatar(valor)}", linha)
            return momento.strftime(formato)

        # ---- texto ----

        def _texto_de(nome, valor, linha):
            if not isinstance(valor, str):
                raise ErroVetor(
                    f"{nome}() funciona com texto, não com {nome_tipo(valor)}",
                    linha)
            return valor

        def maiusculo(interp, args, linha):
            self._conferir_args("maiusculo", args, 1, linha)
            return _texto_de("maiusculo", args[0], linha).upper()

        def minusculo(interp, args, linha):
            self._conferir_args("minusculo", args, 1, linha)
            return _texto_de("minusculo", args[0], linha).lower()

        def contem(interp, args, linha):
            self._conferir_args("contem", args, 2, linha)
            if isinstance(args[0], str):
                return _texto_de("contem", args[1], linha) in args[0]
            if isinstance(args[0], list):
                return args[1] in args[0]
            raise ErroVetor(
                "contem(texto_ou_lista, valor): o primeiro valor é texto ou lista",
                linha)

        def substitui(interp, args, linha):
            self._conferir_args("substitui", args, 3, linha)
            return _texto_de("substitui", args[0], linha).replace(
                _texto_de("substitui", args[1], linha),
                _texto_de("substitui", args[2], linha))

        def divide(interp, args, linha):
            if len(args) not in (1, 2):
                raise ErroVetor('divide(texto, ",") recebe 1 ou 2 valores', linha)
            texto_ = _texto_de("divide", args[0], linha)
            if len(args) == 1:
                return texto_.split()
            return texto_.split(_texto_de("divide", args[1], linha))

        def junta(interp, args, linha):
            if len(args) not in (1, 2):
                raise ErroVetor('junta(lista, ", ") recebe 1 ou 2 valores', linha)
            if not isinstance(args[0], list):
                raise ErroVetor("junta(lista): o primeiro valor é uma lista", linha)
            separador = args[1] if len(args) == 2 else ""
            return _texto_de("junta", separador, linha).join(
                formatar(v) for v in args[0])

        # ---- matemática ----

        def _numero_de(nome, valor, linha):
            if not isinstance(valor, (int, float)) or isinstance(valor, bool):
                raise ErroVetor(
                    f"{nome}() funciona com número, não com {nome_tipo(valor)}",
                    linha)
            return valor

        def raiz(interp, args, linha):
            self._conferir_args("raiz", args, 1, linha)
            valor = _numero_de("raiz", args[0], linha)
            if valor < 0:
                raise ErroVetor("raiz de número negativo não existe", linha)
            return math.sqrt(valor)

        def potencia(interp, args, linha):
            self._conferir_args("potencia", args, 2, linha)
            return _numero_de("potencia", args[0], linha) ** \
                _numero_de("potencia", args[1], linha)

        def arredonda(interp, args, linha):
            if len(args) not in (1, 2):
                raise ErroVetor("arredonda(numero, casas) recebe 1 ou 2 valores", linha)
            valor = _numero_de("arredonda", args[0], linha)
            casas = args[1] if len(args) == 2 else 0
            if not isinstance(casas, int) or isinstance(casas, bool):
                raise ErroVetor("as casas de arredonda() são um número inteiro", linha)
            resultado = round(valor, casas)
            return int(resultado) if casas == 0 else resultado

        def aleatorio(interp, args, linha):
            if len(args) == 0:
                return random.random()
            self._conferir_args("aleatorio", args, 2, linha)
            minimo = _numero_de("aleatorio", args[0], linha)
            maximo = _numero_de("aleatorio", args[1], linha)
            if isinstance(minimo, int) and isinstance(maximo, int):
                return random.randint(minimo, maximo)
            return random.uniform(minimo, maximo)

        # ---- arquivos e JSON ----

        def le_arquivo(interp, args, linha):
            self._conferir_args("le_arquivo", args, 1, linha)
            caminho = _texto_de("le_arquivo", args[0], linha)
            try:
                with open(caminho, "r", encoding="utf-8") as arquivo:
                    return arquivo.read()
            except FileNotFoundError:
                raise ErroVetor(f"não achei o arquivo '{caminho}'", linha)
            except OSError as erro:
                raise ErroVetor(f"não consegui ler '{caminho}': {erro}", linha)

        def escreve_arquivo(interp, args, linha):
            self._conferir_args("escreve_arquivo", args, 2, linha)
            caminho = _texto_de("escreve_arquivo", args[0], linha)
            try:
                with open(caminho, "w", encoding="utf-8") as arquivo:
                    arquivo.write(formatar(args[1]))
            except OSError as erro:
                raise ErroVetor(f"não consegui gravar '{caminho}': {erro}", linha)
            return True

        def para_json_texto(interp, args, linha):
            self._conferir_args("para_json", args, 1, linha)
            return json.dumps(para_json(args[0]), ensure_ascii=False)

        def de_json(interp, args, linha):
            self._conferir_args("de_json", args, 1, linha)
            try:
                return json.loads(_texto_de("de_json", args[0], linha))
            except json.JSONDecodeError:
                raise ErroVetor("esse texto não é JSON válido", linha)

        # ---- backend de produção: senha, token, arquivos estáticos ----

        def hash_senha(interp, args, linha):
            self._conferir_args("hash_senha", args, 1, linha)
            senha = _texto_de("hash_senha", args[0], linha)
            sal = os.urandom(16)
            iteracoes = 200_000
            derivado = hashlib.pbkdf2_hmac(
                "sha256", senha.encode("utf-8"), sal, iteracoes)
            return "pbkdf2${}${}${}".format(
                iteracoes,
                base64.b64encode(sal).decode("ascii"),
                base64.b64encode(derivado).decode("ascii"))

        def confere_senha(interp, args, linha):
            self._conferir_args("confere_senha", args, 2, linha)
            senha = _texto_de("confere_senha", args[0], linha)
            guardado = _texto_de("confere_senha", args[1], linha)
            try:
                marcador, iteracoes, sal_b64, hash_b64 = guardado.split("$")
                if marcador != "pbkdf2":
                    return False
                sal = base64.b64decode(sal_b64)
                esperado = base64.b64decode(hash_b64)
                derivado = hashlib.pbkdf2_hmac(
                    "sha256", senha.encode("utf-8"), sal, int(iteracoes))
            except (ValueError, TypeError):
                return False
            return hmac.compare_digest(derivado, esperado)

        def gera_token(interp, args, linha):
            self._conferir_args("gera_token", args, 0, linha)
            return secrets.token_urlsafe(32)

        def arquivos_estaticos(interp, args, linha):
            self._conferir_args("arquivos_estaticos", args, 1, linha)
            pasta = _texto_de("arquivos_estaticos", args[0], linha)
            if not os.path.isabs(pasta):
                pasta = os.path.join(interp.diretorio_programa, pasta)
            if not os.path.isdir(pasta):
                raise ErroVetor(
                    f"não achei a pasta de arquivos '{args[0]}'", linha)
            interp.pasta_estatica = os.path.abspath(pasta)
            return True

        # ---- frontend: tema, página gerada e chamar a própria API ----

        def tema(interp, args, linha):
            self._conferir_args("tema", args, 1, linha)
            cor = args[0]
            if isinstance(cor, dict):
                cor = cor.get("cor")
            if not isinstance(cor, str) or not re.fullmatch(
                    r"#[0-9a-fA-F]{3,8}", cor or ""):
                raise ErroVetor(
                    'tema("#2563eb"): a cor principal é um texto '
                    'começando com #, exemplo: tema("#16a34a")', linha)
            interp.cor_tema = cor
            return True

        def app(interp, args, linha):
            """app("Loja do Cleiton", "#16a34a"): vira app instalável.

            Com app(...) o servidor da Vetor passa a servir também o
            manifest.json, o service worker (offline) e os ícones, e a
            pagina ganha o botão "Instalar app". No Android, abrindo o
            endereço HTTPS no Chrome, aparece "Instalar app" e ele vira
            ícone na tela inicial, abrindo em tela cheia (PWA).
            Também aceita mapa: app({"nome": "...", "cor": "#16a34a",
            "descricao": "..."}) / app({"name": ..., "color": ...}).
            """
            nome = cor = descricao = None
            if len(args) == 1 and isinstance(args[0], dict):
                mapa = args[0]
                nome = mapa.get("nome", mapa.get("name"))
                cor = mapa.get("cor", mapa.get("color"))
                descricao = mapa.get("descricao", mapa.get("description"))
            elif 1 <= len(args) <= 3:
                nome = args[0]
                cor = args[1] if len(args) > 1 else None
                descricao = args[2] if len(args) > 2 else None
            else:
                raise ErroVetor(
                    'app("Nome do App", "#16a34a"): recebe o nome do app '
                    "e, se quiser, a cor e a descrição", linha)
            if not isinstance(nome, str) or not nome.strip():
                raise ErroVetor(
                    'app("Nome do App"): o nome do app é um texto, '
                    'exemplo: app("Loja do Cleiton", "#16a34a")', linha)
            if cor is None:
                cor = interp.cor_tema
            if not isinstance(cor, str) or not re.fullmatch(
                    r"#[0-9a-fA-F]{3,8}", cor or ""):
                raise ErroVetor(
                    'app("Nome", "#16a34a"): a cor do app é um texto '
                    'começando com #, exemplo: "#16a34a"', linha)
            if descricao is not None and not isinstance(descricao, str):
                raise ErroVetor(
                    'app("Nome", "#16a34a", "descrição"): a descrição '
                    "é um texto", linha)
            interp.app_info = {
                "nome": nome.strip(), "cor": cor,
                "descricao": (descricao or "").strip(),
            }
            interp.cor_tema = cor
            return True

        def manifest_app(interp, args, linha):
            self._conferir_args("manifest_app", args, 0, linha)
            return json.dumps(interp.gerar_manifest(linha),
                              ensure_ascii=False, indent=2)

        def service_worker_app(interp, args, linha):
            self._conferir_args("service_worker_app", args, 0, linha)
            return interp.gerar_service_worker(linha)

        def html_da_pagina(interp, args, linha):
            self._conferir_args("html_da_pagina", args, 1, linha)
            caminho = _texto_de("html_da_pagina", args[0], linha)
            if caminho not in interp.paginas:
                raise ErroVetor(
                    f"não existe pagina \"{caminho}\" neste programa", linha)
            return interp.gerar_html_pagina(caminho, linha)

        def _chamar_api(nome, metodo, args, linha, com_dados=False):
            esperado = 2 if com_dados else 1
            if len(args) != esperado:
                raise ErroVetor(
                    f"{nome}(endereco{', dados' if com_dados else ''}) "
                    f"recebe {esperado} valor(es)", linha)
            endereco = _texto_de(nome, args[0], linha)
            dados = args[1] if com_dados else None
            if endereco.startswith("/"):
                # Chama a rota da própria Vetor, sem sair para a rede.
                return self._chamar_rota_interna(
                    metodo, endereco, dados, linha)
            corpo = None
            cabecalhos = {}
            if com_dados:
                corpo = json.dumps(
                    para_json(dados), ensure_ascii=False).encode("utf-8")
                cabecalhos["Content-Type"] = "application/json"
            pedido = urllib.request.Request(
                endereco, data=corpo, headers=cabecalhos, method=metodo)
            try:
                with urllib.request.urlopen(pedido, timeout=15) as resposta:
                    texto_resposta = resposta.read().decode(
                        "utf-8", errors="replace")
            except urllib.error.HTTPError as erro:
                texto_resposta = erro.read().decode("utf-8", errors="replace")
                raise ErroVetor(
                    f"a API respondeu {erro.code}: {texto_resposta}", linha)
            except OSError as erro:
                raise ErroVetor(
                    f"não consegui chamar {endereco}: {erro}", linha)
            try:
                return json.loads(texto_resposta)
            except json.JSONDecodeError:
                return texto_resposta

        def busca(interp, args, linha):
            return _chamar_api("busca", "GET", args, linha)

        def envia_post(interp, args, linha):
            return _chamar_api("envia_post", "POST", args, linha, com_dados=True)

        def envia_put(interp, args, linha):
            return _chamar_api("envia_put", "PUT", args, linha, com_dados=True)

        def apaga(interp, args, linha):
            return _chamar_api("apaga", "DELETE", args, linha)

        def alerta(interp, args, linha):
            self._conferir_args("alerta", args, 1, linha)
            # Na tela vira a janelinha do navegador; fora dela, imprime.
            print(f"[alerta] {formatar(args[0])}", flush=True)
            return None

        # ---- biblioteca grande: mapas, relógio, cripto, arquivos, HTTP ----

        def chaves(interp, args, linha):
            self._conferir_args("chaves", args, 1, linha)
            if not isinstance(args[0], dict):
                raise ErroVetor(
                    f"chaves(mapa): o valor é um mapa, não {nome_tipo(args[0])}",
                    linha)
            return list(args[0].keys())

        def valores(interp, args, linha):
            self._conferir_args("valores", args, 1, linha)
            if not isinstance(args[0], dict):
                raise ErroVetor(
                    f"valores(mapa): o valor é um mapa, não {nome_tipo(args[0])}",
                    linha)
            return list(args[0].values())

        def relogio(interp, args, linha):
            self._conferir_args("relogio", args, 0, linha)
            return time.monotonic()

        def sha256_texto(interp, args, linha):
            self._conferir_args("sha256", args, 1, linha)
            texto_ = _texto_de("sha256", args[0], linha)
            return hashlib.sha256(texto_.encode("utf-8")).hexdigest()

        def codigo_numerico(interp, args, linha):
            self._conferir_args("codigo_numerico", args, 1, linha)
            quantidade = args[0]
            if not isinstance(quantidade, int) or isinstance(quantidade, bool) \
                    or not (1 <= quantidade <= 64):
                raise ErroVetor(
                    "codigo_numerico(quantidade): a quantidade de dígitos "
                    "é um número de 1 a 64", linha)
            return "".join(secrets.choice("0123456789")
                           for _ in range(quantidade))

        def texto_aleatorio(interp, args, linha):
            self._conferir_args("texto_aleatorio", args, 1, linha)
            quantidade = args[0]
            if not isinstance(quantidade, int) or isinstance(quantidade, bool) \
                    or not (1 <= quantidade <= 512):
                raise ErroVetor(
                    "texto_aleatorio(quantidade): a quantidade de caracteres "
                    "é um número de 1 a 512", linha)
            alfabeto = ("abcdefghijklmnopqrstuvwxyz"
                        "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
            return "".join(secrets.choice(alfabeto)
                           for _ in range(quantidade))

        def uuid_novo(interp, args, linha):
            self._conferir_args("uuid_novo", args, 0, linha)
            bruto = bytearray(secrets.token_bytes(16))
            bruto[6] = (bruto[6] & 0x0F) | 0x40  # versão 4
            bruto[8] = (bruto[8] & 0x3F) | 0x80  # variante padrão
            hexadecimal = bruto.hex()
            return (f"{hexadecimal[0:8]}-{hexadecimal[8:12]}-"
                    f"{hexadecimal[12:16]}-{hexadecimal[16:20]}-"
                    f"{hexadecimal[20:32]}")

        def existe(interp, args, linha):
            self._conferir_args("existe", args, 1, linha)
            return os.path.exists(_texto_de("existe", args[0], linha))

        def lista_pasta(interp, args, linha):
            self._conferir_args("lista_pasta", args, 1, linha)
            pasta = _texto_de("lista_pasta", args[0], linha)
            try:
                return sorted(os.listdir(pasta))
            except FileNotFoundError:
                raise ErroVetor(f"não achei a pasta '{pasta}'", linha)
            except OSError as erro:
                raise ErroVetor(
                    f"não consegui listar a pasta '{pasta}': {erro}", linha)

        def criar_pasta(interp, args, linha):
            self._conferir_args("criar_pasta", args, 1, linha)
            pasta = _texto_de("criar_pasta", args[0], linha)
            try:
                os.makedirs(pasta, exist_ok=True)
            except OSError as erro:
                raise ErroVetor(
                    f"não consegui criar a pasta '{pasta}': {erro}", linha)
            return True

        def apagar_arquivo(interp, args, linha):
            self._conferir_args("apagar_arquivo", args, 1, linha)
            caminho = _texto_de("apagar_arquivo", args[0], linha)
            try:
                os.remove(caminho)
                return True
            except FileNotFoundError:
                return False
            except OSError as erro:
                raise ErroVetor(
                    f"não consegui apagar '{caminho}': {erro}", linha)

        def copiar_arquivo(interp, args, linha):
            self._conferir_args("copiar_arquivo", args, 2, linha)
            origem = _texto_de("copiar_arquivo", args[0], linha)
            destino = _texto_de("copiar_arquivo", args[1], linha)
            try:
                shutil.copyfile(origem, destino)
            except OSError as erro:
                raise ErroVetor(
                    f"não consegui copiar '{origem}' para '{destino}': {erro}",
                    linha)
            return True

        def mover_arquivo(interp, args, linha):
            self._conferir_args("mover_arquivo", args, 2, linha)
            origem = _texto_de("mover_arquivo", args[0], linha)
            destino = _texto_de("mover_arquivo", args[1], linha)
            try:
                shutil.move(origem, destino)
            except OSError as erro:
                raise ErroVetor(
                    f"não consegui mover '{origem}' para '{destino}': {erro}",
                    linha)
            return True

        def tamanho_arquivo(interp, args, linha):
            self._conferir_args("tamanho_arquivo", args, 1, linha)
            caminho = _texto_de("tamanho_arquivo", args[0], linha)
            try:
                return os.path.getsize(caminho)
            except OSError as erro:
                raise ErroVetor(
                    f"não consegui medir '{caminho}': {erro}", linha)

        def acrescenta_arquivo(interp, args, linha):
            self._conferir_args("acrescenta_arquivo", args, 2, linha)
            caminho = _texto_de("acrescenta_arquivo", args[0], linha)
            try:
                with open(caminho, "a", encoding="utf-8") as arquivo:
                    arquivo.write(formatar(args[1]))
            except OSError as erro:
                raise ErroVetor(
                    f"não consegui acrescentar em '{caminho}': {erro}", linha)
            return True

        def _resposta_http(nome, metodo, endereco, dados, linha):
            corpo = None
            cabecalhos = {"User-Agent": "Vetor"}
            if dados is not None:
                corpo = json.dumps(
                    para_json(dados), ensure_ascii=False).encode("utf-8")
                cabecalhos["Content-Type"] = "application/json"
            pedido = urllib.request.Request(
                endereco, data=corpo, headers=cabecalhos, method=metodo)
            try:
                with urllib.request.urlopen(pedido, timeout=15) as resposta:
                    status = resposta.status
                    texto_resposta = resposta.read().decode(
                        "utf-8", errors="replace")
            except urllib.error.HTTPError as erro:
                status = erro.code
                texto_resposta = erro.read().decode(
                    "utf-8", errors="replace")
            except OSError as erro:
                raise ErroVetor(
                    f"não consegui chamar {endereco}: {erro}", linha)
            try:
                dados_resposta = json.loads(texto_resposta)
            except json.JSONDecodeError:
                dados_resposta = None
            return {"status": status, "corpo": texto_resposta,
                    "dados": dados_resposta}

        def http_get(interp, args, linha):
            self._conferir_args("http_get", args, 1, linha)
            return _resposta_http(
                "http_get", "GET", _texto_de("http_get", args[0], linha),
                None, linha)

        def http_post_json(interp, args, linha):
            self._conferir_args("http_post_json", args, 2, linha)
            return _resposta_http(
                "http_post_json", "POST",
                _texto_de("http_post_json", args[0], linha), args[1], linha)

        def http_baixar(interp, args, linha):
            self._conferir_args("http_baixar", args, 2, linha)
            endereco = _texto_de("http_baixar", args[0], linha)
            destino = _texto_de("http_baixar", args[1], linha)
            pedido = urllib.request.Request(
                endereco, headers={"User-Agent": "Vetor"}, method="GET")
            try:
                with urllib.request.urlopen(pedido, timeout=30) as resposta:
                    conteudo = resposta.read()
            except OSError as erro:
                raise ErroVetor(
                    f"não consegui baixar {endereco}: {erro}", linha)
            try:
                with open(destino, "wb") as arquivo:
                    arquivo.write(conteudo)
            except OSError as erro:
                raise ErroVetor(
                    f"não consegui gravar '{destino}': {erro}", linha)
            return len(conteudo)

        embutida("imprime", imprime)
        embutida("tamanho", tamanho)
        embutida("adiciona", adiciona)
        embutida("texto", texto)
        embutida("numero", numero)
        embutida("tipo", tipo)
        embutida("verifica", verifica)
        embutida("pega", pega)
        embutida("tem", tem)
        embutida("banco", banco)
        embutida("executa", executa)
        embutida("consulta", consulta)
        embutida("ultimo_id", ultimo_id)
        embutida("linhas_afetadas", linhas_afetadas)
        embutida("servidor", servidor)
        embutida("iniciar", iniciar)
        embutida("canal_novo", canal_novo)
        embutida("envia", envia)
        embutida("recebe", recebe)
        embutida("espera_tarefas", espera_tarefas)
        embutida("espera", espera)
        embutida("agora", agora)
        embutida("formata_data", formata_data)
        embutida("maiusculo", maiusculo)
        embutida("minusculo", minusculo)
        embutida("contem", contem)
        embutida("substitui", substitui)
        embutida("divide", divide)
        embutida("junta", junta)
        embutida("raiz", raiz)
        embutida("potencia", potencia)
        embutida("arredonda", arredonda)
        embutida("aleatorio", aleatorio)
        embutida("le_arquivo", le_arquivo)
        embutida("escreve_arquivo", escreve_arquivo)
        embutida("para_json", para_json_texto)
        embutida("de_json", de_json)
        embutida("hash_senha", hash_senha)
        embutida("confere_senha", confere_senha)
        embutida("gera_token", gera_token)
        embutida("arquivos_estaticos", arquivos_estaticos)
        embutida("tema", tema)
        embutida("app", app)
        embutida("manifest_app", manifest_app)
        embutida("service_worker_app", service_worker_app)
        embutida("html_da_pagina", html_da_pagina)
        embutida("busca", busca)
        embutida("envia_post", envia_post)
        embutida("envia_put", envia_put)
        embutida("apaga", apaga)
        embutida("alerta", alerta)
        embutida("chaves", chaves)
        embutida("valores", valores)
        embutida("relogio", relogio)
        embutida("sha256", sha256_texto)
        embutida("codigo_numerico", codigo_numerico)
        embutida("texto_aleatorio", texto_aleatorio)
        embutida("uuid_novo", uuid_novo)
        embutida("existe", existe)
        embutida("lista_pasta", lista_pasta)
        embutida("criar_pasta", criar_pasta)
        embutida("apagar_arquivo", apagar_arquivo)
        embutida("copiar_arquivo", copiar_arquivo)
        embutida("mover_arquivo", mover_arquivo)
        embutida("tamanho_arquivo", tamanho_arquivo)
        embutida("acrescenta_arquivo", acrescenta_arquivo)
        embutida("http_get", http_get)
        embutida("http_post_json", http_post_json)
        embutida("http_baixar", http_baixar)

        # v0.5 bilíngue: aliases em inglês das funções embutidas,
        # intercambiáveis com os nomes em português.
        ALIASES_EMBUTIDAS_EN = {
            "print": "imprime", "length": "tamanho", "len": "tamanho",
            "append": "adiciona", "push": "adiciona",
            "string": "texto", "number": "numero", "type": "tipo",
            "check": "verifica", "get": "pega", "has": "tem",
            "database": "banco", "execute": "executa", "query": "consulta",
            "last_id": "ultimo_id", "rows_affected": "linhas_afetadas",
            "server": "servidor", "start": "iniciar",
            "new_channel": "canal_novo", "send": "envia",
            "receive": "recebe", "wait_tasks": "espera_tarefas",
            "sleep": "espera", "now": "agora", "format_date": "formata_data",
            "uppercase": "maiusculo", "lowercase": "minusculo",
            "contains": "contem", "replace": "substitui",
            "split": "divide", "join": "junta",
            "sqrt": "raiz", "power": "potencia", "round": "arredonda",
            "random": "aleatorio",
            "read_file": "le_arquivo", "write_file": "escreve_arquivo",
            "to_json": "para_json", "from_json": "de_json",
            "hash_password": "hash_senha", "check_password": "confere_senha",
            "generate_token": "gera_token",
            "static_files": "arquivos_estaticos",
            "theme": "tema", "page_html": "html_da_pagina",
            "aplicativo": "app", "application": "app",
            "app_manifest": "manifest_app",
            "app_service_worker": "service_worker_app",
            "fetch_get": "busca", "fetch": "busca",
            "post": "envia_post", "put": "envia_put", "delete": "apaga",
            "alert": "alerta", "keys": "chaves", "values": "valores",
            "clock": "relogio", "numeric_code": "codigo_numerico",
            "random_text": "texto_aleatorio", "new_uuid": "uuid_novo",
            "exists": "existe", "list_folder": "lista_pasta",
            "create_folder": "criar_pasta", "delete_file": "apagar_arquivo",
            "copy_file": "copiar_arquivo", "move_file": "mover_arquivo",
            "file_size": "tamanho_arquivo", "append_file": "acrescenta_arquivo",
            "http_download": "http_baixar",
        }
        for nome_en, nome_pt in ALIASES_EMBUTIDAS_EN.items():
            original = self.global_.valores[nome_pt]
            self.global_.definir(
                nome_en, FuncaoEmbutida(nome_en, original.funcao))

    def _conferir_args(self, nome, args, esperado, linha):
        if len(args) != esperado:
            raise ErroVetor(
                f"{nome}() espera {esperado} valor(es), "
                f"mas recebeu {len(args)}", linha)

    # ---- execução ----

    def esperar_tarefas(self, linha=None):
        while self.tarefas:
            tarefa = self.tarefas.pop(0)
            tarefa.join()
        if self.erros_tarefa:
            raise self.erros_tarefa.pop(0)

    def executar(self, comandos):
        try:
            self.executar_bloco(comandos, self.global_)
        except Retorno:
            raise ErroVetor(
                "'retorna' só pode ser usado dentro de uma função")
        # Tarefa que ainda roda quando o programa principal termina
        # é esperada, para nenhum trabalho se perder no meio.
        self.esperar_tarefas()

    def importar(self, caminho, linha):
        base = self._pilha_diretorios[-1]
        caminho_completo = caminho if os.path.isabs(caminho) \
            else os.path.join(base, caminho)
        caminho_real = os.path.realpath(caminho_completo)
        if caminho_real in self._importados:
            return  # já importado: não roda duas vezes nem entra em ciclo
        try:
            with open(caminho_real, "r", encoding="utf-8") as arquivo:
                codigo = arquivo.read()
        except FileNotFoundError:
            raise ErroVetor(
                f"não achei o arquivo para importar: '{caminho}'", linha)
        except OSError as erro:
            raise ErroVetor(
                f"não consegui ler '{caminho}' para importar: {erro}", linha)
        self._importados.add(caminho_real)
        comandos = Parser(tokenizar(codigo)).analisar_programa()
        self._pilha_diretorios.append(os.path.dirname(caminho_real))
        try:
            # O módulo divide o escopo global: funções e variáveis dele
            # ficam disponíveis para quem importou.
            self.executar_bloco(comandos, self.global_)
        finally:
            self._pilha_diretorios.pop()

    def executar_bloco(self, comandos, ambiente):
        for comando in comandos:
            self.executar_comando(comando, ambiente)

    def executar_comando(self, comando, ambiente):
        tipo = comando[0]

        if tipo == "vazio":
            return

        if tipo == "var":
            _, nome, expr, tipo_declarado, linha = comando
            valor = self.avaliar(expr, ambiente)
            if tipo_declarado:
                conferir_tipo(tipo_declarado, valor, linha,
                              f"a variável '{nome}'")
            ambiente.definir(nome, valor, tipo_declarado)
            return

        if tipo == "funcao":
            _, nome, parametros, tipo_retorno, corpo, _linha = comando
            ambiente.definir(
                nome, FuncaoVetor(nome, parametros, tipo_retorno, corpo, ambiente))
            return

        if tipo == "tarefa":
            _, corpo, _linha = comando
            escopo = Ambiente(ambiente)

            def rodar_tarefa():
                try:
                    self.executar_bloco(corpo, escopo)
                except (ErroVetor, Lancamento) as erro:
                    self.erros_tarefa.append(erro)
                except Retorno:
                    self.erros_tarefa.append(ErroVetor(
                        "'retorna' só pode ser usado dentro de uma função"))

            thread = threading.Thread(target=rodar_tarefa, daemon=True)
            self.tarefas.append(thread)
            thread.start()
            return

        if tipo == "tenta":
            _, corpo, nome_erro, corpo_pega, _linha = comando
            try:
                self.executar_bloco(corpo, Ambiente(ambiente))
            except Lancamento as lancamento:
                escopo = Ambiente(ambiente)
                escopo.definir(nome_erro, lancamento.valor)
                self.executar_bloco(corpo_pega, escopo)
            except ErroVetor as erro:
                escopo = Ambiente(ambiente)
                escopo.definir(nome_erro, str(erro))
                self.executar_bloco(corpo_pega, escopo)
            return

        if tipo == "lanca":
            _, expr, linha = comando
            raise Lancamento(self.avaliar(expr, ambiente), linha)

        if tipo == "importa":
            _, caminho, linha = comando
            self.importar(caminho, linha)
            return

        if tipo == "se":
            _, condicao, entao, senao, _linha = comando
            if eh_verdadeiro(self.avaliar(condicao, ambiente)):
                self.executar_bloco(entao, Ambiente(ambiente))
            elif senao:
                self.executar_bloco(senao, Ambiente(ambiente))
            return

        if tipo == "enquanto":
            _, condicao, corpo, _linha = comando
            while eh_verdadeiro(self.avaliar(condicao, ambiente)):
                self.executar_bloco(corpo, Ambiente(ambiente))
            return

        if tipo == "para":
            _, nome, expr, corpo, linha = comando
            iteravel = self.avaliar(expr, ambiente)
            if not isinstance(iteravel, (list, str)):
                raise ErroVetor(
                    f"'para ... em' funciona com lista ou texto, "
                    f"não com {nome_tipo(iteravel)}", linha)
            for item in iteravel:
                escopo = Ambiente(ambiente)
                escopo.definir(nome, item)
                self.executar_bloco(corpo, escopo)
            return

        if tipo == "retorna":
            _, expr, _linha = comando
            raise Retorno(self.avaliar(expr, ambiente))

        if tipo in ("responde", "responde_json"):
            _, expr, expr_status, linha = comando
            if self.dentro_de_rota == 0:
                raise ErroVetor(
                    f"'{tipo}' só pode ser usado dentro de uma rota", linha)
            valor = self.avaliar(expr, ambiente)
            status = self.avaliar(expr_status, ambiente)
            if not isinstance(status, int) or isinstance(status, bool) or not (100 <= status <= 599):
                raise ErroVetor("o status HTTP é um número como 200, 201, 400 ou 404", linha)
            if tipo == "responde":
                raise Resposta(formatar(valor),
                               "text/html; charset=utf-8", status)
            raise Resposta(
                json.dumps(para_json(valor), ensure_ascii=False),
                "application/json; charset=utf-8", status)

        if tipo == "rota":
            _, metodo, caminho, corpo, linha = comando
            if metodo not in ("GET", "POST", "PUT", "DELETE", "PATCH"):
                raise ErroVetor(
                    f"método '{metodo}' não conheço; use GET, POST, PUT, "
                    f"DELETE ou PATCH", linha)
            if not caminho.startswith("/"):
                raise ErroVetor(
                    f"o caminho da rota começa com '/', exemplo: \"/api\" "
                    f"(você escreveu \"{caminho}\")", linha)
            self.rotas[(metodo, caminho)] = corpo
            return

        if tipo == "pagina":
            _, caminho, corpo, linha = comando
            if not caminho.startswith("/"):
                raise ErroVetor(
                    f"o endereço da pagina começa com '/', exemplo: "
                    f"pagina \"/\" (você escreveu \"{caminho}\")", linha)
            self.paginas[caminho] = corpo
            return

        if tipo in COMANDOS_TELA:
            raise ErroVetor(
                f"'{tipo}' é comando de tela e só pode ser usado "
                f"dentro de pagina \"/\" {{ ... }}", comando[-1])

        if tipo == "atribuir":
            _, alvo, expr, linha = comando
            valor = self.avaliar(expr, ambiente)
            if alvo[0] == "nome":
                ambiente.atribuir(alvo[1], valor, linha)
            elif alvo[0] == "indice":
                colecao = self.avaliar(alvo[1], ambiente)
                indice = self.avaliar(alvo[2], ambiente)
                if isinstance(colecao, list) and isinstance(indice, int) \
                        and -len(colecao) <= indice < len(colecao):
                    colecao[indice] = valor
                elif isinstance(colecao, dict):
                    colecao[indice] = valor
                else:
                    raise ErroVetor(
                        "não consegui guardar nesse índice", linha)
            elif alvo[0] == "campo":
                colecao = self.avaliar(alvo[1], ambiente)
                if isinstance(colecao, dict):
                    colecao[alvo[2]] = valor
                else:
                    raise ErroVetor(
                        f"só mapa tem campo, e isso é {nome_tipo(colecao)}",
                        linha)
            return

        if tipo == "expressao":
            self.avaliar(comando[1], ambiente)
            return

        raise ErroVetor(f"comando desconhecido: {tipo}", comando[-1])

    # ---- avaliação de expressões ----

    def avaliar(self, expr, ambiente):
        tipo = expr[0]

        if tipo in ("numero", "texto", "booleano"):
            return expr[1]
        if tipo == "nulo":
            return None
        if tipo == "nome":
            return ambiente.buscar(expr[1], expr[2])
        if tipo == "lista":
            return [self.avaliar(item, ambiente) for item in expr[1]]
        if tipo == "mapa":
            return {chave: self.avaliar(valor, ambiente)
                    for chave, valor in expr[1]}
        if tipo == "nao":
            return not eh_verdadeiro(self.avaliar(expr[1], ambiente))
        if tipo == "negativo":
            valor = self.avaliar(expr[1], ambiente)
            if not isinstance(valor, (int, float)) or isinstance(valor, bool):
                raise ErroVetor(
                    f"só número tem sinal de menos, e isso é {nome_tipo(valor)}",
                    expr[2])
            return -valor
        if tipo == "e":
            esquerda = self.avaliar(expr[1], ambiente)
            if not eh_verdadeiro(esquerda):
                return False
            return eh_verdadeiro(self.avaliar(expr[2], ambiente))
        if tipo == "ou":
            esquerda = self.avaliar(expr[1], ambiente)
            if eh_verdadeiro(esquerda):
                return True
            return eh_verdadeiro(self.avaliar(expr[2], ambiente))
        if tipo == "binaria":
            return self.operacao_binaria(expr, ambiente)
        if tipo == "indice":
            colecao = self.avaliar(expr[1], ambiente)
            indice = self.avaliar(expr[2], ambiente)
            linha = expr[3]
            if isinstance(colecao, (list, str)):
                if not isinstance(indice, int) or isinstance(indice, bool):
                    raise ErroVetor(
                        "o índice da lista é um número inteiro, começando em 0",
                        linha)
                if not -len(colecao) <= indice < len(colecao):
                    raise ErroVetor(
                        f"índice {indice} fora da lista "
                        f"(ela tem {len(colecao)} item(ns), de 0 a "
                        f"{len(colecao) - 1})", linha)
                return colecao[indice]
            if isinstance(colecao, dict):
                if indice not in colecao:
                    raise ErroVetor(
                        f"o mapa não tem a chave '{indice}'", linha)
                return colecao[indice]
            raise ErroVetor(
                f"só lista, texto ou mapa usa [índice], e isso é "
                f"{nome_tipo(colecao)}", linha)
        if tipo == "campo":
            colecao = self.avaliar(expr[1], ambiente)
            campo = expr[2]
            if isinstance(colecao, dict):
                if campo not in colecao:
                    raise ErroVetor(
                        f"o mapa não tem o campo '{campo}'", expr[3])
                return colecao[campo]
            raise ErroVetor(
                f"só mapa tem campo com '.', e isso é {nome_tipo(colecao)}",
                expr[3])
        if tipo == "chamada":
            return self.chamar(expr, ambiente)

        raise ErroVetor(f"expressão desconhecida: {tipo}", expr[-1])

    def operacao_binaria(self, expr, ambiente):
        _, op, expr_esq, expr_dir, linha = expr
        esq = self.avaliar(expr_esq, ambiente)
        dir_ = self.avaliar(expr_dir, ambiente)

        if op in ("==", "!="):
            # verdadeiro não é igual ao número 1 na Vetor
            if isinstance(esq, bool) != isinstance(dir_, bool):
                igual = False
            else:
                igual = esq == dir_
            return igual if op == "==" else not igual

        if op == "+":
            if isinstance(esq, str) or isinstance(dir_, str):
                return formatar(esq) + formatar(dir_)
            if isinstance(esq, list) and isinstance(dir_, list):
                return esq + dir_
            if self._sao_numeros(esq, dir_):
                return esq + dir_
            raise ErroVetor(
                f"não sei somar {nome_tipo(esq)} com {nome_tipo(dir_)}", linha)

        if op in ("-", "*", "/", "%"):
            if not self._sao_numeros(esq, dir_):
                raise ErroVetor(
                    f"'{op}' só funciona com números, e recebi "
                    f"{nome_tipo(esq)} e {nome_tipo(dir_)}", linha)
            if op == "-":
                return esq - dir_
            if op == "*":
                return esq * dir_
            if dir_ == 0:
                raise ErroVetor(
                    "divisão por zero não existe" if op == "/"
                    else "resto de divisão por zero não existe", linha)
            if op == "/":
                return esq / dir_
            return esq % dir_

        if op in ("<", ">", "<=", ">="):
            if not (self._sao_numeros(esq, dir_)
                    or (isinstance(esq, str) and isinstance(dir_, str))):
                raise ErroVetor(
                    f"não sei comparar {nome_tipo(esq)} com "
                    f"{nome_tipo(dir_)} usando '{op}'", linha)
            if op == "<":
                return esq < dir_
            if op == ">":
                return esq > dir_
            if op == "<=":
                return esq <= dir_
            return esq >= dir_

        raise ErroVetor(f"operador desconhecido: {op}", linha)

    @staticmethod
    def _sao_numeros(a, b):
        return isinstance(a, (int, float)) and not isinstance(a, bool) \
            and isinstance(b, (int, float)) and not isinstance(b, bool)

    def chamar(self, expr, ambiente):
        _, expr_funcao, exprs_args, linha = expr
        funcao = self.avaliar(expr_funcao, ambiente)
        argumentos = [self.avaliar(a, ambiente) for a in exprs_args]

        if isinstance(funcao, FuncaoEmbutida):
            return funcao.funcao(self, argumentos, linha)

        if isinstance(funcao, FuncaoVetor):
            if len(argumentos) != len(funcao.parametros):
                nomes = ", ".join(nome for nome, _ in funcao.parametros)
                raise ErroVetor(
                    f"a função '{funcao.nome}' espera "
                    f"{len(funcao.parametros)} valor(es) "
                    f"({nomes}), mas recebeu {len(argumentos)}", linha)
            escopo = Ambiente(funcao.ambiente)
            for (parametro, tipo_param), valor in zip(funcao.parametros, argumentos):
                if tipo_param:
                    conferir_tipo(
                        tipo_param, valor, linha,
                        f"o parâmetro '{parametro}' da função '{funcao.nome}'")
                escopo.definir(parametro, valor, tipo_param)
            try:
                self.executar_bloco(funcao.corpo, escopo)
                resultado = None
            except Retorno as retorno:
                resultado = retorno.valor
            if funcao.tipo_retorno:
                conferir_tipo(
                    funcao.tipo_retorno, resultado, linha,
                    f"o retorno da função '{funcao.nome}'")
            return resultado

        raise ErroVetor(
            f"isso não é uma função, é {nome_tipo(funcao)}; "
            f"só função se chama com ()", linha)

    # ---- rotas: achar, chamar por dentro e gerar a tela ----

    def _achar_rota(self, metodo, caminho):
        """Acha a rota que combina com método+caminho (com :parametro)."""
        for (metodo_rota, padrao), corpo in self.rotas.items():
            if metodo_rota != metodo:
                continue
            if padrao == "/" and caminho == "/":
                return corpo, {}
            partes_padrao = [x for x in padrao.split("/") if x != ""]
            partes_caminho = [x for x in caminho.split("/") if x != ""]
            if len(partes_padrao) != len(partes_caminho):
                continue
            capturados = {}
            combinou = True
            for parte_padrao, parte_caminho in zip(
                    partes_padrao, partes_caminho):
                if parte_padrao.startswith(":") and len(parte_padrao) > 1:
                    capturados[parte_padrao[1:]] = parte_caminho
                elif parte_padrao != parte_caminho:
                    combinou = False
                    break
            if combinou:
                return corpo, capturados
        return None, {}

    def _chamar_rota_interna(self, metodo, endereco, dados, linha):
        """busca/envia_post/apaga para a própria API, sem ir para a rede."""
        analisado = urlparse(endereco)
        caminho = unquote(analisado.path)
        achado, parametros = self._achar_rota(metodo, caminho)
        if achado is None:
            raise ErroVetor(
                f"a rota {metodo} {caminho} não existe neste programa",
                linha)
        escopo = Ambiente(self.global_)
        escopo.definir("metodo", metodo)
        escopo.definir("caminho", caminho)
        escopo.definir("corpo", json.dumps(
            para_json(dados), ensure_ascii=False) if dados is not None else "")
        escopo.definir("dados", dados)
        escopo.definir("parametros", parametros)
        escopo.definir("busca", dict(parse_qsl(
            analisado.query, keep_blank_values=True)))
        escopo.definir("cabecalhos", {})
        # v0.5: os mesmos dados da rota também em inglês.
        escopo.definir("method", metodo)
        escopo.definir("path", caminho)
        escopo.definir("body", escopo.valores["corpo"])
        escopo.definir("data", dados)
        escopo.definir("params", parametros)
        escopo.definir("query_params", escopo.valores["busca"])
        escopo.definir("headers", {})
        for nome_parametro, valor_parametro in parametros.items():
            escopo.definir(nome_parametro, valor_parametro)
        self.dentro_de_rota += 1
        try:
            self.executar_bloco(achado, escopo)
            return None
        except Resposta as resposta:
            if resposta.status >= 400:
                mensagem = resposta.conteudo
                try:
                    mensagem = json.loads(resposta.conteudo).get(
                        "erro", mensagem)
                except (json.JSONDecodeError, AttributeError):
                    pass
                raise ErroVetor(str(mensagem), linha)
            if "application/json" in resposta.tipo_conteudo:
                try:
                    return json.loads(resposta.conteudo)
                except json.JSONDecodeError:
                    return resposta.conteudo
            return resposta.conteudo
        finally:
            self.dentro_de_rota -= 1

    # ---- app instalável (PWA): manifest, service worker, ícones ----

    def _exigir_app(self, linha=None):
        if not self.app_info:
            raise ErroVetor(
                'defina o app antes, exemplo: app("Loja do Cleiton", '
                '"#16a34a")', linha)
        return self.app_info

    def _endereco_inicial_app(self):
        if "/" in self.paginas:
            return "/"
        return sorted(self.paginas)[0] if self.paginas else "/"

    def gerar_manifest(self, linha=None, exportado=False):
        """manifest.json do app instalável (nome, ícone, tela cheia)."""
        info = self._exigir_app(linha)
        nome = info["nome"]
        curto = nome.split()[0] if nome.split() else nome
        if len(curto) > 12:
            curto = curto[:12]
        descricao = info["descricao"] or (
            f"App feito com a Vetor: {nome}" if IDIOMA != "en"
            else f"App built with Vetor: {nome}")
        inicial = "./" if exportado else self._endereco_inicial_app()
        return {
            "name": nome,
            "short_name": curto,
            "description": descricao,
            "lang": "en" if IDIOMA == "en" else "pt-BR",
            "id": inicial,
            "start_url": inicial,
            "scope": "./" if exportado else "/",
            "display": "standalone",
            "orientation": "portrait",
            "background_color": "#ffffff",
            "theme_color": info["cor"],
            "icons": [
                {"src": "icone-192.png", "sizes": "192x192",
                 "type": "image/png", "purpose": "any"},
                {"src": "icone-512.png", "sizes": "512x512",
                 "type": "image/png", "purpose": "any"},
                {"src": "icone-maskable-512.png", "sizes": "512x512",
                 "type": "image/png", "purpose": "maskable"},
            ],
        }

    def gerar_service_worker(self, linha=None, exportado=False):
        """Service worker: guarda a tela e funciona offline.

        A página e os ícones ficam guardados no celular. Chamadas de
        API tentam a rede primeiro e, sem internet, usam a última
        resposta guardada (listar produtos offline, por exemplo).
        Criar/apagar (POST/DELETE) precisa de internet e do servidor.
        """
        info = self._exigir_app(linha)
        inicial = "./" if exportado else self._endereco_inicial_app()
        versao_cache = hashlib.sha256(
            (info["nome"] + info["cor"] + VERSAO).encode("utf-8")
        ).hexdigest()[:12]
        arquivos = [inicial, "manifest.json", "icone-192.png",
                    "icone-512.png", "icone-maskable-512.png"]
        return """// Service worker gerado pela Vetor — app instalável e offline.
const CACHE = "vetor-app-__VERSAO__";
const ARQUIVOS = __ARQUIVOS__;
const INICIAL = __INICIAL__;
self.addEventListener("install", (evento) => {
  evento.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(ARQUIVOS))
      .then(() => self.skipWaiting()));
});
self.addEventListener("activate", (evento) => {
  evento.waitUntil(
    caches.keys()
      .then((nomes) => Promise.all(
        nomes.filter((n) => n !== CACHE).map((n) => caches.delete(n))))
      .then(() => self.clients.claim()));
});
self.addEventListener("fetch", (evento) => {
  const pedido = evento.request;
  if (pedido.method !== "GET") return;  // criar/apagar: só com internet
  const endereco = new URL(pedido.url);
  if (endereco.pathname.startsWith("/api/")) {
    // API: rede primeiro; sem internet, a última resposta guardada.
    evento.respondWith(
      fetch(pedido).then((resposta) => {
        const copia = resposta.clone();
        caches.open(CACHE).then((cache) => cache.put(pedido, copia));
        return resposta;
      }).catch(() => caches.match(pedido).then((guardada) =>
        guardada || new Response(
          JSON.stringify({erro: "sem internet no momento"}),
          {status: 503, headers: {"Content-Type": "application/json"}}))));
    return;
  }
  if (pedido.mode === "navigate") {
    // Tela: rede primeiro; offline, abre a tela guardada.
    evento.respondWith(
      fetch(pedido).then((resposta) => {
        const copia = resposta.clone();
        caches.open(CACHE).then((cache) => cache.put(INICIAL, copia));
        return resposta;
      }).catch(() => caches.match(INICIAL)));
    return;
  }
  // Ícones e manifest: guardado primeiro, rede depois.
  evento.respondWith(
    caches.match(pedido).then((guardada) => guardada || fetch(pedido)));
});
""".replace("__VERSAO__", versao_cache) \
   .replace("__ARQUIVOS__", json.dumps(arquivos)) \
   .replace("__INICIAL__", json.dumps(inicial))

    def gerar_icone_png(self, tamanho, maskable=False):
        """Ícone PNG do app, desenhado na hora (letra V na cor do app)."""
        info = self.app_info or {"cor": self.cor_tema}
        cor = info["cor"].lstrip("#")
        if len(cor) == 3:
            cor = "".join(c * 2 for c in cor)
        fundo = tuple(int(cor[i:i + 2], 16) for i in (0, 2, 4))
        branco = (255, 255, 255)

        def distancia_segmento(px, py, ax, ay, bx, by):
            dx, dy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy)
                             / (dx * dx + dy * dy)))
            return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

        # Letra V: duas linhas se encontrando embaixo. No ícone
        # "maskable" o desenho fica menor, longe das bordas cortadas.
        margem = 0.30 if maskable else 0.22
        esquerda = (margem, margem)
        direita = (1 - margem, margem)
        ponta = (0.5, 1 - margem)
        grossura = 0.075 if maskable else 0.09
        linhas = []
        for y in range(tamanho):
            linha_bytes = bytearray(b"\x00")
            py = (y + 0.5) / tamanho
            for x in range(tamanho):
                px = (x + 0.5) / tamanho
                distancia = min(
                    distancia_segmento(px, py, *esquerda, *ponta),
                    distancia_segmento(px, py, *direita, *ponta))
                linha_bytes += bytes(branco if distancia <= grossura
                                     else fundo)
            linhas.append(bytes(linha_bytes))

        def pedaco(tipo, dados):
            return (struct.pack(">I", len(dados)) + tipo + dados
                    + struct.pack(">I", zlib.crc32(tipo + dados) & 0xffffffff))

        cabecalho = struct.pack(">IIBBBBB", tamanho, tamanho, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + pedaco(b"IHDR", cabecalho)
                + pedaco(b"IDAT", zlib.compress(b"".join(linhas), 9))
                + pedaco(b"IEND", b""))

    def _cabecalho_app_html(self):
        if not self.app_info:
            return ""
        cor = html.escape(self.app_info["cor"], quote=True)
        return (
            f'<meta name="theme-color" content="{cor}">\n'
            '<meta name="mobile-web-app-capable" content="yes">\n'
            '<meta name="apple-mobile-web-app-capable" content="yes">\n'
            '<meta name="apple-mobile-web-app-status-bar-style" '
            'content="default">\n'
            '<link rel="manifest" href="manifest.json">\n'
            '<link rel="icon" type="image/png" sizes="192x192" '
            'href="icone-192.png">\n'
            '<link rel="apple-touch-icon" href="icone-192.png">\n')

    def _banner_instalar_html(self):
        if not self.app_info:
            return ""
        if IDIOMA == "en":
            texto = "Install this app on your phone"
            botao = "Install app"
        else:
            texto = "Instale este app no seu celular"
            botao = "Instalar app"
        return (
            '<div id="instalar-app" class="instalar-app" hidden>'
            f"<span>{html.escape(texto)}</span>"
            f'<button type="button" id="botao-instalar-app">{botao}</button>'
            "</div>\n")

    def _script_app_html(self):
        if not self.app_info:
            return ""
        return """<script>
// App instalável (PWA) gerado pela Vetor: registra o service worker
// (offline) e mostra o botão Instalar quando o navegador oferece.
(function () {
  var banner = document.getElementById("instalar-app");
  var botao = document.getElementById("botao-instalar-app");
  var eventoInstalar = null;
  var jaInstalado = window.matchMedia("(display-mode: standalone)").matches
    || window.navigator.standalone === true;
  if ("serviceWorker" in navigator && window.isSecureContext) {
    window.addEventListener("load", function () {
      navigator.serviceWorker.register("sw.js").catch(function () {});
    });
  }
  window.addEventListener("beforeinstallprompt", function (evento) {
    evento.preventDefault();
    eventoInstalar = evento;
    if (banner && !jaInstalado) banner.hidden = false;
  });
  if (botao) botao.addEventListener("click", function () {
    if (!eventoInstalar) return;
    eventoInstalar.prompt();
    eventoInstalar.userChoice.then(function () {
      eventoInstalar = null;
      if (banner) banner.hidden = true;
    });
  });
  window.addEventListener("appinstalled", function () {
    if (banner) banner.hidden = true;
  });
})();
</script>
"""

    def exportar_app(self, pasta, linha=None):
        """Exporta a pasta do app pronta (tela + manifest + offline).

        Gera index.html, manifest.json, sw.js, ícones, o programa .vt,
        o vetor.py e um INICIAR-APP.bat. A tela exportada abre offline;
        a API/banco continuam no servidor da Vetor (rode o programa ou
        hospede a pasta junto do servidor) — está explicado no
        LEIA-ME-APP.txt gerado.
        """
        info = self._exigir_app(linha)
        if not self.paginas:
            raise ErroVetor(
                'o app precisa de uma tela: crie pagina "/" { ... } '
                "antes de exportar", linha)
        pasta = os.path.abspath(pasta)
        os.makedirs(pasta, exist_ok=True)
        inicial = self._endereco_inicial_app()
        arquivos = {
            "index.html": self.gerar_html_pagina(inicial, linha),
            "manifest.json": json.dumps(
                self.gerar_manifest(linha, exportado=True),
                ensure_ascii=False, indent=2),
            "sw.js": self.gerar_service_worker(linha, exportado=True),
            "LEIA-ME-APP.txt": (
                f"{info['nome']} — app feito com a Vetor\n\n"
                "Esta pasta é o app exportado: index.html (a tela), "
                "manifest.json\n(nome, ícone e tela cheia), sw.js "
                "(funciona offline) e os ícones.\n\n"
                "Para instalar no celular Android: hospede esta pasta "
                "num endereço\nHTTPS (ou rode o servidor da Vetor), abra "
                "o endereço no Chrome do\ncelular e toque em "
                "\"Instalar app\". Ele vira ícone na tela inicial.\n\n"
                "Atenção: listar produtos guardados abre offline, mas "
                "adicionar/apagar\nusa a API e o banco do servidor da "
                "Vetor. Para rodar tudo junto no PC,\ndê dois cliques em "
                "INICIAR-APP.bat (precisa do Python) ou rode:\n"
                "  python3 vetor.py app.vt\n"
                "e abra http://localhost:8080\n"),
            "INICIAR-APP.bat": (
                "@echo off\r\ncd /d %~dp0\r\n"
                "where py >nul 2>nul && py -3 app.vt || python app.vt\r\n"
                "pause\r\n"),
        }
        for nome_arquivo, conteudo in arquivos.items():
            with open(os.path.join(pasta, nome_arquivo), "w",
                      encoding="utf-8") as arquivo:
                arquivo.write(conteudo)
        for nome_arquivo, tamanho, maskable in (
                ("icone-192.png", 192, False),
                ("icone-512.png", 512, False),
                ("icone-maskable-512.png", 512, True)):
            with open(os.path.join(pasta, nome_arquivo), "wb") as arquivo:
                arquivo.write(self.gerar_icone_png(tamanho, maskable))
        # Programa e interpretador juntos: a pasta roda o sistema todo.
        if self.caminho_programa and os.path.isfile(self.caminho_programa):
            shutil.copyfile(self.caminho_programa,
                            os.path.join(pasta, "app.vt"))
        try:
            shutil.copyfile(os.path.abspath(__file__),
                            os.path.join(pasta, "vetor.py"))
        except OSError:
            pass
        self.app_exportado = True
        print(f"App '{info['nome']}' exportado para {pasta}")
        print("  index.html, manifest.json, sw.js, ícones, app.vt, "
              "vetor.py, INICIAR-APP.bat")
        return pasta

    def gerar_html_pagina(self, caminho, linha=None):
        """Compila pagina { ... } para HTML+CSS+JS, já com os dados."""
        corpo = self.paginas[caminho]

        # Estado da tela: 'estado x = ...' e 'campo nome' no topo da pagina.
        declaracoes = []  # (nome, expr_inicial_ou_None, linha)
        for comando in corpo:
            if comando[0] == "estado":
                declaracoes.append((comando[1], comando[2], comando[3]))
            elif comando[0] == "campo":
                declaracoes.append((comando[1], None, comando[4]))
        nomes_estado = [nome for nome, _, _ in declaracoes]
        if len(set(nomes_estado)) != len(nomes_estado):
            raise ErroVetor(
                "estado/campo repetido na pagina; cada nome uma vez só",
                linha)

        def conferir_aninhados(comandos):
            for comando in comandos:
                if comando[0] in ("estado", "campo"):
                    raise ErroVetor(
                        f"'{comando[0]}' fica no topo da pagina, "
                        f"fora de cartao/se/para", comando[-1])
                for parte in comando[1:]:
                    if isinstance(parte, list):
                        conferir_aninhados(
                            [p for p in parte if isinstance(p, tuple)])
        for comando in corpo:
            if comando[0] in ("cartao", "linha"):
                conferir_aninhados(comando[1])
            elif comando[0] == "se":
                conferir_aninhados(comando[2])
                conferir_aninhados(comando[3])
            elif comando[0] == "para":
                conferir_aninhados(comando[3])

        ambiente = Ambiente(self.global_)
        for nome, expr_inicial, linha_decl in declaracoes:
            valor = self.avaliar(expr_inicial, self.global_) \
                if expr_inicial is not None else ""
            ambiente.definir(nome, valor)

        # ao_abrir roda também no servidor: a página já chega com os
        # dados (produtos do banco, por exemplo) no HTML inicial.
        for comando in corpo:
            if comando[0] == "ao_abrir":
                self.executar_bloco(comando[1], Ambiente(ambiente))

        estado_inicial = {
            nome: para_json(ambiente.valores.get(nome))
            for nome in nomes_estado
        }
        titulo_aba = self.app_info["nome"] if self.app_info else "Vetor"
        for comando in corpo:
            if comando[0] == "titulo" and not self.app_info:
                try:
                    titulo_aba = formatar(self.avaliar(comando[1], ambiente))
                except ErroVetor:
                    pass
                break

        contador_acao = [0]
        html_inicial = self._renderizar_tela(corpo, ambiente, contador_acao)
        script = gerar_script_pagina(corpo, estado_inicial)
        return MODELO_PAGINA.replace("__COR__", self.cor_tema) \
            .replace("__TITULO__", html.escape(titulo_aba)) \
            .replace("__CABECALHO_APP__", self._cabecalho_app_html()) \
            .replace("__INSTALAR_APP__", self._banner_instalar_html()) \
            .replace("__CONTEUDO__", html_inicial) \
            .replace("__SCRIPT_APP__", self._script_app_html()) \
            .replace("__SCRIPT__", script)

    def _renderizar_tela(self, comandos, ambiente, contador_acao):
        """Desenha a tela no servidor (HTML inicial, antes do JavaScript)."""
        partes = []
        for comando in comandos:
            tipo = comando[0]
            if tipo in ("estado", "ao_abrir"):
                continue
            if tipo == "titulo":
                partes.append("<h1>{}</h1>".format(html.escape(
                    formatar(self.avaliar(comando[1], ambiente)))))
            elif tipo == "subtitulo":
                partes.append("<h2>{}</h2>".format(html.escape(
                    formatar(self.avaliar(comando[1], ambiente)))))
            elif tipo == "texto":
                partes.append("<p>{}</p>".format(html.escape(
                    formatar(self.avaliar(comando[1], ambiente)))))
            elif tipo == "imagem":
                partes.append('<img class="imagem" src="{}" alt="">'.format(
                    html.escape(formatar(
                        self.avaliar(comando[1], ambiente)), quote=True)))
            elif tipo == "link":
                partes.append('<a class="link" href="{}">{}</a>'.format(
                    html.escape(formatar(
                        self.avaliar(comando[2], ambiente)), quote=True),
                    html.escape(formatar(
                        self.avaliar(comando[1], ambiente)))))
            elif tipo == "botao":
                indice = contador_acao[0]
                contador_acao[0] += 1
                partes.append(
                    '<button class="botao" data-acao="{}">{}</button>'.format(
                        indice, html.escape(formatar(
                            self.avaliar(comando[1], ambiente)))))
            elif tipo == "campo":
                _, nome, placeholder, tipo_campo, _linha = comando
                tipo_html = {"texto": "text", "numero": "text",
                             "senha": "password", "email": "email"}[tipo_campo]
                extra = ' inputmode="decimal"' if tipo_campo == "numero" else ""
                rotulo = "<span>{}</span>".format(html.escape(placeholder)) \
                    if placeholder else ""
                partes.append(
                    '<label class="campo">{}<input data-campo="{}" '
                    'type="{}"{} placeholder="{}" value="{}"></label>'.format(
                        rotulo, html.escape(nome, quote=True), tipo_html,
                        extra, html.escape(placeholder or "", quote=True),
                        html.escape(formatar(
                            ambiente.valores.get(nome, "")), quote=True)))
            elif tipo in ("cartao", "linha"):
                partes.append('<div class="{}">{}</div>'.format(
                    tipo, self._renderizar_tela(
                        comando[1], ambiente, contador_acao)))
            elif tipo == "se":
                _, condicao, entao, senao, _linha = comando
                ramo = entao if eh_verdadeiro(
                    self.avaliar(condicao, ambiente)) else senao
                partes.append(self._renderizar_tela(
                    ramo, Ambiente(ambiente), contador_acao))
            elif tipo == "para":
                _, nome, expr, corpo_para, linha_para = comando
                iteravel = self.avaliar(expr, ambiente)
                if not isinstance(iteravel, (list, str)):
                    raise ErroVetor(
                        f"'para ... em' funciona com lista ou texto, "
                        f"não com {nome_tipo(iteravel)}", linha_para)
                for item in iteravel:
                    escopo = Ambiente(ambiente)
                    escopo.definir(nome, item)
                    partes.append(self._renderizar_tela(
                        corpo_para, escopo, contador_acao))
            else:
                # var, função, atribuição... rodam normal na geração.
                self.executar_comando(comando, ambiente)
        return "".join(partes)

    # ---- servidor HTTP (backend + telas) ----

    def iniciar_servidor(self, linha=None):
        if not self.rotas and not self.pasta_estatica and not self.paginas:
            raise ErroVetor(
                "nenhuma rota ou pagina criada; crie pelo menos uma com "
                "rota GET \"/\" { responde \"Olá\" } ou pagina \"/\" { ... } "
                "antes de iniciar()",
                linha)
        porta = self.porta if self.porta is not None else 8080
        interpretador = self

        class Manipulador(BaseHTTPRequestHandler):
            def _tratar(self, metodo):
                endereco = urlparse(self.path)
                caminho = unquote(endereco.path)
                busca = dict(parse_qsl(endereco.query, keep_blank_values=True))
                tamanho_corpo = int(self.headers.get("Content-Length") or 0)
                corpo = ""
                if tamanho_corpo > 0:
                    corpo = self.rfile.read(tamanho_corpo).decode(
                        "utf-8", errors="replace")
                dados = None
                if corpo.strip():
                    try:
                        dados = json.loads(corpo)
                    except json.JSONDecodeError:
                        dados = None

                # App instalável (PWA): manifest, service worker, ícones.
                if metodo == "GET" and interpretador.app_info:
                    if caminho in ("/manifest.json", "/manifest.webmanifest"):
                        self._enviar(
                            200,
                            json.dumps(interpretador.gerar_manifest(),
                                       ensure_ascii=False, indent=2),
                            "application/manifest+json; charset=utf-8",
                            {"Cache-Control": "no-cache"})
                        return
                    if caminho in ("/sw.js", "/service-worker.js"):
                        self._enviar(
                            200, interpretador.gerar_service_worker(),
                            "application/javascript; charset=utf-8",
                            {"Cache-Control": "no-cache",
                             "Service-Worker-Allowed": "/"})
                        return
                    icones = {"/icone-192.png": (192, False),
                              "/icone-512.png": (512, False),
                              "/icone-maskable-512.png": (512, True),
                              "/favicon.ico": (192, False)}
                    if caminho in icones:
                        tamanho_icone, maskable = icones[caminho]
                        self._enviar_bytes(
                            200,
                            interpretador.gerar_icone_png(
                                tamanho_icone, maskable),
                            "image/png",
                            {"Cache-Control": "public, max-age=86400"})
                        return

                # Tela da Vetor: pagina "/" { ... } vira HTML+CSS+JS.
                if metodo == "GET" and caminho in interpretador.paginas:
                    try:
                        pagina_html = interpretador.gerar_html_pagina(caminho)
                    except Exception as erro:  # erro da tela vira 500, não cai
                        self._enviar(
                            500,
                            json.dumps({"erro": str(erro)},
                                       ensure_ascii=False),
                            "application/json; charset=utf-8")
                        return
                    self._enviar(200, pagina_html,
                                 "text/html; charset=utf-8")
                    return

                corpo_rota, parametros = interpretador._achar_rota(
                    metodo, caminho)
                if corpo_rota is None:
                    if metodo == "GET" and interpretador.pasta_estatica \
                            and self._servir_estatico(caminho):
                        return
                    self._enviar(
                        404,
                        json.dumps(
                            {"erro": f"rota {metodo} {caminho} não existe"},
                            ensure_ascii=False),
                        "application/json; charset=utf-8")
                    return

                escopo = Ambiente(interpretador.global_)
                escopo.definir("metodo", metodo)
                escopo.definir("caminho", caminho)
                escopo.definir("corpo", corpo)
                escopo.definir("dados", dados)
                escopo.definir("parametros", parametros)
                escopo.definir("busca", busca)
                escopo.definir("cabecalhos", {k.lower(): v for k, v in self.headers.items()})
                # v0.5: os mesmos dados da rota também em inglês.
                escopo.definir("method", metodo)
                escopo.definir("path", caminho)
                escopo.definir("body", corpo)
                escopo.definir("data", dados)
                escopo.definir("params", parametros)
                escopo.definir("query_params", busca)
                escopo.definir("headers", escopo.valores["cabecalhos"])
                for nome_parametro, valor_parametro in parametros.items():
                    escopo.definir(nome_parametro, valor_parametro)
                interpretador.dentro_de_rota += 1
                try:
                    interpretador.executar_bloco(corpo_rota, escopo)
                    # Rota que termina sem 'responde' responde vazio.
                    self._enviar(200, "", "text/html; charset=utf-8")
                except Resposta as resposta:
                    self._enviar(resposta.status, resposta.conteudo,
                                 resposta.tipo_conteudo)
                except ErroVetor as erro:
                    self._enviar(
                        500,
                        json.dumps({"erro": str(erro)}, ensure_ascii=False),
                        "application/json; charset=utf-8")
                except Lancamento as lancamento:
                    self._enviar(
                        500,
                        json.dumps(
                            {"erro": formatar(lancamento.valor)},
                            ensure_ascii=False),
                        "application/json; charset=utf-8")
                finally:
                    interpretador.dentro_de_rota -= 1

            def _servir_estatico(self, caminho):
                pasta = interpretador.pasta_estatica
                relativo = caminho.lstrip("/") or "index.html"
                destino = os.path.realpath(os.path.join(pasta, relativo))
                # Nunca sair da pasta pública (proteção contra ../).
                if os.path.commonpath([pasta, destino]) != pasta:
                    return False
                if os.path.isdir(destino):
                    destino = os.path.join(destino, "index.html")
                if not os.path.isfile(destino):
                    return False
                tipo_conteudo = mimetypes.guess_type(destino)[0] \
                    or "application/octet-stream"
                if tipo_conteudo.startswith("text/") or \
                        tipo_conteudo in ("application/json", "application/javascript"):
                    tipo_conteudo += "; charset=utf-8"
                with open(destino, "rb") as arquivo:
                    dados = arquivo.read()
                self._enviar_bytes(200, dados, tipo_conteudo)
                return True

            def _enviar(self, status, conteudo, tipo_conteudo,
                        cabecalhos_extra=None):
                self._enviar_bytes(status, conteudo.encode("utf-8"),
                                   tipo_conteudo, cabecalhos_extra)

            def _enviar_bytes(self, status, dados, tipo_conteudo,
                              cabecalhos_extra=None):
                self.send_response(status)
                self.send_header("Content-Type", tipo_conteudo)
                self.send_header("Content-Length", str(len(dados)))
                # CORS ligado por padrão: site/aplicativo de outra origem
                # consegue consumir a API sem configuração extra.
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header(
                    "Access-Control-Allow-Methods",
                    "GET, POST, PUT, DELETE, PATCH, OPTIONS")
                self.send_header(
                    "Access-Control-Allow-Headers",
                    "Content-Type, Authorization")
                for nome_cab, valor_cab in (cabecalhos_extra or {}).items():
                    self.send_header(nome_cab, valor_cab)
                self.end_headers()
                self.wfile.write(dados)

            def do_OPTIONS(self):
                self._enviar(204, "", "text/plain; charset=utf-8")

            def do_GET(self):
                self._tratar("GET")

            def do_POST(self):
                self._tratar("POST")

            def do_PUT(self):
                self._tratar("PUT")

            def do_DELETE(self):
                self._tratar("DELETE")

            def do_PATCH(self):
                self._tratar("PATCH")

            def log_message(self, formato, *args):
                print(f"  {self.command} {self.path}", flush=True)

        try:
            servidor_http = ThreadingHTTPServer(("", porta), Manipulador)
        except OSError:
            raise ErroVetor(
                f"a porta {porta} já está sendo usada por outro programa; "
                f"tente outra, exemplo: servidor(8081)", linha)

        print(f"Servidor Vetor rodando em http://localhost:{porta}", flush=True)
        if self.app_info:
            print(f"  app instalável: {self.app_info['nome']} "
                  f"(manifest.json + sw.js + ícones; instale pelo "
                  f"Chrome no endereço HTTPS)", flush=True)
        for caminho in sorted(self.paginas):
            print(f"  pagina {caminho}  (abra no navegador)", flush=True)
        for metodo, caminho in sorted(self.rotas):
            print(f"  rota {metodo} {caminho}", flush=True)
        if self.pasta_estatica:
            print(f"  arquivos estáticos de {self.pasta_estatica}", flush=True)
        print("Aperte Ctrl+C para parar.", flush=True)
        try:
            servidor_http.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor encerrado.")
        finally:
            servidor_http.server_close()


# ---------------------------------------------------------------------------
# Frontend — pagina { ... } compilada para HTML + CSS + JavaScript
#
# A tela é escrita na própria Vetor, em português. O servidor gera o HTML
# inicial já com os dados (ao_abrir roda no servidor) e o JavaScript gerado
# cuida da reatividade: mudou o estado, a tela redesenha sem recarregar.
# busca/envia_post/envia_put/apaga chamam a API da própria Vetor.
# ---------------------------------------------------------------------------

MODELO_PAGINA = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITULO__</title>
__CABECALHO_APP__<style>
:root { --cor: __COR__; }
* { box-sizing: border-box; }
body {
  margin: 0; border-top: 6px solid var(--cor);
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  background: #f6f7f9; color: #1f2430; line-height: 1.5;
}
#app { max-width: 720px; margin: 0 auto; padding: 24px 16px 48px; }
h1 { color: var(--cor); font-size: 2rem; margin: 8px 0 4px; }
h2 { font-size: 1.3rem; margin: 24px 0 8px; }
p { margin: 6px 0; }
.cartao {
  background: #fff; border-radius: 12px; padding: 16px;
  margin: 12px 0; box-shadow: 0 1px 4px rgba(0,0,0,.08);
}
.cartao p:first-child { font-weight: 600; font-size: 1.1rem; margin-top: 0; }
.linha { display: flex; gap: 12px; flex-wrap: wrap; align-items: center; }
.botao {
  background: var(--cor); color: #fff; border: 0; border-radius: 8px;
  padding: 10px 18px; font-size: 1rem; cursor: pointer; margin: 6px 6px 6px 0;
}
.botao:hover { filter: brightness(1.12); }
.botao:active { transform: translateY(1px); }
.campo { display: block; margin: 12px 0; }
.campo span { display: block; font-weight: 600; margin-bottom: 4px; }
.campo input {
  width: 100%; padding: 11px 12px; font-size: 1rem;
  border: 1px solid #c9ced6; border-radius: 8px; background: #fff;
}
.campo input:focus { outline: 2px solid var(--cor); border-color: var(--cor); }
.imagem { max-width: 100%; border-radius: 12px; margin: 12px 0; }
.link { color: var(--cor); font-weight: 600; }
.instalar-app {
  max-width: 720px; margin: 16px auto 0; padding: 12px 16px;
  background: #fff; border: 2px solid var(--cor); border-radius: 12px;
  display: flex; gap: 12px; align-items: center; justify-content: space-between;
  font-weight: 600;
}
.instalar-app[hidden] { display: none; }
.instalar-app button {
  background: var(--cor); color: #fff; border: 0; border-radius: 8px;
  padding: 10px 18px; font-size: 1rem; font-weight: 700; cursor: pointer;
  white-space: nowrap;
}
@media (max-width: 560px) {
  h1 { font-size: 1.6rem; }
  .botao { width: 100%; margin-right: 0; }
  .cartao .botao { width: auto; }
}
</style>
</head>
<body>
__INSTALAR_APP__<main id="app">__CONTEUDO__</main>
<script>
__SCRIPT__
</script>
__SCRIPT_APP__
</body>
</html>
"""

# Funções da Vetor que na tela chamam a API (assíncronas, com await).
FUNCOES_API_TELA = {"busca", "envia_post", "envia_put", "apaga",
                   "fetch_get", "fetch", "post", "put", "delete"}

# Nome na Vetor -> nome no JavaScript gerado (o resto mantém o nome,
# e a biblioteca da tela define a função com o mesmo nome).
MAPA_EMBUTIDAS_JS = {
    "texto": "fmt", "string": "fmt",
    "imprime": "console.log", "print": "console.log",
    "alerta": "alert", "alert": "alert",
    "raiz": "Math.sqrt", "sqrt": "Math.sqrt",
    "potencia": "Math.pow", "power": "Math.pow",
    "para_json": "JSON.stringify", "to_json": "JSON.stringify",
    "de_json": "JSON.parse", "from_json": "JSON.parse",
    # aliases em inglês -> função da biblioteca da tela (nome em português)
    "length": "tamanho", "len": "tamanho",
    "append": "adiciona", "push": "adiciona",
    "number": "numero", "type": "tipo", "get": "pega", "has": "tem",
    "uppercase": "maiusculo", "lowercase": "minusculo",
    "contains": "contem", "replace": "substitui",
    "split": "divide", "join": "junta",
    "round": "arredonda", "random": "aleatorio",
    "fetch_get": "busca", "fetch": "busca",
    "post": "envia_post", "put": "envia_put", "delete": "apaga",
}

BIBLIOTECA_TELA_JS = """
function esc(v) {
  return String(v).replace(/&/g, "&amp;").replace(/</g, "&lt;")
    .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}
function fmt(v) {
  if (v === null || v === undefined) return "nulo";
  if (v === true) return "verdadeiro";
  if (v === false) return "falso";
  if (Array.isArray(v)) return "[" + v.map(fmt).join(", ") + "]";
  if (typeof v === "object")
    return "{" + Object.keys(v).map(k => '"' + k + '": ' + fmt(v[k])).join(", ") + "}";
  return String(v);
}
function tamanho(v) { return v.length; }
function adiciona(lista, valor) { lista.push(valor); return lista; }
function numero(v) {
  if (typeof v === "number") return v;
  const n = Number(String(v).trim().replace(",", "."));
  if (Number.isNaN(n)) throw new Error("não consegui transformar '" + v + "' em número");
  return n;
}
function tipo(v) {
  if (v === null || v === undefined) return "nulo";
  if (Array.isArray(v)) return "lista";
  return {number: "numero", string: "texto", boolean: "booleano",
          object: "mapa", function: "funcao"}[typeof v] || typeof v;
}
function pega(mapa, chave, padrao) {
  if (mapa && typeof mapa === "object" && chave in mapa && mapa[chave] !== null)
    return mapa[chave];
  return padrao === undefined ? null : padrao;
}
function tem(mapa, chave) {
  return !!(mapa && typeof mapa === "object" && chave in mapa && mapa[chave] !== null);
}
function maiusculo(t) { return String(t).toUpperCase(); }
function minusculo(t) { return String(t).toLowerCase(); }
function contem(a, b) { return a.includes(b); }
function substitui(t, de, para) { return String(t).split(de).join(para); }
function divide(t, sep) { return sep === undefined ? String(t).split(/\\s+/) : String(t).split(sep); }
function junta(lista, sep) { return lista.map(fmt).join(sep === undefined ? "" : sep); }
function arredonda(v, casas) {
  const f = Math.pow(10, casas || 0);
  return Math.round(v * f) / f;
}
function aleatorio(min, max) {
  if (min === undefined) return Math.random();
  return Math.floor(Math.random() * (max - min + 1)) + min;
}
async function chamar_api(metodo, endereco, dados) {
  const opcoes = {method: metodo, headers: {}};
  if (dados !== undefined) {
    opcoes.headers["Content-Type"] = "application/json";
    opcoes.body = JSON.stringify(dados);
  }
  const resposta = await fetch(endereco, opcoes);
  const texto = await resposta.text();
  let valor = texto;
  try { valor = JSON.parse(texto); } catch (e) { /* texto puro */ }
  if (!resposta.ok)
    throw new Error((valor && valor.erro) || ("a API respondeu " + resposta.status));
  return valor;
}
function busca(endereco) { return chamar_api("GET", endereco); }
function envia_post(endereco, dados) { return chamar_api("POST", endereco, dados); }
function envia_put(endereco, dados) { return chamar_api("PUT", endereco, dados); }
function apaga(endereco) { return chamar_api("DELETE", endereco); }
"""


def _js_expr(expr, funcoes_async, permitir_await=True):
    tipo = expr[0]
    if tipo == "numero":
        return repr(expr[1])
    if tipo == "texto":
        return json.dumps(expr[1], ensure_ascii=False)
    if tipo == "booleano":
        return "true" if expr[1] else "false"
    if tipo == "nulo":
        return "null"
    if tipo == "nome":
        return expr[1]
    if tipo == "lista":
        return "[" + ", ".join(
            _js_expr(item, funcoes_async, permitir_await)
            for item in expr[1]) + "]"
    if tipo == "mapa":
        return "{" + ", ".join(
            "{}: {}".format(
                json.dumps(chave, ensure_ascii=False),
                _js_expr(valor, funcoes_async, permitir_await))
            for chave, valor in expr[1]) + "}"
    if tipo == "nao":
        return "(!{})".format(_js_expr(expr[1], funcoes_async, permitir_await))
    if tipo == "negativo":
        return "(-{})".format(_js_expr(expr[1], funcoes_async, permitir_await))
    if tipo in ("e", "ou"):
        op = "&&" if tipo == "e" else "||"
        return "({} {} {})".format(
            _js_expr(expr[1], funcoes_async, permitir_await), op,
            _js_expr(expr[2], funcoes_async, permitir_await))
    if tipo == "binaria":
        op = {"==": "===", "!=": "!=="}.get(expr[1], expr[1])
        return "({} {} {})".format(
            _js_expr(expr[2], funcoes_async, permitir_await), op,
            _js_expr(expr[3], funcoes_async, permitir_await))
    if tipo == "indice":
        return "{}[{}]".format(
            _js_expr(expr[1], funcoes_async, permitir_await),
            _js_expr(expr[2], funcoes_async, permitir_await))
    if tipo == "campo":
        return "{}.{}".format(
            _js_expr(expr[1], funcoes_async, permitir_await), expr[2])
    if tipo == "chamada":
        argumentos = ", ".join(
            _js_expr(arg, funcoes_async, permitir_await) for arg in expr[2])
        if expr[1][0] == "nome":
            nome = expr[1][1]
            chamada = "{}({})".format(MAPA_EMBUTIDAS_JS.get(nome, nome),
                                      argumentos)
            if permitir_await and (nome in FUNCOES_API_TELA
                                   or nome in funcoes_async):
                return "(await {})".format(chamada)
            return chamada
        return "{}({})".format(
            _js_expr(expr[1], funcoes_async, permitir_await), argumentos)
    raise ErroVetor(f"expressão que não sei desenhar na tela: {tipo}",
                    expr[-1])


def _js_comandos(comandos, modo, funcoes_async, nivel_topo=False):
    """Traduz comandos da Vetor para JavaScript.

    modo "desenho": monta o HTML da tela na variável h.
    modo "codigo": código comum (clique, ao_abrir, função).
    """
    linhas = []
    for comando in comandos:
        tipo = comando[0]

        if tipo == "vazio":
            continue
        if tipo in ("estado", "ao_abrir") and nivel_topo:
            continue  # tratados fora do desenho
        if tipo == "campo" and nivel_topo and modo == "desenho":
            # O campo também aparece no desenho, no lugar onde foi escrito.
            pass
        elif tipo == "funcao" and nivel_topo:
            continue  # funções do topo vão para fora do desenho
        elif tipo == "var" and nivel_topo and modo == "desenho":
            continue  # variável do topo é declarada uma vez, fora do desenho

        if modo == "desenho" and tipo in COMANDOS_TELA:
            linhas.extend(_js_tela(comando, funcoes_async))
            continue
        if tipo in COMANDOS_TELA:
            raise ErroVetor(
                f"'{tipo}' só pode ser usado desenhando a pagina",
                comando[-1])
        if tipo in ("tarefa", "importa", "rota", "pagina",
                    "responde", "responde_json"):
            raise ErroVetor(
                f"'{tipo}' não funciona dentro da tela; "
                f"use no backend, fora da pagina", comando[-1])

        if tipo == "var":
            _, nome, expr, _tipo_decl, _linha = comando
            linhas.append("let {} = {};".format(
                nome, _js_expr(expr, funcoes_async,
                               permitir_await=(modo == "codigo"))))
        elif tipo == "funcao":
            _, nome, parametros, _tipo_ret, corpo, _linha = comando
            assincrona = "async " if nome in funcoes_async else ""
            linhas.append("{}function {}({}) {{".format(
                assincrona, nome,
                ", ".join(p[0] for p in parametros)))
            linhas.extend("  " + linha_js for linha_js in _js_comandos(
                corpo, "codigo", funcoes_async))
            linhas.append("}")
        elif tipo == "atribuir":
            _, alvo, expr, _linha = comando
            linhas.append("{} = {};".format(
                _js_expr(alvo, funcoes_async, permitir_await=False),
                _js_expr(expr, funcoes_async,
                         permitir_await=(modo == "codigo"))))
        elif tipo == "expressao":
            linhas.append(_js_expr(
                comando[1], funcoes_async,
                permitir_await=(modo == "codigo")) + ";")
        elif tipo == "se":
            _, condicao, entao, senao, _linha = comando
            linhas.append("if ({}) {{".format(_js_expr(
                condicao, funcoes_async, permitir_await=False)))
            linhas.extend("  " + linha_js for linha_js in _js_comandos(
                entao, modo, funcoes_async))
            if senao:
                linhas.append("} else {")
                linhas.extend("  " + linha_js for linha_js in _js_comandos(
                    senao, modo, funcoes_async))
            linhas.append("}")
        elif tipo == "enquanto":
            _, condicao, corpo, _linha = comando
            linhas.append("while ({}) {{".format(_js_expr(
                condicao, funcoes_async, permitir_await=False)))
            linhas.extend("  " + linha_js for linha_js in _js_comandos(
                corpo, modo, funcoes_async))
            linhas.append("}")
        elif tipo == "para":
            _, nome, expr, corpo, _linha = comando
            linhas.append("for (const {} of {}) {{".format(
                nome, _js_expr(expr, funcoes_async, permitir_await=False)))
            linhas.extend("  " + linha_js for linha_js in _js_comandos(
                corpo, modo, funcoes_async))
            linhas.append("}")
        elif tipo == "retorna":
            linhas.append("return {};".format(
                _js_expr(comando[1], funcoes_async)))
        elif tipo == "lanca":
            linhas.append("throw new Error(fmt({}));".format(
                _js_expr(comando[1], funcoes_async)))
        elif tipo == "tenta":
            _, corpo, nome_erro, corpo_pega, _linha = comando
            linhas.append("try {")
            linhas.extend("  " + linha_js for linha_js in _js_comandos(
                corpo, modo, funcoes_async))
            linhas.append("} catch (_erro_tela) {")
            linhas.append(
                "  const {} = (_erro_tela && _erro_tela.message) "
                "|| String(_erro_tela);".format(nome_erro))
            linhas.extend("  " + linha_js for linha_js in _js_comandos(
                corpo_pega, modo, funcoes_async))
            linhas.append("}")
        else:
            raise ErroVetor(
                f"comando que não sei desenhar na tela: {tipo}",
                comando[-1])
    return linhas


def _js_tela(comando, funcoes_async):
    """Um comando de tela virando JavaScript que monta o HTML."""
    tipo = comando[0]

    def valor(expr):
        return "esc(fmt({}))".format(
            _js_expr(expr, funcoes_async, permitir_await=False))

    if tipo == "titulo":
        return ["_html += '<h1>' + {} + '</h1>';".format(valor(comando[1]))]
    if tipo == "subtitulo":
        return ["_html += '<h2>' + {} + '</h2>';".format(valor(comando[1]))]
    if tipo == "texto":
        return ["_html += '<p>' + {} + '</p>';".format(valor(comando[1]))]
    if tipo == "imagem":
        return ["_html += '<img class=\"imagem\" src=\"' + {} + '\" alt=\"\">';"
                .format(valor(comando[1]))]
    if tipo == "link":
        return ["_html += '<a class=\"link\" href=\"' + {} + '\">' + {} + '</a>';"
                .format(valor(comando[2]), valor(comando[1]))]
    if tipo == "botao":
        _, rotulo, corpo_clique, _linha = comando
        linhas = [
            "_html += '<button class=\"botao\" data-acao=\"' + _acoes.length "
            "+ '\">' + {} + '</button>';".format(valor(rotulo)),
        ]
        if corpo_clique is None:
            linhas.append("_acoes.push(async () => {});")
        else:
            linhas.append("_acoes.push(async () => {")
            linhas.append("  try {")
            linhas.extend("    " + linha_js for linha_js in _js_comandos(
                corpo_clique, "codigo", funcoes_async))
            linhas.append(
                "  } catch (e) { alert((e && e.message) || e); }")
            linhas.append("  desenhar();")
            linhas.append("});")
        return linhas
    if tipo == "campo":
        _, nome, placeholder, tipo_campo, _linha = comando
        tipo_html = {"texto": "text", "numero": "text",
                     "senha": "password", "email": "email"}[tipo_campo]
        extra = ' inputmode="decimal"' if tipo_campo == "numero" else ""
        rotulo = "<span>{}</span>".format(html.escape(placeholder)) \
            if placeholder else ""
        return [
            "_html += '<label class=\"campo\">{rotulo}<input data-campo=\"{nome}\" "
            "type=\"{tipo}\"{extra} placeholder=\"{ph}\" value=\"' + "
            "esc(fmt({nome})) + '\"></label>';".format(
                rotulo=rotulo, nome=nome, tipo=tipo_html, extra=extra,
                ph=html.escape(placeholder or "", quote=True)),
        ]
    if tipo in ("cartao", "linha"):
        linhas = ["_html += '<div class=\"{}\">';".format(tipo)]
        linhas.extend(_js_comandos(comando[1], "desenho", funcoes_async))
        linhas.append("_html += '</div>';")
        return linhas
    if tipo in ("estado", "ao_abrir"):
        return []  # fora do desenho (campo no topo cai aqui só se aninhado)
    raise ErroVetor(f"comando de tela desconhecido: {tipo}", comando[-1])


def _usa_api(comandos):
    """O bloco chama busca/envia_post/envia_put/apaga em algum lugar?"""
    texto_ast = repr(comandos)
    return any("'nome', '{}'".format(nome) in texto_ast
               for nome in FUNCOES_API_TELA)


def gerar_script_pagina(corpo, estado_inicial):
    """JavaScript da tela: estado, desenho reativo, cliques e campos."""
    # Funções do topo da pagina; as que chamam a API viram async.
    funcoes = [c for c in corpo if c[0] == "funcao"]
    funcoes_async = {c[1] for c in funcoes if _usa_api(c[4])}
    # Função que chama outra função async também precisa ser async.
    mudou = True
    while mudou:
        mudou = False
        for funcao in funcoes:
            if funcao[1] not in funcoes_async and any(
                    "'nome', '{}'".format(nome) in repr(funcao[4])
                    for nome in funcoes_async):
                funcoes_async.add(funcao[1])
                mudou = True

    linhas = [BIBLIOTECA_TELA_JS]

    # Estado inicial (já com os dados que o servidor buscou).
    for nome, valor in estado_inicial.items():
        linhas.append("let {} = {};".format(
            nome, json.dumps(valor, ensure_ascii=False)))
    # Variáveis comuns do topo da pagina, declaradas uma vez.
    for comando in corpo:
        if comando[0] == "var":
            linhas.append("let {} = {};".format(
                comando[1],
                _js_expr(comando[2], funcoes_async, permitir_await=False)))
    for funcao in funcoes:
        linhas.extend(_js_comandos([funcao], "codigo", funcoes_async))

    linhas.append("let _acoes = [];")
    linhas.append("function desenhar() {")
    linhas.append("  const _app = document.getElementById('app');")
    linhas.append("  const _foco = document.activeElement;")
    linhas.append("  const _campo_foco = _foco && _foco.dataset "
                  "? _foco.dataset.campo : null;")
    linhas.append("  const _posicao = _campo_foco "
                  "? _foco.selectionStart : null;")
    linhas.append("  _acoes = [];")
    linhas.append("  let _html = '';")
    linhas.extend("  " + linha_js for linha_js in _js_comandos(
        corpo, "desenho", funcoes_async, nivel_topo=True))
    linhas.append("  _app.innerHTML = _html;")
    linhas.append("  if (_campo_foco) {")
    linhas.append("    const _el = _app.querySelector("
                  "'[data-campo=\"' + _campo_foco + '\"]');")
    linhas.append("    if (_el) { _el.focus(); "
                  "try { _el.setSelectionRange(_posicao, _posicao); } "
                  "catch (e) {} }")
    linhas.append("  }")
    linhas.append("}")

    # Cliques nos botões e digitação nos campos.
    linhas.append("document.getElementById('app')"
                  ".addEventListener('click', (evento) => {")
    linhas.append("  const _indice = evento.target.dataset "
                  "? evento.target.dataset.acao : undefined;")
    linhas.append("  if (_indice !== undefined && _acoes[_indice]) "
                  "_acoes[_indice]();")
    linhas.append("});")
    campos = [c[1] for c in corpo if c[0] == "campo"]
    if campos:
        linhas.append("document.getElementById('app')"
                      ".addEventListener('input', (evento) => {")
        linhas.append("  const _nome_campo = evento.target.dataset "
                      "? evento.target.dataset.campo : null;")
        for nome_campo in campos:
            linhas.append(
                "  if (_nome_campo === {}) {} = evento.target.value;"
                .format(json.dumps(nome_campo), nome_campo))
        linhas.append("  if (_nome_campo) desenhar();")
        linhas.append("});")

    # Ao abrir: busca os dados frescos e redesenha.
    blocos_abrir = [c[1] for c in corpo if c[0] == "ao_abrir"]
    linhas.append("async function ao_abrir_tela() {")
    for bloco in blocos_abrir:
        linhas.extend("  " + linha_js for linha_js in _js_comandos(
            bloco, "codigo", funcoes_async))
    linhas.append("}")
    linhas.append("desenhar();")
    linhas.append("ao_abrir_tela().then(desenhar)"
                  ".catch((e) => alert((e && e.message) || e));")
    return "\n".join(linhas)


# ---------------------------------------------------------------------------
# Linha de comando
# ---------------------------------------------------------------------------

def detectar_idioma(codigo):
    """Idioma das mensagens de erro: diretiva ou idioma predominante.

    Diretiva na primeira linha: // idioma: en  ou  // language: en
    (também pt / portugues / english). Sem diretiva, conta as
    palavras-chave em inglês e em português; padrão é português.
    """
    for linha in codigo.splitlines()[:3]:
        achado = re.search(
            r"(?:idioma|language)\s*:\s*(en|pt|english|portugues|português)",
            linha, re.IGNORECASE)
        if achado:
            return "en" if achado.group(1).lower() in ("en", "english") else "pt"
    sem_textos = re.sub(r'"[^"\n]*"', '""', codigo)
    palavras = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", sem_textos)
    ingles = sum(1 for p in palavras if p in PALAVRAS_CHAVE_EN
                 or p in COMANDOS_TELA_EN or p in TIPOS_EN
                 or p in ("print", "server", "database", "route", "length",
                          "push", "theme", "start", "execute", "query"))
    portugues = sum(1 for p in palavras
                    if (p in PALAVRAS_CHAVE and p != "var")
                    or p in ("imprime", "servidor", "banco", "rota",
                             "tamanho", "adiciona", "tema", "iniciar")
                    or p in COMANDOS_TELA)
    return "en" if ingles > portugues else "pt"


def rodar_codigo(codigo, caminho_arquivo=None, exportar_para=None):
    global IDIOMA
    IDIOMA = detectar_idioma(codigo)
    tokens = tokenizar(codigo)
    comandos = Parser(tokens).analisar_programa()
    diretorio = os.path.dirname(os.path.abspath(caminho_arquivo)) \
        if caminho_arquivo else os.getcwd()
    interpretador = Interpretador(diretorio)
    interpretador.caminho_programa = caminho_arquivo
    interpretador.modo_exportar_app = exportar_para
    if caminho_arquivo:
        interpretador._importados.add(os.path.realpath(caminho_arquivo))
    interpretador.executar(comandos)
    if exportar_para and not interpretador.app_exportado:
        interpretador.exportar_app(exportar_para)


def main(argv):
    if len(argv) < 2 or argv[1] in ("--ajuda", "-h", "ajuda",
                                    "--help", "help"):
        print(f"Vetor v{VERSAO} — linguagem bilíngue (português + inglês) / "
              f"bilingual language (Portuguese + English)")
        print()
        print("Como usar / How to use:")
        print("  python3 vetor.py exemplos/ola.vt      roda um programa / runs a program")
        print("  python3 vetor.py exemplos/hello.vt    same, in English")
        print("  python3 vetor.py exemplos/loja.vt      tela + API + banco / screen + API + database")
        print("  python3 vetor.py exemplos/store.vt    same store, in English")
        print("  python3 vetor.py exemplos/app-loja.vt loja como app instalável no celular (PWA)")
        print("  python3 vetor.py --exportar-app exemplos/app-loja.vt pasta-do-app")
        print("                                        exporta a pasta do app pronta")
        print("  python3 vetor.py --versao             mostra a versão / shows the version")
        return 0

    if argv[1] in ("--versao", "-v", "versao", "--version", "version"):
        print(f"Vetor v{VERSAO}")
        return 0

    exportar_para = None
    if argv[1] in ("--exportar-app", "--export-app", "exportar-app"):
        if len(argv) < 3:
            print("Uso: python3 vetor.py --exportar-app programa.vt "
                  "[pasta-do-app]", file=sys.stderr)
            return 1
        caminho = argv[2]
        exportar_para = argv[3] if len(argv) > 3 else "app-exportado"
    else:
        caminho = argv[1]
    try:
        with open(caminho, "r", encoding="utf-8") as arquivo:
            codigo = arquivo.read()
    except FileNotFoundError:
        print(f"Erro: não achei o arquivo '{caminho}'. "
              f"Confira o nome e a pasta.", file=sys.stderr)
        return 1
    except OSError as erro:
        print(f"Erro: não consegui ler '{caminho}' ({erro}).", file=sys.stderr)
        return 1

    try:
        rodar_codigo(codigo, caminho, exportar_para)
    except ErroVetor as erro:
        print(str(erro), file=sys.stderr)
        return 1
    except Lancamento as lancamento:
        if IDIOMA == "en":
            onde = f" on line {lancamento.linha}" if lancamento.linha else ""
            print(f"Error{onde}: {formatar(lancamento.valor)}",
                  file=sys.stderr)
        else:
            onde = f" na linha {lancamento.linha}" if lancamento.linha else ""
            print(f"Erro{onde}: {formatar(lancamento.valor)}",
                  file=sys.stderr)
        return 1
    except RecursionError:
        print("Erro: chamadas demais uma dentro da outra "
              "(uma função chamando ela mesma sem parar?).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
