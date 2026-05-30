# 企业内部合规审批多Agent协同编排与审计系统

本项目是一个企业级合规审批智能协同平台，采用多Agent架构实现合同审查的自动化流程。

## 项目架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        Vue3 前端看板                              │
│  ┌────────────┐  ┌────────────┐  ┌────────────────────────────┐ │
│  │ 任务提交   │  │ 执行链路   │  │  详情/Token/工具调用统计    │ │
│  └────────────┘  └────────────┘  └────────────────────────────┘ │
└────────────────────────────────┬────────────────────────────────┘
                                 │ WebSocket + HTTP
┌────────────────────────────────▼────────────────────────────────┐
│                    Python Agent 核心模块                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐ │
│  │  编排器     │──▶│ Agent-A    │  │  审计追踪 (Audit Trail)  │ │
│  │ Orchestrator│  │ 合同提取   │  └─────────────────────────┘ │
│  └─────────────┘  └─────────────┘                              │
│         │          ┌─────────────┐                              │
│         └─────────▶│ Agent-B    │                              │
│                    │ 风险评估   │                              │
│                    └─────────────┘                              │
│                          │ HTTP 调用                             │
└──────────────────────────┼──────────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────────┐
│                    Java ERP 财务服务                              │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  /api/financial/credit    - 财务征信查询                   │  │
│  │  /api/financial/transactions - 交易记录查询                │  │
│  └───────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

## 模块说明

### 1. Python Agent Core (`agent-core/`)

基于 LangChain 的多Agent编排引擎，负责：
- 接收合同审查任务
- 协调 Agent-A（合同条款提取）和 Agent-B（风险评估）
- 调用 Java ERP 服务获取财务数据
- 实时追踪执行链路和 Token 消耗
- 通过 WebSocket 流式推送执行状态

**核心文件：**
- [main.py](file:///Users/kl/Documents/trae_projects1/az8/agent-core/src/main.py) - FastAPI 服务入口
- [orchestrator.py](file:///Users/kl/Documents/trae_projects1/az8/agent-core/src/agents/orchestrator.py) - Agent 编排器
- [contract_extraction_agent.py](file:///Users/kl/Documents/trae_projects1/az8/agent-core/src/agents/contract_extraction_agent.py) - Agent A
- [risk_assessment_agent.py](file:///Users/kl/Documents/trae_projects1/az8/agent-core/src/agents/risk_assessment_agent.py) - Agent B
- [audit_tracker.py](file:///Users/kl/Documents/trae_projects1/az8/agent-core/src/utils/audit_tracker.py) - 审计追踪器

### 2. Java ERP Service (`erp-service/`)

基于 Spring Boot 的企业财务数据服务，提供：
- 客户财务征信查询
- 客户交易记录查询
- 模拟数据（包含5家知名企业的财务数据）

**核心文件：**
- [ErpServiceApplication.java](file:///Users/kl/Documents/trae_projects1/az8/erp-service/src/main/java/com/az8/erp/ErpServiceApplication.java) - Spring Boot 入口
- [FinancialController.java](file:///Users/kl/Documents/trae_projects1/az8/erp-service/src/main/java/com/az8/erp/controller/FinancialController.java) - REST API
- [FinancialService.java](file:///Users/kl/Documents/trae_projects1/az8/erp-service/src/main/java/com/az8/erp/service/FinancialService.java) - 业务逻辑

### 3. Vue3 Dashboard (`dashboard/`)

执行链路可视化看板，功能包括：
- 任务提交表单
- 实时执行链路树状图
- 步骤详情（输入/输出、Token消耗、工具调用）
- 历史记录查询

**核心文件：**
- [Dashboard.vue](file:///Users/kl/Documents/trae_projects1/az8/dashboard/src/views/Dashboard.vue) - 主面板
- [ExecutionTree.vue](file:///Users/kl/Documents/trae_projects1/az8/dashboard/src/components/ExecutionTree.vue) - 执行链路树
- [StepDetail.vue](file:///Users/kl/Documents/trae_projects1/az8/dashboard/src/components/StepDetail.vue) - 步骤详情
- [TaskForm.vue](file:///Users/kl/Documents/trae_projects1/az8/dashboard/src/components/TaskForm.vue) - 任务表单

## 快速开始

### 前置条件

- Python 3.10+
- Java 17+
- Node.js 18+
- OpenAI API Key

### 启动顺序

#### 1. 启动 Java ERP 服务

```bash
cd erp-service
mvn clean package
mvn spring-boot:run
```

服务将在 `http://localhost:8080` 启动

**测试接口：**
```bash
# 查询财务征信
curl "http://localhost:8080/api/financial/credit?customerId=CUST-001"

# 健康检查
curl http://localhost:8080/api/financial/health
```

#### 2. 启动 Python Agent Core

```bash
cd agent-core
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env，填入 OPENAI_API_KEY

python -m src.main
```

服务将在 `http://localhost:8000` 启动

**测试接口：**
```bash
# 健康检查
curl http://localhost:8000/health

# 查询所有执行链
curl http://localhost:8000/api/chains
```

#### 3. 启动 Vue3 前端

```bash
cd dashboard
npm install
npm run dev
```

前端将在 `http://localhost:3000` 启动

## 执行流程

1. **用户提交任务**：在前端输入合同内容，点击"开始审查"
2. **WebSocket 连接**：前端与 Agent Core 建立 WebSocket 连接
3. **Agent-A 执行**：提取合同关键条款（客户名称、金额、期限、付款条款等）
4. **ERP 调用**：通过 HTTP 调用 Java 服务查询客户财务征信
5. **Agent-B 执行**：结合合同条款和财务数据，计算合规风险等级
6. **结果汇总**：生成最终审查报告
7. **实时展示**：每一步执行状态都通过 WebSocket 推送到前端，以树状图展示

## 预置客户数据

ERP 服务预置了以下客户数据：

| 客户ID | 客户名称 | 信用等级 | 信用分 |
|--------|----------|----------|--------|
| CUST-001 | 华为技术有限公司 | A | 850 |
| CUST-002 | 阿里巴巴集团 | AA | 920 |
| CUST-003 | 腾讯科技 | B+ | 780 |
| CUST-004 | 字节跳动 | B | 720 |
| CUST-005 | 小米科技 | C | 650 |

## 审计数据说明

每一次执行都会记录以下审计信息：
- **执行链路**：完整的任务执行步骤和依赖关系
- **Token 消耗**：每个 Agent 调用的输入/输出 Token 数
- **工具调用**：HTTP 调用的参数、返回结果、耗时
- **中间结果**：每个步骤的输入和输出数据
- **时间统计**：每个步骤的开始/结束时间和耗时

## API 文档

### Python Agent Core

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/health` | 健康检查 |
| GET | `/api/chains` | 获取所有执行链 |
| GET | `/api/chains/{chain_id}` | 获取指定执行链详情 |
| POST | `/api/tasks/submit` | 提交任务 |
| WS | `/ws/execute` | WebSocket 执行通道 |

### Java ERP Service

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/financial/credit` | 查询财务征信 |
| GET | `/api/financial/transactions` | 查询交易记录 |
| GET | `/api/financial/health` | 健康检查 |
