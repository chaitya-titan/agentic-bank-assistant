package com.example.bank;

import java.util.List;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.hasSize;
import static org.hamcrest.Matchers.is;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
class TransferApiTests {

	private static final long UNKNOWN_ACCOUNT = 99;

	@Autowired
	private MockMvc mvc;

	private long createAccount(String name, int balance) throws Exception {
		String body = this.mvc
			.perform(post("/accounts").contentType(MediaType.APPLICATION_JSON)
				.content("{\"name\":\"" + name + "\",\"balance\":" + balance + "}"))
			.andExpect(status().isCreated())
			.andReturn()
			.getResponse()
			.getContentAsString();
		return ((Number) com.jayway.jsonpath.JsonPath.read(body, "$.id")).longValue();
	}

	private org.springframework.test.web.servlet.ResultActions send(long fromId, long toId, String amount, String note)
			throws Exception {
		return this.mvc.perform(post("/transfers").contentType(MediaType.APPLICATION_JSON)
			.content("{\"fromId\":" + fromId + ",\"toId\":" + toId + ",\"amount\":" + amount + ",\"note\":\"" + note
					+ "\"}"));
	}

	private void expectBalance(long id, int balance) throws Exception {
		this.mvc.perform(get("/accounts/{id}", id)).andExpect(status().isOk()).andExpect(jsonPath("$.balance",
				is(balance)));
	}

	@Test
	void sendingMoneyMovesIt() throws Exception {
		long asha = createAccount("Asha sends", 1000);
		long ravi = createAccount("Ravi receives", 500);

		send(asha, ravi, "200", "Rent").andExpect(status().isCreated())
			.andExpect(jsonPath("$.fromId", is((int) asha)))
			.andExpect(jsonPath("$.toId", is((int) ravi)))
			.andExpect(jsonPath("$.amount", is(200)))
			.andExpect(jsonPath("$.note", is("Rent")));

		expectBalance(asha, 800);
		expectBalance(ravi, 700);
	}

	@Test
	void sendingMoreThanTheBalanceIsRejectedAndNothingChanges() throws Exception {
		long asha = createAccount("Asha short", 1000);
		long ravi = createAccount("Ravi short", 500);

		send(asha, ravi, "5000", "Rent").andExpect(status().isBadRequest());

		expectBalance(asha, 1000);
		expectBalance(ravi, 500);
	}

	@Test
	void sendingToAnUnknownAccountIsNotFoundAndNothingChanges() throws Exception {
		long asha = createAccount("Asha to nobody", 1000);

		send(asha, UNKNOWN_ACCOUNT, "200", "Rent").andExpect(status().isNotFound());

		expectBalance(asha, 1000);
	}

	@Test
	void anAmountOfZeroIsRejected() throws Exception {
		long asha = createAccount("Asha zero", 1000);
		long ravi = createAccount("Ravi zero", 500);

		send(asha, ravi, "0", "Rent").andExpect(status().isBadRequest());

		expectBalance(asha, 1000);
		expectBalance(ravi, 500);
	}

	@Test
	void aNegativeAmountIsRejected() throws Exception {
		long asha = createAccount("Asha negative", 1000);
		long ravi = createAccount("Ravi negative", 500);

		send(asha, ravi, "-50", "Rent").andExpect(status().isBadRequest());

		expectBalance(asha, 1000);
		expectBalance(ravi, 500);
	}

	@Test
	void sendingToTheSameAccountIsRejected() throws Exception {
		long asha = createAccount("Asha herself", 1000);

		send(asha, asha, "200", "Rent").andExpect(status().isBadRequest());

		expectBalance(asha, 1000);
	}

	@Test
	void aTransferMayLeaveTheSenderBelowTheOpeningMinimum() throws Exception {
		long asha = createAccount("Asha spends down", 1000);
		long ravi = createAccount("Ravi spends up", 500);

		send(asha, ravi, "950", "Rent").andExpect(status().isCreated());

		expectBalance(asha, 50);
		expectBalance(ravi, 1450);
	}

	@Test
	void aNoteOfTheMaximumLengthIsAccepted() throws Exception {
		long asha = createAccount("Asha long note", 1000);
		long ravi = createAccount("Ravi long note", 500);
		String note = "n".repeat(200);

		send(asha, ravi, "200", note).andExpect(status().isCreated()).andExpect(jsonPath("$.note", is(note)));

		expectBalance(asha, 800);
		expectBalance(ravi, 700);
	}

	@Test
	void aNoteOverTheMaximumLengthIsRejectedAndNoMoneyMoves() throws Exception {
		long asha = createAccount("Asha too long a note", 1000);
		long ravi = createAccount("Ravi too long a note", 500);

		send(asha, ravi, "200", "n".repeat(201)).andExpect(status().isBadRequest());

		expectBalance(asha, 1000);
		expectBalance(ravi, 500);
		this.mvc.perform(get("/accounts/{id}/transfers", asha))
			.andExpect(status().isOk())
			.andExpect(jsonPath("$", hasSize(0)));
	}

	@Test
	void twoTransfersAtTheSameMomentCannotTakeABalanceBelowZero() throws Exception {
		long asha = createAccount("Asha at once", 1000);
		long ravi = createAccount("Ravi at once", 500);

		// Only one of these two can be paid out of a balance of 1000.
		List<Integer> statuses = inParallel(List.of(() -> send(asha, ravi, "600", "First").andReturn()
			.getResponse()
			.getStatus(), () -> send(asha, ravi, "600", "Second").andReturn().getResponse().getStatus()));

		assertThat(statuses).containsExactlyInAnyOrder(201, 400);
		expectBalance(asha, 400);
		expectBalance(ravi, 1100);
	}

	@Test
	void manyTransfersAtTheSameMomentLoseNoMoney() throws Exception {
		long asha = createAccount("Asha in a crowd", 1000);
		long ravi = createAccount("Ravi in a crowd", 1000);

		// Ten transfers each way at once: the pair must still hold 2000 between them.
		List<Callable<Integer>> sends = new java.util.ArrayList<>();
		for (int i = 0; i < 10; i++) {
			int index = i;
			sends.add(() -> send(asha, ravi, "50", "Out " + index).andReturn().getResponse().getStatus());
			sends.add(() -> send(ravi, asha, "50", "Back " + index).andReturn().getResponse().getStatus());
		}

		assertThat(inParallel(sends)).containsOnly(201);
		expectBalance(asha, 1000);
		expectBalance(ravi, 1000);
	}

	private <T> List<T> inParallel(List<Callable<T>> work) throws Exception {
		ExecutorService pool = Executors.newFixedThreadPool(work.size());
		try {
			List<T> results = new java.util.ArrayList<>();
			for (Future<T> result : pool.invokeAll(work)) {
				results.add(result.get());
			}
			return results;
		}
		finally {
			pool.shutdown();
		}
	}

	@Test
	void pastTransfersAreShownForAnAccount() throws Exception {
		long asha = createAccount("Asha history", 1000);
		long ravi = createAccount("Ravi history", 500);

		send(asha, ravi, "200", "Rent").andExpect(status().isCreated());

		this.mvc.perform(get("/accounts/{id}/transfers", asha))
			.andExpect(status().isOk())
			.andExpect(jsonPath("$", hasSize(1)))
			.andExpect(jsonPath("$[0].toId", is((int) ravi)))
			.andExpect(jsonPath("$[0].amount", is(200)))
			.andExpect(jsonPath("$[0].note", is("Rent")));
	}

	@Test
	void pastTransfersForAnUnknownAccountAreNotFound() throws Exception {
		this.mvc.perform(get("/accounts/{id}/transfers", UNKNOWN_ACCOUNT)).andExpect(status().isNotFound());
	}

}
