<template>
  <el-card class="execution-tree-card card-shadow">
    <template #header>
      <div class="card-header">
        <el-icon :size="20" color="#409eff"><Share /></el-icon>
        <span class="card-title">执行链路</span>
        <div class="header-right">
          <el-tag v-if="chain" :type="statusType(chain.status)" size="small">
            {{ statusText(chain.status) }}
          </el-tag>
        </div>
      </div>
    </template>

    <div v-if="!chain" class="empty-state">
      <el-empty description="暂无执行数据，请提交任务开始执行" />
    </div>

    <div v-else class="tree-container">
      <div v-for="(step, index) in safeSteps" :key="safeKey(step, index)" class="step-item">
        <div class="step-connector" v-if="index > 0">
          <div class="connector-line"></div>
          <el-icon class="connector-arrow"><ArrowDown /></el-icon>
        </div>
        
        <div 
          class="step-node"
          :class="{ 
            'step-running': step.status === 'running',
            'step-completed': step.status === 'completed',
            'step-failed': step.status === 'failed',
            'step-paused': step.status === 'paused' || step.status === 'waiting_approval',
            'step-approved': step.status === 'approved',
            'step-rejected': step.status === 'rejected'
          }"
          @click="selectStep(step)"
        >
          <div class="step-header">
            <div class="step-icon">
              <el-icon :size="24">
                <component :is="getStepIcon(step.task_type)" />
              </el-icon>
            </div>
            <div class="step-info">
              <div class="step-name">{{ getStepName(step.task_type) }}</div>
              <div class="step-time">
                {{ formatTime(step.start_time) }}
              </div>
            </div>
            <div class="step-status">
              <el-tag :type="statusType(step.status)" size="small">
                {{ statusText(step.status) }}
              </el-tag>
            </div>
          </div>
          
          <div class="step-tokens" v-if="step.token_usage && step.token_usage.total > 0">
            <el-icon :size="14"><Coin /></el-icon>
            <span>Token: {{ step.token_usage.total }}</span>
          </div>

          <div class="step-tools" v-if="step.tool_calls && step.tool_calls.length > 0">
            <div v-for="(tool, i) in step.tool_calls" :key="i" class="tool-call">
              <el-icon :size="12" color="#67c23a"><Check /></el-icon>
              <span>{{ tool.tool_name }}</span>
            </div>
          </div>
        </div>
      </div>

      <div class="final-result" v-if="chain.final_result">
        <div class="connector-line"></div>
        <el-icon class="connector-arrow"><ArrowDown /></el-icon>
        
        <div class="result-node">
          <div class="result-header">
            <el-icon :size="24" color="#67c23a"><SuccessFilled /></el-icon>
            <span class="result-title">审查完成</span>
          </div>
          <div class="result-summary">
            <div class="result-item">
              <span class="label">风险等级:</span>
              <el-tag :type="riskType(chain.final_result.overall_risk_level)">
                {{ riskText(chain.final_result.overall_risk_level) }}
              </el-tag>
            </div>
            <div class="result-item">
              <span class="label">总Token:</span>
              <span class="value">{{ safeTokenTotal }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </el-card>
</template>

<script setup>
import { computed } from 'vue'
import { ElIcon } from 'element-plus'
import { 
  ArrowDown, Check, Coin, Share,
  Document, Money, Warning, CircleCheck, SuccessFilled,
  User, FolderAdd, Lock
} from '@element-plus/icons-vue'

const props = defineProps({
  chain: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['select-step'])

const safeSteps = computed(() => {
  if (!props.chain || !Array.isArray(props.chain.steps)) {
    return []
  }
  return props.chain.steps.filter(step => step && typeof step === 'object')
})

const safeTokenTotal = computed(() => {
  if (!props.chain || !props.chain.total_token_usage) {
    return 0
  }
  return props.chain.total_token_usage.total || 0
})

function safeKey(step, index) {
  if (step && step.step_id) {
    return step.step_id
  }
  return `step-${index}`
}

function getStepIcon(taskType) {
  const icons = {
    contract_extraction: Document,
    financial_query: Money,
    risk_assessment: Warning,
    human_approval: User,
    archive: FolderAdd,
    final_report: CircleCheck
  }
  return icons[taskType] || Document
}

function getStepName(taskType) {
  const names = {
    contract_extraction: 'Agent-A: 合同条款提取',
    financial_query: 'HTTP调用: ERP财务查询',
    risk_assessment: 'Agent-B: 合规风险评估',
    human_approval: '人工介入: 法务经理审批',
    archive: '合同归档',
    final_report: '生成最终报告'
  }
  return names[taskType] || taskType
}

function statusType(status) {
  const types = {
    pending: 'info',
    running: 'warning',
    completed: 'success',
    failed: 'danger',
    paused: 'info',
    waiting_approval: 'danger',
    approved: 'success',
    rejected: 'danger'
  }
  return types[status] || 'info'
}

function statusText(status) {
  const texts = {
    pending: '等待中',
    running: '执行中',
    completed: '已完成',
    failed: '失败',
    paused: '已暂停',
    waiting_approval: '待审批',
    approved: '已批准',
    rejected: '已驳回'
  }
  return texts[status] || status
}

function riskType(level) {
  const types = {
    low: 'success',
    medium: 'warning',
    high: 'danger'
  }
  return types[level] || 'info'
}

function riskText(level) {
  const texts = {
    low: '低风险',
    medium: '中风险',
    high: '高风险'
  }
  return texts[level] || level
}

function formatTime(timeStr) {
  if (!timeStr) return ''
  const date = new Date(timeStr)
  return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

function selectStep(step) {
  emit('select-step', step)
}
</script>

<style scoped>
.execution-tree-card {
  height: 100%;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  flex: 1;
}

.header-right {
  margin-left: auto;
}

.empty-state {
  padding: 40px 20px;
}

.tree-container {
  padding: 10px;
}

.step-item {
  margin-bottom: 10px;
}

.step-connector {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 5px 0;
}

.connector-line {
  width: 2px;
  height: 20px;
  background: linear-gradient(to bottom, #409eff, #409eff);
}

.connector-arrow {
  color: #409eff;
  font-size: 14px;
}

.step-node {
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  padding: 15px;
  cursor: pointer;
  transition: all 0.3s;
  background: white;
}

.step-node:hover {
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.step-running {
  border-color: #e6a23c;
  background: #fdf6ec;
  animation: pulse 1.5s infinite;
}

.step-completed {
  border-color: #67c23a;
  background: #f0f9eb;
}

.step-failed {
  border-color: #f56c6c;
  background: #fef0f0;
}

.step-paused {
  border-color: #909399;
  background: #f4f4f5;
}

.step-paused .step-icon {
  color: #909399;
}

.step-approved {
  border-color: #67c23a;
  background: #f0f9eb;
}

.step-rejected {
  border-color: #f56c6c;
  background: #fef0f0;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.7; }
}

.step-header {
  display: flex;
  align-items: center;
  gap: 12px;
}

.step-icon {
  color: #409eff;
}

.step-info {
  flex: 1;
}

.step-name {
  font-weight: 600;
  font-size: 14px;
}

.step-time {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.step-tokens {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 8px;
  font-size: 12px;
  color: #606266;
}

.step-tools {
  margin-top: 8px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.tool-call {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #67c23a;
  background: #f0f9eb;
  padding: 2px 8px;
  border-radius: 4px;
}

.final-result {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-top: 10px;
}

.result-node {
  border: 2px solid #67c23a;
  border-radius: 8px;
  padding: 20px;
  background: #f0f9eb;
  width: 100%;
}

.result-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.result-title {
  font-weight: 600;
  font-size: 15px;
  color: #67c23a;
}

.result-summary {
  display: flex;
  gap: 20px;
}

.result-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.result-item .label {
  font-size: 13px;
  color: #606266;
}

.result-item .value {
  font-weight: 600;
  font-size: 14px;
}
</style>
