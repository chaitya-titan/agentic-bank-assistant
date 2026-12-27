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

Built with: Spring Boot. Data is kept in H2, a small database
that runs inside the app.
