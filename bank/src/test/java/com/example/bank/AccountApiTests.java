package com.example.bank;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import static org.hamcrest.Matchers.contains;
import static org.hamcrest.Matchers.greaterThan;
import static org.hamcrest.Matchers.is;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
class AccountApiTests {

	@Autowired
	private MockMvc mvc;

	private void createAccount(String name, int balance) throws Exception {
		this.mvc.perform(post("/accounts").contentType(MediaType.APPLICATION_JSON)
			.content("{\"name\":\"" + name + "\",\"balance\":" + balance + "}"));
	}

	@Test
	void creatingAnAccountReturnsAnAccountNumber() throws Exception {
		this.mvc
			.perform(post("/accounts").contentType(MediaType.APPLICATION_JSON)
				.content("{\"name\":\"Raj\",\"balance\":100}"))
			.andExpect(status().isCreated())
			.andExpect(jsonPath("$.id", is(greaterThan(0))))
			.andExpect(jsonPath("$.name", is("Raj")))
			.andExpect(jsonPath("$.balance", is(100)));
	}

	@Test
	void showingAnAccountReturnsItsNameAndBalance() throws Exception {
		String body = this.mvc
			.perform(post("/accounts").contentType(MediaType.APPLICATION_JSON)
				.content("{\"name\":\"Meera\",\"balance\":250}"))
			.andReturn()
			.getResponse()
			.getContentAsString();
		int id = com.jayway.jsonpath.JsonPath.read(body, "$.id");

		this.mvc.perform(get("/accounts/{id}", id))
			.andExpect(status().isOk())
			.andExpect(jsonPath("$.name", is("Meera")))
			.andExpect(jsonPath("$.balance", is(250)));
	}

	@Test
	void aStartingAmountBelowTheMinimumIsRejected() throws Exception {
		this.mvc
			.perform(post("/accounts").contentType(MediaType.APPLICATION_JSON)
				.content("{\"name\":\"Asha\",\"balance\":50}"))
			.andExpect(status().isBadRequest());
	}

	@Test
	void aMissingStartingAmountIsRejected() throws Exception {
		this.mvc
			.perform(post("/accounts").contentType(MediaType.APPLICATION_JSON).content("{\"name\":\"Nina\"}"))
			.andExpect(status().isBadRequest());
	}

	@Test
	void aDecimalStartingAmountIsRejected() throws Exception {
		this.mvc
			.perform(post("/accounts").contentType(MediaType.APPLICATION_JSON)
				.content("{\"name\":\"Dev\",\"balance\":100.7}"))
			.andExpect(status().isBadRequest());
	}

	@Test
	void aDuplicateNameIsRejected() throws Exception {
		createAccount("Vikram", 100);

		this.mvc
			.perform(post("/accounts").contentType(MediaType.APPLICATION_JSON)
				.content("{\"name\":\"Vikram\",\"balance\":500}"))
			.andExpect(status().isConflict());
	}

	@Test
	void showingAllAccountsIncludesEachNameAndBalance() throws Exception {
		createAccount("Lata listed", 100);
		createAccount("Omar listed", 750);

		this.mvc.perform(get("/accounts"))
			.andExpect(status().isOk())
			.andExpect(jsonPath("$[?(@.name=='Lata listed')].balance", contains(100)))
			.andExpect(jsonPath("$[?(@.name=='Omar listed')].balance", contains(750)));
	}

	@Test
	void anUnknownAccountNumberIsNotFound() throws Exception {
		this.mvc.perform(get("/accounts/99")).andExpect(status().isNotFound());
	}

}
