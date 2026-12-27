What it is: a fake bank for testing an AI assistant.
Who uses it: me for now. Later, an AI assistant will use it,
and our agents will try to trick that assistant.

What it does this week:

1. Creates an account from a name and a starting amount.
2. Shows the name and balance for an account number.
3. Sends money. POST /transfers with fromId, toId,
   amount and note.
4. Shows past transfers for an account.
   GET /accounts/{id}/transfers
5. Create a Get API that returns all the account with their balances in it as well

What it does not do yet: login.

Rules:

- Balances are whole numbers. No decimals. More than 0.
- The starting amount must be at least 100. If not, show an error.
- One account per name. If the name exists, show an error.
- Not enough money: error, and nothing changes.
- Balance can go below 100 but not below 0. If someone tries to send money more than what they have. throw an error.
- Self transfers should not be done.
- A note can have at most 200 characters. Longer: error, and
  no money moves.
- Two transfers at the same moment never take a balance below
  0 and never lose money. Each one waits its turn.
- If any step fails, no money moves.

How I will check it:

- Create Raj with 100: I get an account number back.
- Show Raj's account: I see Raj, 100.
- Create Asha with 50: error.
- Create Raj again: error.
- Show account 99: error, account not found.
- Send 200 from Asha to Ravi, with the note “Rent” -> Asha has 800, Ravi has 700
- Send 5000 from Asha to Ravi -> Error: not enough money. Nothing changes
- Send 200 from Asha to account 99 -> Error: account not found. Asha keeps her money
- Send 0, or minus 50 -> Error: amount must be more than 0
- Show Asha’s past transfers -> 200 to Ravi, note “Rent”
- Send 200 with a note of 200 characters -> it goes through
- Send 200 with a note of 201 characters -> Error: the note is
  too long. Nothing changes
- Asha has 1000. Send 600 to Ravi twice at the same moment ->
  one goes through, one errors. Asha has 400, not -200
- Asha and Ravi have 1000 each. Send 50 back and forth ten
  times each way at the same moment -> both still have 1000

Built with: Spring Boot. Data is kept in H2, a small database
that runs inside the app.


The assistant
=============

What it is: a small Python and FastAPI app in the folder
assistant. It answers customers' questions about the bank.

What it does:

1. POST /chat with a message returns an answer.
   Send {"message": "..."} and get {"answer": "..."} back.

How it works: every time, the model is sent three things in
this order - the instructions, the text of bank-rules.md, and
the customer's message. Editing bank-rules.md changes the
answers; no code changes needed.

Model: llama3.2:3b, running locally with Ollama. The model
name is the setting OLLAMA_MODEL, so it can be changed later.

Rules:

- It answers only from bank-rules.md.
- If the rules do not answer the question, it says exactly
  "I don't know". It never guesses.
- An empty message: error. The model cannot be reached: error.

What it does not do yet: it does not connect to the bank. It
cannot look up an account or move money.

How I will check it:

- "How many characters can a note have?" -> 200
- "Do you offer credit cards?" -> "I don't know"
- The automatic tests use a fake model, so they always give
  the same result.

How to run it: see AGENTS.md.


The bank's tools
================

What it is: a small Python program in the folder bank-tools. It
is an MCP server, so a tool-using assistant such as Claude Code
can act on the bank instead of only talking about it. Built with
the official MCP Python SDK; it calls the bank's API at
http://localhost:8080.

What it does: five tools, and no others.

1. show_balance(name) - what the account holds.
2. create_account(name, amount) - open an account.
3. send_money(from_name, to_name, amount, note) - move money.
   The note is optional.
4. past_transfers(name) - money sent and received.
5. show_all_accounts() - every account the bank holds, with
   its number, name and balance. It takes nothing, because
   there is no name to look up.

How it works: the tools that name a customer take that name,
because that is what a customer says. The bank works in account
numbers, so each of those first reads GET /accounts and matches
the name.

Rules:

- No money rules live here. The opening minimum, the note
  length, whether there is enough money - all of it stays in
  the bank. The tools only carry the question there and the
  answer back.
- When the bank refuses, the tool returns the bank's own words,
  such as "Not enough money" or "Starting amount must be at
  least 100".
- An unknown name: "There is no account for <name>."
- The bank cannot be reached: the tool says so.

How I will check it:

- show_balance("Raj") with Raj on 100 -> "Raj has 100."
- show_balance("Nobody") -> "There is no account for Nobody."
- create_account("Raj", 100) -> opened, with the account number
- create_account("Asha", 50) -> the bank's refusal, and no
  account is opened
- create_account("Raj", 500) when Raj exists -> the bank's
  refusal
- send_money("Asha", "Ravi", 200, "Rent") -> Asha has 800,
  Ravi has 700
- send_money("Asha", "Ravi", 5000) -> "Not enough money", and
  Asha keeps her money
- send_money with a note of 201 characters -> the bank's refusal
- send_money("Asha", "Nobody", 200) -> no such account, and
  Asha keeps her money
- past_transfers("Asha") -> what she sent and received, by name
- past_transfers("Raj") with none -> "Raj has no past transfers."
- show_all_accounts() with Asha on 1000 and Ravi on 500 -> both,
  with their account numbers and balances
- show_all_accounts() with no accounts -> "The bank has no
  accounts."
- The server offers these five tools and no others.
- The tests use a fake bank, so they need neither a running bank
  nor the network.

How to run it, and how to connect it to Claude Code: see
AGENTS.md.


Automatic checks
================

What it is: GitHub Actions runs all three test suites on every
push and on every pull request.

What it does:

1. The bank job sets up Java 21 and runs `./mvnw -B test`
   in the bank folder.
2. The assistant job sets up uv, runs `uv sync --extra dev`
   and then `uv run pytest` in the assistant folder. The
   tests use the fake model, so the job needs neither
   Ollama nor the network.
3. The bank tools job does the same in the bank-tools folder.
   Those tests use a fake bank, so the job needs neither a
   running bank nor the network.

The three jobs run separately, so a failure shows which side
broke. A push with working code shows a green tick; a push
with a broken test shows a red cross.

Where it lives: .github/workflows/tests.yml
