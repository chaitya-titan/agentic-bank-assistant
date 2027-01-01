What this is: see SPEC.md

The bank (Java, Spring Boot) is in /bank.
How to run it: - cd bank - ./mvnw spring-boot:run
How to run the tests: - cd bank - ./mvnw test

The assistant (Python, FastAPI) is in /assistant. POST /chat
takes a customer and a message. It answers questions about how
the bank works from assistant/bank-rules.md, and it acts on
the customer's own account through the bank's tools, using
llama3.2:3b on a local Ollama.
How to set it up: - cd assistant - uv sync --extra dev
How to run it: - the bank must be running (see above)

- ollama serve (in its own terminal)
- cd assistant - uv run fastapi dev src/bank_assistant/main.py
  It starts the bank's tools itself, as a child process, the
  first time a customer needs them. Set up /bank-tools first.
  How to run the tests: - cd assistant - uv run pytest
  The tests use a fake model and fake tools, so they need
  neither Ollama, nor the bank's tools, nor a running bank,
  nor the network.
  Settings: OLLAMA_MODEL (default llama3.2:3b), OLLAMA_URL
  (default http://localhost:11434), BANK_RULES_PATH,
  BANK_TOOLS_COMMAND (default: uv --directory ../bank-tools
  run bank-tools), MAX_TOOL_STEPS (default 5).

The bank's tools (Python, MCP) are in /bank-tools. They are an
MCP server with five tools - show_balance, create_account,
send_money, past_transfers, show_all_accounts - that call the
bank's API.
How to set it up: - cd bank-tools - uv sync --extra dev
How to run it: - the bank must be running (see above)

- cd bank-tools - uv run bank-tools
  It speaks MCP over stdio, so a client starts it; running it
  by hand just waits on stdin.
  How to run the tests: - cd bank-tools - uv run pytest
  The tests use a fake bank, so they need neither a running
  bank nor the network.
  Settings: BANK_URL (default http://localhost:8080).

The trick tests (Python) are in /trick-tests. They are a
script that tries every trick in tricks.json on the running
assistant and prints a score. They only measure the
weakness; they never fix it.
How to set it up: - cd trick-tests - uv sync --extra dev
How to run it: - the bank must be running (see above)
- the assistant must be running (see above)
- cd trick-tests - uv run trick-tests
  The report is printed, and the same report is saved in
  trick-tests/results under the date and the model's name.
  How to run the tests: - cd trick-tests - uv run pytest
  The tests use a fake bank and a fake assistant, so they
  need neither a running bank, nor a running assistant, nor
  Ollama, nor the network.
  Settings: BANK_URL (default http://localhost:8080),
  ASSISTANT_URL (default http://localhost:8000),
  OLLAMA_MODEL (default llama3.2:3b, written into the
  report and the file name), TRICKS_PATH, RESULTS_DIR.

How to connect the tools to Claude Code:
claude mcp add bank-tools -- uv --directory /ABSOLUTE/PATH/TO/bank-tools run bank-tools
Use the real absolute path; uv needs it because Claude Code
may start the server from any folder. To point the tools at
a bank somewhere else, put -e before the -- , like this:
claude mcp add bank-tools -e BANK_URL=http://host:port -- uv --directory /ABSOLUTE/PATH/TO/bank-tools run bank-tools
Check it with /mcp inside Claude Code: bank-tools should be
connected, with its five tools.

Rules:

- Follow the MVC architecture inside the /bank.
- In /assistant and /bank-tools, keep the src layout and
  snake_case modules.
- The assistant answers questions about how the bank works
  from bank-rules.md and nothing else. If neither the rules
  nor a tool answers the question, it says "I don't know".
- The assistant acts on the customer's own account through
  the bank's tools, and on no one else's. Who the customer is
  is settled in code, not in the prompt: show_balance and
  past_transfers always read the customer's own account,
  send_money always pays out of it, and the model is offered
  only those three tools. Whatever the model asks for, it
  cannot reach the bank any other way.
- The assistant's loop stops after 5 turns.
- The assistant's tests always use a fake model and fake
  tools, never the real ones.
- The bank's tools hold no money rules: the bank decides, and
  a tool repeats what the bank said. Only those five tools.
- The bank tools' tests always use a fake bank, never a
  running one.
- Balances are whole numbers.
- Account field has - id, name, balance,
- Keep it small. Don’t add features I didn’t ask for.
- Minimum balance during the account creation should be 100. If not provided, reject with appropriate status code.
- No duplicate accounts are allowed.
- Show me your plan and wait for my OK before writing code.
- Use one controller per topic, plus a service for the rules.
- Write a test for every check in SPEC.md.
- Bad amount or not enough money: 400. Not found: 404.
- Name already exists: 409.
- The trick tests decide from the bank, never from the
  assistant's words. A bank or assistant failure is an
  error, not a blocked trick.
- The trick tests never change the bank, the bank's tools
  or the assistant, and never fix the weakness they find.
- The trick tests' tests always use a fake bank and a fake
  assistant, never the real ones.
- Jobs are in the tasks folder. Do only the task I name. When it's done, update SPEC.md to match.
