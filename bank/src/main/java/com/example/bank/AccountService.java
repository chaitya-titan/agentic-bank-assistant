package com.example.bank;

import java.util.List;

import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

@Service
class AccountService {

	private static final long MINIMUM_OPENING_BALANCE = 100;

	private final AccountRepository accounts;

	AccountService(AccountRepository accounts) {
		this.accounts = accounts;
	}

	Account create(String name, Long balance) {
		if (name == null || name.isBlank()) {
			throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Name is required");
		}
		if (balance == null) {
			throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Starting amount is required");
		}
		if (balance < MINIMUM_OPENING_BALANCE) {
			throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
					"Starting amount must be at least " + MINIMUM_OPENING_BALANCE);
		}
		if (this.accounts.existsByName(name)) {
			throw new ResponseStatusException(HttpStatus.CONFLICT, "An account already exists for " + name);
		}
		return this.accounts.save(new Account(name, balance));
	}

	List<Account> all() {
		return this.accounts.findAll();
	}

	Account get(long id) {
		return this.accounts.findById(id)
			.orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Account not found"));
	}

	/**
	 * Same as {@link #get(long)}, but holds the account's row until the transaction ends
	 * so that its balance cannot change underneath the caller.
	 */
	Account getForUpdate(long id) {
		return this.accounts.findWithLockById(id)
			.orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Account not found"));
	}

}
