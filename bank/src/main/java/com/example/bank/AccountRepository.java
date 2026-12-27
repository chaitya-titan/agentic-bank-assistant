package com.example.bank;

import java.util.Optional;

import jakarta.persistence.LockModeType;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;

interface AccountRepository extends JpaRepository<Account, Long> {

	boolean existsByName(String name);

	/**
	 * Reads an account and holds its row until the transaction ends, so two transfers at
	 * the same moment take turns instead of overwriting each other's balance.
	 */
	@Lock(LockModeType.PESSIMISTIC_WRITE)
	Optional<Account> findWithLockById(Long id);

}
