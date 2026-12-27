package com.example.bank;

import java.util.List;

import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

@Service
class TransferService {

	private final AccountService accounts;

	private final AccountRepository accountRepository;

	private final TransferRepository transfers;

	TransferService(AccountService accounts, AccountRepository accountRepository, TransferRepository transfers) {
		this.accounts = accounts;
		this.accountRepository = accountRepository;
		this.transfers = transfers;
	}

	@Transactional
	Transfer send(Long fromId, Long toId, Long amount, String note) {
		if (fromId == null || toId == null) {
			throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "fromId and toId are required");
		}
		if (amount == null || amount <= 0) {
			throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Amount must be more than 0");
		}
		if (fromId.equals(toId)) {
			throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "An account cannot send money to itself");
		}

		Account from = this.accounts.get(fromId);
		Account to = this.accounts.get(toId);

		if (amount > from.getBalance()) {
			throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Not enough money");
		}

		from.withdraw(amount);
		to.deposit(amount);
		this.accountRepository.save(from);
		this.accountRepository.save(to);

		return this.transfers.save(new Transfer(fromId, toId, amount, note));
	}

	@Transactional(readOnly = true)
	List<Transfer> history(long accountId) {
		this.accounts.get(accountId);
		return this.transfers.findByFromIdOrToIdOrderByIdAsc(accountId, accountId);
	}

}
