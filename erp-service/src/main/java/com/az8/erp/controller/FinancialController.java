package com.az8.erp.controller;

import com.az8.erp.dto.ApiResponse;
import com.az8.erp.dto.FinancialCreditInfo;
import com.az8.erp.dto.TransactionRecord;
import com.az8.erp.service.FinancialService;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/financial")
@RequiredArgsConstructor
@CrossOrigin(origins = "*")
public class FinancialController {

    private final FinancialService financialService;

    @GetMapping("/credit")
    public ApiResponse<FinancialCreditInfo> getCreditInfo(
            @RequestParam(required = false) String customerId,
            @RequestParam(required = false) String customerName) {
        
        if ((customerId == null || customerId.isEmpty()) && 
            (customerName == null || customerName.isEmpty())) {
            return ApiResponse.error("必须提供 customerId 或 customerName");
        }

        FinancialCreditInfo creditInfo = financialService.getCustomerCreditInfo(customerId, customerName);
        return ApiResponse.success(creditInfo);
    }

    @GetMapping("/transactions")
    public ApiResponse<List<TransactionRecord>> getTransactions(
            @RequestParam String customerId,
            @RequestParam(required = false) String startDate,
            @RequestParam(required = false) String endDate) {
        
        List<TransactionRecord> transactions = financialService.getCustomerTransactions(
                customerId, startDate, endDate);
        return ApiResponse.success(transactions);
    }

    @GetMapping("/health")
    public ApiResponse<String> health() {
        return ApiResponse.success("ERP Financial Service is running");
    }
}
