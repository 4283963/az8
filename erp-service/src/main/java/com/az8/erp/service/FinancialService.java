package com.az8.erp.service;

import com.az8.erp.dto.FinancialCreditInfo;
import com.az8.erp.dto.TransactionRecord;
import org.springframework.stereotype.Service;

import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.*;

@Service
public class FinancialService {

    private static final Map<String, FinancialCreditInfo> CUSTOMER_CREDIT_DATA = new HashMap<>();
    private static final Map<String, List<TransactionRecord>> CUSTOMER_TRANSACTIONS = new HashMap<>();

    static {
        initMockData();
    }

    private static void initMockData() {
        addCustomerCreditData("CUST-001", "华为技术有限公司", 850, "A", 1500000, 5000000, 92.5,
                Arrays.asList("历史交易记录良好", "付款及时", "无逾期记录"), "2026-04-15", 128, 25800000);

        addCustomerCreditData("CUST-002", "阿里巴巴集团", 920, "AA", 800000, 10000000, 98.0,
                Arrays.asList("优质客户", "交易量大且稳定", "信用评级优秀"), "2026-03-20", 256, 58600000);

        addCustomerCreditData("CUST-003", "腾讯科技", 780, "B+", 3200000, 5000000, 85.0,
                Arrays.asList("负债较高", "近期有延期付款记录", "建议关注现金流"), "2026-05-01", 89, 12500000);

        addCustomerCreditData("CUST-004", "字节跳动", 720, "B", 5800000, 8000000, 72.0,
                Arrays.asList("负债水平偏高", "多次延期付款", "建议限制信用额度", "需提供额外担保"), "2026-04-28", 45, 6800000);

        addCustomerCreditData("CUST-005", "小米科技", 650, "C", 8500000, 3000000, 58.5,
                Arrays.asList("高负债", "多次逾期", "信用风险较高", "建议谨慎合作", "需预付款"), "2026-05-10", 32, 3200000);
    }

    private static void addCustomerCreditData(String customerId, String customerName, int creditScore,
                                              String creditLevel, double outstandingDebt, double creditLimit,
                                              double paymentHistoryScore, List<String> riskIndicators,
                                              String lastAuditDate, int totalTransactions, double totalTransactionAmount) {
        FinancialCreditInfo info = FinancialCreditInfo.builder()
                .customerId(customerId)
                .customerName(customerName)
                .creditScore(creditScore)
                .creditLevel(creditLevel)
                .outstandingDebt(outstandingDebt)
                .creditLimit(creditLimit)
                .paymentHistoryScore(paymentHistoryScore)
                .riskIndicators(riskIndicators)
                .lastAuditDate(lastAuditDate)
                .totalTransactions(totalTransactions)
                .totalTransactionAmount(totalTransactionAmount)
                .build();
        CUSTOMER_CREDIT_DATA.put(customerId, info);
        CUSTOMER_CREDIT_DATA.put(customerName, info);
    }

    public FinancialCreditInfo getCustomerCreditInfo(String customerId, String customerName) {
        FinancialCreditInfo info = null;
        
        if (customerId != null && !customerId.isEmpty()) {
            info = CUSTOMER_CREDIT_DATA.get(customerId);
        }
        
        if (info == null && customerName != null && !customerName.isEmpty()) {
            info = CUSTOMER_CREDIT_DATA.get(customerName);
        }
        
        if (info == null) {
            info = generateRandomCreditInfo(customerId, customerName);
        }
        
        return info;
    }

    private FinancialCreditInfo generateRandomCreditInfo(String customerId, String customerName) {
        Random random = new Random();
        int baseCredit = 500 + random.nextInt(400);
        
        List<String> riskIndicators = new ArrayList<>();
        String creditLevel;
        
        if (baseCredit >= 850) {
            creditLevel = "AA";
            riskIndicators.add("优质客户");
            riskIndicators.add("信用记录良好");
        } else if (baseCredit >= 750) {
            creditLevel = "A";
            riskIndicators.add("信用良好");
        } else if (baseCredit >= 650) {
            creditLevel = "B";
            riskIndicators.add("中等风险");
            if (random.nextBoolean()) {
                riskIndicators.add("建议关注");
            }
        } else {
            creditLevel = "C";
            riskIndicators.add("较高风险");
            riskIndicators.add("建议谨慎处理");
        }

        return FinancialCreditInfo.builder()
                .customerId(customerId != null ? customerId : "CUST-" + UUID.randomUUID().toString().substring(0, 8).toUpperCase())
                .customerName(customerName != null ? customerName : "未知客户")
                .creditScore(baseCredit)
                .creditLevel(creditLevel)
                .outstandingDebt(Math.round(100000 + random.nextDouble() * 5000000))
                .creditLimit(Math.round(1000000 + random.nextDouble() * 10000000))
                .paymentHistoryScore(Math.round(50 + random.nextDouble() * 50))
                .riskIndicators(riskIndicators)
                .lastAuditDate(LocalDate.now().format(DateTimeFormatter.ISO_DATE))
                .totalTransactions(10 + random.nextInt(200))
                .totalTransactionAmount(Math.round(1000000 + random.nextDouble() * 50000000))
                .build();
    }

    public List<TransactionRecord> getCustomerTransactions(String customerId, String startDate, String endDate) {
        List<TransactionRecord> transactions = CUSTOMER_TRANSACTIONS.get(customerId);
        
        if (transactions == null) {
            transactions = generateRandomTransactions(customerId);
            CUSTOMER_TRANSACTIONS.put(customerId, transactions);
        }

        List<TransactionRecord> filtered = new ArrayList<>();
        for (TransactionRecord tx : transactions) {
            boolean inRange = true;
            if (startDate != null && tx.getTransactionDate().compareTo(startDate) < 0) {
                inRange = false;
            }
            if (endDate != null && tx.getTransactionDate().compareTo(endDate) > 0) {
                inRange = false;
            }
            if (inRange) {
                filtered.add(tx);
            }
        }

        return filtered;
    }

    private List<TransactionRecord> generateRandomTransactions(String customerId) {
        List<TransactionRecord> transactions = new ArrayList<>();
        Random random = new Random();
        String[] types = {"PAYMENT", "INVOICE", "REFUND", "CREDIT"};
        String[] statuses = {"COMPLETED", "PENDING", "FAILED"};
        String[] descriptions = {"货款支付", "服务费用", "产品采购", "咨询服务费", "技术支持费"};

        for (int i = 0; i < 20; i++) {
            LocalDate date = LocalDate.now().minusDays(random.nextInt(365));
            transactions.add(TransactionRecord.builder()
                    .transactionId("TX-" + UUID.randomUUID().toString().substring(0, 12).toUpperCase())
                    .customerId(customerId)
                    .transactionDate(date.format(DateTimeFormatter.ISO_DATE))
                    .amount(Math.round(1000 + random.nextDouble() * 500000))
                    .type(types[random.nextInt(types.length)])
                    .status(statuses[random.nextInt(statuses.length)])
                    .description(descriptions[random.nextInt(descriptions.length)])
                    .build());
        }

        transactions.sort((a, b) -> b.getTransactionDate().compareTo(a.getTransactionDate()));
        return transactions;
    }
}
