package com.az8.erp.dto;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.List;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class FinancialCreditInfo {
    private String customerId;
    private String customerName;
    private int creditScore;
    private String creditLevel;
    private double outstandingDebt;
    private double creditLimit;
    private double paymentHistoryScore;
    private List<String> riskIndicators;
    private String lastAuditDate;
    private int totalTransactions;
    private double totalTransactionAmount;
}
