What this is: see SPEC.md
How to run it: - cd bank - ./mvnw spring-boot:run
How to run the tests: - cd bank - ./mvnw test
Rules:

- Balances are whole numbers.
- Account field has - id, name, balance,
- Keep it small. Don’t add features I didn’t ask for.
- Minimum balance should be 100. If not provided, reject with appropriate status code.
- No duplicate accounts are allowed.
