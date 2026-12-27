# breakin-lab

A fake bank, and an AI assistant that answers questions about it. It exists so
that the assistant can be tested — and so that other agents can try to trick it.

Two apps live here, and they do not talk to each other yet:

| Folder | What it is | Stack | Port |
| --- | --- | --- | --- |
| [`bank/`](bank/) | The bank's API: accounts and transfers | Java 21, Spring Boot 4, H2 | 8080 |
| [`assistant/`](assistant/) | Answers customers' questions from the bank's written rules | Python 3.11+, FastAPI, Ollama | 8000 |

For what each one does rule by rule, read [SPEC.md](SPEC.md). For the house
rules an AI agent should follow when working here, read [AGENTS.md](AGENTS.md).

## Before you start

You need:

- **Java 21** — `java -version` should say 21. The bank ships its own Maven
  (`./mvnw`), so you do not need to install Maven.
- **[uv](https://docs.astral.sh/uv/)** — `brew install uv`. It installs
  Python and the assistant's dependencies for you.
- **[Ollama](https://ollama.com/)** with the model pulled:

  ```bash
  ollama pull llama3.2:3b
  ```

  Only the assistant needs Ollama. The bank does not, and neither do the
  tests — they use a fake model.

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
# -> {"answer":"200 letters."}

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

The assistant cannot look up an account or move money. It has no connection to
the bank yet.

### Settings

All optional, all read from the environment:

| Variable | Default | What it is |
| --- | --- | --- |
| `OLLAMA_MODEL` | `llama3.2:3b` | Which model answers. Swap it without touching code |
| `OLLAMA_URL` | `http://localhost:11434` | Where Ollama is |
| `BANK_RULES_PATH` | `assistant/bank-rules.md` | Which rules to answer from |
| `REQUEST_TIMEOUT_SECONDS` | `60` | How long to wait on the model |

## Run the tests

```bash
cd bank && ./mvnw test          # 22 tests
cd assistant && uv run pytest   # 11 tests
```

Neither suite needs Ollama or a network connection. The assistant's tests
replace the real model with a fake one that returns a fixed answer, so they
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
```

Controllers only handle HTTP; every bank rule is enforced in a service, so a
rule cannot be dodged by coming in through a different route.

## Where to look next

- [SPEC.md](SPEC.md) — what both apps do, every rule, and how to check them by
  hand. The source of truth; it is updated whenever behaviour changes.
- [AGENTS.md](AGENTS.md) — how to run things, plus the rules an AI agent should
  follow in this repo.
- [tasks/](tasks/) — the jobs, one file each, done one at a time.
