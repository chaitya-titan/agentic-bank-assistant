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

Rules:

- Follow the MVC architecture inside the /bank.
- In /assistant, keep the src layout and snake_case modules.
- The assistant answers only from bank-rules.md. If the rules
  do not answer the question, it says "I don't know".
- The assistant's tests always use a fake model, never the
  real one.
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
