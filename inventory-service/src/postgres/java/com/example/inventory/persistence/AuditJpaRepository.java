package com.example.inventory.persistence;

import org.springframework.context.annotation.Profile;
import org.springframework.data.jpa.repository.JpaRepository;

@Profile("postgres")
public interface AuditJpaRepository extends JpaRepository<AuditEventEntity, Long> {}
