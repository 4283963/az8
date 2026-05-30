package com.az8.erp.dto;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class TransactionRecord {
    private String transactionId;
    private String customerId;
    private String transactionDate;
    private double amount;
    private String type;
    private String status;
    private String description;
}
