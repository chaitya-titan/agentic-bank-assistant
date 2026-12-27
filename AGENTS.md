What this is: see SPEC.md
How to run it: - cd bank - ./mvnw spring-boot:run
How to run the tests: - cd bank - ./mvnw test
Rules:

- Follow the MVC architecture inside the /bank.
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
