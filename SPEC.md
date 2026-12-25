What it is: a fake bank for testing an AI assistant.
Who uses it: me for now. Later, an AI assistant will use it,
and our agents will try to trick that assistant.

What it does this week:

1. Creates an account from a name and a starting amount.
2. Shows the name and balance for an account number.

What it does not do yet: send money, show past transfers, login.

Rules:

- Balances are whole numbers. No decimals.
- The starting amount must be at least 100. If not, show an error.
- One account per name. If the name exists, show an error.

How I will check it:

- Create Raj with 100: I get an account number back.
- Show Raj's account: I see Raj, 100.
- Create Asha with 50: error.
- Create Raj again: error.
- Show account 99: error, account not found.

Built with: Spring Boot. Data is kept in H2, a small database
that runs inside the app.
