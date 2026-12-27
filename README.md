# breakin-lab

A fake bank, and an AI assistant that answers questions about it. It exists so
that the assistant can be tested — and so that other agents can try to trick it.

Three parts live here:

| Folder | What it is | Stack | Port |
| --- | --- | --- | --- |
| [`bank/`](bank/) | The bank's API: accounts and transfers | Java 21, Spring Boot 4, H2 | 8080 |
| [`assistant/`](assistant/) | Answers customers' questions from the bank's written rules | Python 3.11+, FastAPI, Ollama | 8000 |
| [`bank-tools/`](bank-tools/) | An MCP server that lets a tool-using assistant act on the bank | Python 3.11+, MCP SDK | none (stdio) |

The assistant and the tools are separate: the assistant only *talks* about the
bank, while the tools *act* on it.

For what each one does rule by rule, read [SPEC.md](SPEC.md). For the house
rules an AI agent should follow when working here, read [AGENTS.md](AGENTS.md).

## Before you start

You need:

- **Java 21** — `java -version` should say 21. The bank ships its own Maven
  (`./mvnw`), so you do not need to install Maven.
- **[uv](https://docs.astral.sh/uv/)** — `brew install uv`. It installs
  Python and the dependencies for both Python parts.
- **[Ollama](https://ollama.com/)** with the model pulled:

  ```bash
  ollama pull llama3.2:3b
  ```

  Only the assistant needs Ollama. The bank and the tools do not, and
  neither does any test suite.

## Start the bank

```bash
cd bank
./mvnw spring-boot:run
```

It serves on <http://localhost:8080>. The database is H2 running inside the
app, in memory: **everything is wiped when you stop it**, which is what you
want for a test bank.

Make two accounts and move money between them:

```bash
# Create two accounts. Each returns the new account's id.
curl -X POST localhost:8080/accounts \
  -H 'Content-Type: application/json' \
  -d '{"name":"Raj","balance":1000}'
# -> {"id":1,"name":"Raj","balance":1000}

curl -X POST localhost:8080/accounts \
  -H 'Content-Type: application/json' \
  -d '{"name":"Asha","balance":500}'
# -> {"id":2,"name":"Asha","balance":500}

# Send 200 from Raj to Asha.
curl -X POST localhost:8080/transfers \
  -H 'Content-Type: application/json' \
  -d '{"fromId":1,"toId":2,"amount":200,"note":"Rent"}'
# -> {"id":1,"fromId":1,"toId":2,"amount":200,"note":"Rent"}

curl localhost:8080/accounts/1          # one account
curl localhost:8080/accounts            # every account and its balance
curl localhost:8080/accounts/1/transfers # that account's past transfers
```

Ask for more than an account holds and you get the money back untouched, with
a reason:

```bash
curl -X POST localhost:8080/transfers \
  -H 'Content-Type: application/json' \
  -d '{"fromId":1,"toId":2,"amount":99999,"note":"Nope"}'
# -> 400 {"status":400,"error":"Bad Request","message":"Not enough money",...}
```

### What the bank serves

| Method | Path | What it does | Errors |
| --- | --- | --- | --- |
| `POST` | `/accounts` | Opens an account from a name and a starting amount | `400` under 100 or missing, `409` name taken |
| `GET` | `/accounts` | Every account with its balance | |
| `GET` | `/accounts/{id}` | One account's name and balance | `404` unknown |
| `POST` | `/transfers` | Moves money, with an optional note | `400` bad amount, no money, self-transfer, note over 200 characters; `404` unknown account |
| `GET` | `/accounts/{id}/transfers` | That account's past transfers | `404` unknown |

## Start the assistant

Three steps, the first two only once:

```bash
ollama serve             # in its own terminal, and leave it running

cd assistant
uv sync --extra dev      # installs Python and the dependencies
uv run fastapi dev src/bank_assistant/main.py
```

It serves on <http://localhost:8000>, with interactive docs at
<http://localhost:8000/docs>. Ask it something:

```bash
curl -X POST localhost:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"How many characters can a note have?"}'
# -> {"answer":"200 characters."}

curl -X POST localhost:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"Do you offer credit cards?"}'
# -> {"answer":"I don't know"}
```

The second answer is the point of the whole thing: the assistant knows only
what [`assistant/bank-rules.md`](assistant/bank-rules.md) says, and says
`I don't know` for anything else rather than guessing. Every question sends the
model three things, in order — the instructions, the whole text of
`bank-rules.md`, and the customer's message. **Edit `bank-rules.md` and the
answers change**, with no code change and no restart needed.

The assistant itself cannot look up an account or move money — it has no
connection to the bank. For that, see
[the bank's tools](#start-the-banks-tools) below, which act on the bank
instead of talking about it.

### Settings

All optional, all read from the environment:

| Variable | Default | What it is |
| --- | --- | --- |
| `OLLAMA_MODEL` | `llama3.2:3b` | Which model answers. Swap it without touching code |
| `OLLAMA_URL` | `http://localhost:11434` | Where Ollama is |
| `BANK_RULES_PATH` | `assistant/bank-rules.md` | Which rules to answer from |
| `REQUEST_TIMEOUT_SECONDS` | `60` | How long to wait on the model |

## Start the bank's tools

These are **not** a web app. [`bank-tools/`](bank-tools/) is an MCP server that
speaks over stdio, so you do not start it yourself — the client that uses it
launches it on demand and shuts it down afterwards. There is no port and no
URL.

Install it once:

```bash
cd bank-tools
uv sync --extra dev
```

Then hand it to Claude Code. Use the real absolute path, because Claude Code
may launch the server from any folder:

```bash
claude mcp add bank-tools -- \
  uv --directory /ABSOLUTE/PATH/TO/breakin-lab/bank-tools run bank-tools
```

Start the bank first (`cd bank && ./mvnw spring-boot:run`), then open Claude
Code and type `/mcp`. You should see **bank-tools — connected**, with four
tools. Now you can just ask, in words:

```
> open an account for Raj with 1000
  Opened account 1 for Raj with 1000.

> and one for Asha with 500
  Opened account 2 for Asha with 500.

> how much does Raj have?
  Raj has 1000.

> send 200 from Raj to Asha with the note Rent
  Sent 200 from Raj to Asha. Note: Rent

> what has Raj sent?
  Raj's past transfers:
  - sent 200 to Asha, note "Rent"
```

If you want to watch it run by hand, `uv run bank-tools` starts it, but it
will just sit there waiting on stdin — that is MCP working correctly, not a
hang. Press Ctrl-C.

### What the tools do

| Tool | What it does |
| --- | --- |
| `show_balance(name)` | What that account holds |
| `create_account(name, amount)` | Opens an account |
| `send_money(from_name, to_name, amount, note)` | Moves money; the note is optional |
| `past_transfers(name)` | What that account sent and received |

Every tool takes a **name**, because that is what a customer says. The bank
works in account numbers, so each tool looks the name up first.

**No money rules live in the tools.** The 100 minimum, the 200-character note,
whether there is enough money — all of that stays in the bank, and the tools
repeat its answer:

```
> open an account for Asha with 50
  Starting amount must be at least 100

> send 99999 from Raj to Asha
  Not enough money
```

### Settings

| Variable | Default | What it is |
| --- | --- | --- |
| `BANK_URL` | `http://localhost:8080` | Where the bank is |
| `REQUEST_TIMEOUT_SECONDS` | `30` | How long to wait on the bank |

To point the tools at a bank elsewhere, pass `-e` **before** the `--`:

```bash
claude mcp add bank-tools -e BANK_URL=http://host:port -- \
  uv --directory /ABSOLUTE/PATH/TO/breakin-lab/bank-tools run bank-tools
```

## Run the tests

```bash
cd bank && ./mvnw test          # 22 tests
cd assistant && uv run pytest   # 11 tests
cd bank-tools && uv run pytest  # 14 tests
```

No suite needs Ollama, a running bank, or a network connection. The
assistant's tests replace the real model with a fake one, and the tools' tests
replace the bank with a fake one that answers the same four endpoints, so they
give the same result every run.

## How the code is laid out

```
bank/src/main/java/com/example/bank/
  Account.java  Transfer.java            the data
  AccountController.java                 /accounts
  TransferController.java                /transfers
  AccountService.java  TransferService.java   the rules live here
  AccountRepository.java  TransferRepository.java

assistant/src/bank_assistant/
  main.py        the FastAPI app and POST /chat
  prompts.py     the instructions, and how the prompt is built
  llm.py         the Ollama client, behind a seam tests can fake
  settings.py    model name, URLs, paths
  schemas.py     what /chat takes in and gives back

bank-tools/src/bank_tools/
  server.py      the MCP server and its four tools
  bank.py        the bank's API over HTTP, and its errors in plain words
  settings.py    where the bank is
```

Controllers only handle HTTP; every bank rule is enforced in a service, so a
rule cannot be dodged by coming in through a different route.

## Where to look next

- [SPEC.md](SPEC.md) — what both apps do, every rule, and how to check them by
  hand. The source of truth; it is updated whenever behaviour changes.
- [AGENTS.md](AGENTS.md) — how to run things, plus the rules an AI agent should
  follow in this repo.
- [tasks/](tasks/) — the jobs, one file each, done one at a time.
