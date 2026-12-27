package com.example.bank;

import java.util.List;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
class TransferController {

	private final TransferService transfers;

	TransferController(TransferService transfers) {
		this.transfers = transfers;
	}

	@PostMapping("/transfers")
	@ResponseStatus(HttpStatus.CREATED)
	Transfer send(@RequestBody TransferRequest request) {
		return this.transfers.send(request.fromId(), request.toId(), request.amount(), request.note());
	}

	@GetMapping("/accounts/{id}/transfers")
	List<Transfer> history(@PathVariable long id) {
		return this.transfers.history(id);
	}

	record TransferRequest(Long fromId, Long toId, Long amount, String note) {
	}

}
