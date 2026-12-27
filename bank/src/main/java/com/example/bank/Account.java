package com.example.bank;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;

@Entity
public class Account {

	@Id
	@GeneratedValue(strategy = GenerationType.IDENTITY)
	private Long id;

	@Column(nullable = false, unique = true)
	private String name;

	@Column(nullable = false)
	private long balance;

	protected Account() {
	}

	Account(String name, long balance) {
		this.name = name;
		this.balance = balance;
	}

	public Long getId() {
		return id;
	}

	public String getName() {
		return name;
	}

	public long getBalance() {
		return balance;
	}

	void withdraw(long amount) {
		this.balance -= amount;
	}

	void deposit(long amount) {
		this.balance += amount;
	}

}
