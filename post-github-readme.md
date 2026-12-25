# Vetor

**A bilingual (Portuguese + English) full-stack programming language:
frontend + backend + database in a single file.**

**Uma linguagem de programação bilíngue (português + inglês), full-stack:
frontend + backend + banco de dados num arquivo só.**

Vetor is a new, independent language created by **Cleiton Souza** (Brazil)
to build complete software for IT companies without gluing five different
technologies together. Keywords, built-ins and the standard library exist
in **both Portuguese and English, interchangeable in the same file** — write
in the language you think in.

A Vetor é uma linguagem nova e independente, criada por **Cleiton Souza**,
para construir software completo sem juntar cinco tecnologias diferentes.
Palavras-chave, funções embutidas e biblioteca existem **em português e em
inglês, intercambiáveis no mesmo arquivo**.

## A complete store in one file / Uma loja completa num arquivo só

```vetor
server(8080)
database("store.db")
execute("CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY, name TEXT, price REAL)")

route GET "/api/products" {
    respond_json query("SELECT * FROM products")
}

route POST "/api/products" {
    var id = execute("INSERT INTO products (name, price) VALUES (?, ?)",
                     [data.name, data.price])
    respond_json {"id": id}, 201
}

page "/" {
    title "My Store"
    state products = []
    on_open { products = fetch_get("/api/products") }
    for product in products {
        card { text product.name + " — R$ " + product.price }
    }
}
start()
```

The same program in Portuguese — `servidor`, `banco`, `rota`, `pagina`,
`titulo`, `estado`, `ao_abrir` — runs identically. Screen, API and database
live together; the page arrives with data and updates reactively, no React,
no Node, no packages to install.

## What's inside / O que tem dentro

- **Frontend** — reactive pages (`page`/`pagina`, `state`/`estado`,
  `button ... on_click`/`botao ... ao_clicar`, `field`/`campo`), responsive
  by default, no CSS required.
- **Backend** — HTTP server, routes with parameters (`/api/products/:id`),
  JSON in and out, status codes, CORS on by default, static files.
- **Database** — embedded SQLite (`database`/`banco`, `execute`/`executa`,
  `query`/`consulta`), parameterized and safe against SQL injection.
- **Auth** — password hashing (PBKDF2) and session tokens built in.
- **Concurrency, Go-style** — `task { ... }` / `tarefa { ... }` with channels.
- **Optional types, Rust-style** — `var price: number = 67`, checked at
  runtime with clear errors in your language, pointing at the line.
- **Installable mobile app (PWA)** — one line, `app("My Store", "#16a34a")`,
  generates manifest, service worker and icons.
- **Standard library** — 18 modules, 163 functions: text, math, lists,
  dates, validation (email, CPF/CNPJ, phone), HTTP client, JSON, CSV,
  cryptography, files, collections, logs, testing, money, inventory, sales.
- **Documentation in Portuguese and English**, with examples that run.
- **Vetor Studio** — its own VS Code-style IDE in a single offline HTML
  file: syntax highlighting in both languages, a big RUN button that
  executes the program inside the IDE, clickable errors, live page preview
  and an API route tester. Nothing to install.

## Try it in 2 minutes / Teste em 2 minutos

**No install:** open `vetor-studio.html` in your browser (phone or
computer), pick the **Store** example and press **RUN**. Add and delete
products — it works for real, inside the IDE.

**Full language:** with Python 3 installed,

```bash
python3 vetor.py exemplos/loja.vt     # store: page + API + database
python3 vetor.py exemplos/store.vt    # the same store, in English
python3 vetor.py exemplos/hello.vt
```

then open `http://localhost:8080`. On Windows, the PC package ships with
embedded Python — nothing to install.

## Honest limits / Limites honestos

Vetor today is **interpreted** (on top of Python), so in heavy number
crunching it is slower than Go, Rust, Java or Node — measured locally:
summing 1 to 1 million takes ~3.4 s in Vetor vs ~0.10 s in Node. For
typical backend work it is plenty: the example API with database answered
~1,134 requests/second locally. The roadmap closes the speed gap with its
own virtual machine and then a compiler — **the code you write today does
not change**. The ecosystem is young: the standard library is large, but
there is no package registry yet.

Hoje a Vetor é **interpretada** (sobre Python) e mais lenta em conta
pesada que Go, Rust, Java e Node. Para backend comum sobra. O mapa de
evolução traz máquina virtual própria e compilador, sem mudar o código
que você escreve hoje.

## Roadmap / Mapa de evolução

- ✅ v0.5 — bilingual PT/EN, frontend + backend + database + PWA app,
  standard library, documentation, Vetor Studio
- 🔜 Own virtual machine (bytecode) — speed
- 🔜 Compiler — standalone executable, no Python underneath
- 🔜 Package ecosystem and community modules

## Feedback wanted / Quero sua opinião

Vetor was built to be tested. Run the store, break things, and tell me:
Is the bilingual syntax a good idea? What is missing? Where did you get
stuck? Issues and honest criticism are welcome — that is how it gets better.

A Vetor foi feita para ser testada. Rode a loja, tente quebrar e me conte:
a sintaxe bilíngue é boa ideia? O que faltou? Onde travou? Crítica honesta
é bem-vinda — é assim que ela melhora.

## License / Licença

MIT (suggested — to confirm before publishing).
