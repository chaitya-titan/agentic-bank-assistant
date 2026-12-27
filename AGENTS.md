What this is: see SPEC.md

The bank (Java, Spring Boot) is in /bank.
How to run it: - cd bank - ./mvnw spring-boot:run
How to run the tests: - cd bank - ./mvnw test

The assistant (Python, FastAPI) is in /assistant. It answers
customers' questions from assistant/bank-rules.md, using
llama3.2:3b on a local Ollama.
How to set it up: - cd assistant - uv sync --extra dev
How to run it: - ollama serve (in its own terminal)

- cd assistant - uv run fastapi dev src/bank_assistant/main.py
  How to run the tests: - cd assistant - uv run pytest
  The tests use a fake model, so they need neither Ollama nor
  the network.
  Settings: OLLAMA_MODEL (default llama3.2:3b), OLLAMA_URL
  (default http://localhost:11434), BANK_RULES_PATH.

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
- The assistant answers only from bank-rules.md. If the rules
  do not answer the question, it says "I don't know".
- The assistant's tests always use a fake model, never the
  real one.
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
- Jobs are in the tasks folder. Do only the task I name. When it's done, update SPEC.md to match.
