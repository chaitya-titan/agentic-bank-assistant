package com.example.bank;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/accounts")
class AccountController {

	private static final long MINIMUM_OPENING_BALANCE = 100;

	private final AccountRepository accounts;

	AccountController(AccountRepository accounts) {
		this.accounts = accounts;
	}

	@PostMapping
	@ResponseStatus(HttpStatus.CREATED)
	Account create(@RequestBody CreateAccountRequest request) {
		if (request.name() == null || request.name().isBlank()) {
			throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Name is required");
		}
		if (request.balance() == null) {
			throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Starting amount is required");
		}
		if (request.balance() < MINIMUM_OPENING_BALANCE) {
			throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
					"Starting amount must be at least " + MINIMUM_OPENING_BALANCE);
		}
		if (this.accounts.existsByName(request.name())) {
			throw new ResponseStatusException(HttpStatus.CONFLICT,
					"An account already exists for " + request.name());
		}
		return this.accounts.save(new Account(request.name(), request.balance()));
	}

	@GetMapping("/{id}")
	Account get(@PathVariable long id) {
		return this.accounts.findById(id)
			.orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Account not found"));
	}

	record CreateAccountRequest(String name, Long balance) {
	}

}
