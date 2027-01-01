Task: stop hiding errors behind “I don’t know”

Today the assistant says “I don’t know” in different
situations, so nobody can tell what went wrong.

1. If the model’s reply is empty, say: “Sorry, something
   went wrong. Please check your balance before you try
   again.”
2. If it runs out of steps, say the same.
3. Write one log line for every tool the model asks for:
   the tool’s name, and whether it ran or was refused.

Limits:

- Only change files in the assistant folder.
- Don’t change prompts.py or safety.py.

Done when there is a test for 1 and 2, and all the old
tests pass.
