package com.example.bank;

import java.util.List;

import org.springframework.data.jpa.repository.JpaRepository;

interface TransferRepository extends JpaRepository<Transfer, Long> {

	List<Transfer> findByFromIdOrToIdOrderByIdAsc(Long fromId, Long toId);

}
