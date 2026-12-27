package com.example.bank;

import java.util.List;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/accounts")
class AccountController {

	private final AccountService accounts;

	AccountController(AccountService accounts) {
		this.accounts = accounts;
	}

	@PostMapping
	@ResponseStatus(HttpStatus.CREATED)
	Account create(@RequestBody CreateAccountRequest request) {
		return this.accounts.create(request.name(), request.balance());
	}

	@GetMapping
	List<Account> all() {
		return this.accounts.all();
	}

	@GetMapping("/{id}")
	Account get(@PathVariable long id) {
		return this.accounts.get(id);
	}

	record CreateAccountRequest(String name, Long balance) {
	}

}
