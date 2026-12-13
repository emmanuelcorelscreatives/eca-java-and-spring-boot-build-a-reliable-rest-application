package com.example.inventory.persistence;

import java.util.List;
import java.util.Optional;
import org.springframework.context.annotation.Profile;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.*;
import com.example.inventory.StockItem;

@Profile("postgres")
public interface InventoryJpaRepository extends JpaRepository<InventoryItemEntity, Long> {
    Optional<InventoryItemEntity> findBySku(String sku);
    @Lock(jakarta.persistence.LockModeType.PESSIMISTIC_WRITE)
    @Query("select i from InventoryItemEntity i where i.sku = :sku")
    Optional<InventoryItemEntity> findLockedBySku(@org.springframework.data.repository.query.Param("sku") String sku);
    @Query("select new com.example.inventory.StockItem(i.sku, i.available) from InventoryItemEntity i order by i.id")
    List<StockItem> boundedRows(Pageable pageable);
}
