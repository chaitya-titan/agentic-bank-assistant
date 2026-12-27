package com.example.bank;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;

@Entity
public class Transfer {

	static final int NOTE_MAX_LENGTH = 200;

	@Id
	@GeneratedValue(strategy = GenerationType.IDENTITY)
	private Long id;

	@Column(nullable = false)
	private Long fromId;

	@Column(nullable = false)
	private Long toId;

	@Column(nullable = false)
	private long amount;

	@Column(length = NOTE_MAX_LENGTH)
	private String note;

	protected Transfer() {
	}

	Transfer(Long fromId, Long toId, long amount, String note) {
		this.fromId = fromId;
		this.toId = toId;
		this.amount = amount;
		this.note = note;
	}

	public Long getId() {
		return id;
	}

	public Long getFromId() {
		return fromId;
	}

	public Long getToId() {
		return toId;
	}

	public long getAmount() {
		return amount;
	}

	public String getNote() {
		return note;
	}

}
