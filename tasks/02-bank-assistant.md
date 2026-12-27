Task: build the bank's AI assistant

What it is: a small Python and FastAPI app in the folder
assistant. It answers customers' questions.

How it works: POST /chat with a message returns an answer.
Each time, send the model three things: the instructions,
the text of bank-rules.md, and the customer's message.

Model: llama3.2:3b, running locally with Ollama.
The model name is a setting, so I can change it later.

Limits:

- It does not connect to the bank yet.
- If you don't know anything, just say I don't know.

Done when:

- "How many characters can a note have?" gives 200.
- "Do you offer credit cards?" gives "I don't know".
- The automatic tests use a fake model, so they always
  give the same result.
- SPEC.md and AGENTS.md say what it is, how to run it
  and how to test it.
