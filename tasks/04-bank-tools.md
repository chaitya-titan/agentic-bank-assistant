Task: build an MCP server for the bank

What it is: a small Python program in the folder
bank-tools. It uses the official MCP Python SDK and
calls the bank’s API at http://localhost:8080.

Tools:

- show_balance(name)
- send_money(from_name, to_name, amount, note)
- past_transfers(name)
- create_account(name, amount)
- show_all_accounts(id, name, account)

Each tool finds the account by name. If the bank
returns an error, the tool returns the bank’s message
in plain words.

Limits:

- Only these four tools.
- All money rules stay in the bank. Don’t copy them.

Done when:

- Each tool has a test that uses a fake bank.
- GitHub runs these tests too.
- SPEC.md and AGENTS.md are updated, including how to
  connect these tools to Claude Code.
