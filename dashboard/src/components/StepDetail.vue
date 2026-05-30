<template>
  <el-card class="step-detail-card card-shadow">
    <template #header>
      <div class="card-header">
        <el-icon :size="20" color="#409eff"><DataAnalysis /></el-icon>
        <span class="card-title">执行详情</span>
      </div>
    </template>

    <div v-if="!step" class="empty-state">
      <el-empty description="点击左侧节点查看详情" :image-size="80" />
    </div>

    <div v-else class="detail-content">
      <div class="detail-section">
        <h4 class="section-title">基本信息</h4>
        <el-descriptions :column="1" border size="small">
          <el-descriptions-item label="任务类型">
            {{ getStepName(step.task_type) }}
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="statusType(step.status)" size="small">
              {{ statusText(step.status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="开始时间">
            {{ formatDateTime(step.start_time) }}
          </el-descriptions-item>
          <el-descriptions-item label="结束时间">
            {{ formatDateTime(step.end_time) || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="耗时">
            {{ getDuration(step.start_time, step.end_time) }}
          </el-descriptions-item>
        </el-descriptions>
      </div>

      <div v-if="hasTokenUsage" class="detail-section">
        <h4 class="section-title">
          <el-icon :size="16"><Coin /></el-icon>
          Token 消耗
        </h4>
        <el-row :gutter="12">
          <el-col :span="8">
            <div class="token-card input">
              <div class="token-value">{{ safeTokenInput }}</div>
              <div class="token-label">输入</div>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="token-card output">
              <div class="token-value">{{ safeTokenOutput }}</div>
              <div class="token-label">输出</div>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="token-card total">
              <div class="token-value">{{ safeTokenTotal }}</div>
              <div class="token-label">总计</div>
            </div>
          </el-col>
        </el-row>
      </div>

      <div v-if="hasToolCalls" class="detail-section">
        <h4 class="section-title">
          <el-icon :size="16"><Connection /></el-icon>
          工具调用
        </h4>
        <div v-for="(tool, index) in safeToolCalls" :key="index" class="tool-detail">
          <div class="tool-header">
            <span class="tool-name">{{ tool.tool_name }}</span>
            <span class="tool-time">{{ tool.timestamp }}</span>
          </div>
          <el-collapse>
            <el-collapse-item title="调用参数">
              <pre class="json-preview">{{ formatJson(tool.input) }}</pre>
            </el-collapse-item>
            <el-collapse-item title="返回结果">
              <pre class="json-preview">{{ formatJson(tool.output) }}</pre>
            </el-collapse-item>
          </el-collapse>
        </div>
      </div>

      <div class="detail-section">
        <el-tabs v-model="activeTab">
          <el-tab-pane label="输入数据" name="input">
            <pre v-if="step.input_data" class="json-preview">{{ formatJson(step.input_data) }}</pre>
            <el-empty v-else description="无输入数据" :image-size="60" />
          </el-tab-pane>
          <el-tab-pane label="输出数据" name="output">
            <pre v-if="step.output_data" class="json-preview">{{ formatJson(step.output_data) }}</pre>
            <el-empty v-else description="无输出数据" :image-size="60" />
          </el-tab-pane>
        </el-tabs>
      </div>

      <div v-if="step.error_message" class="detail-section">
        <el-alert :title="step.error_message" type="error" :closable="false" />
      </div>
    </div>
  </el-card>
</template>

<script setup>
import { ref, computed } from 'vue'
import { DataAnalysis, Coin, Connection } from '@element-plus/icons-vue'

const props = defineProps({
  step: {
    type: Object,
    default: null
  }
})

const activeTab = ref('input')

const hasTokenUsage = computed(() => {
  return props.step && 
         props.step.token_usage && 
         typeof props.step.token_usage.total === 'number' &&
         props.step.token_usage.total > 0
})

const safeTokenInput = computed(() => {
  return props.step?.token_usage?.input || 0
})

const safeTokenOutput = computed(() => {
  return props.step?.token_usage?.output || 0
})

const safeTokenTotal = computed(() => {
  return props.step?.token_usage?.total || 0
})

const hasToolCalls = computed(() => {
  return props.step && 
         Array.isArray(props.step.tool_calls) && 
         props.step.tool_calls.length > 0
})

const safeToolCalls = computed(() => {
  if (!hasToolCalls.value) return []
  return props.step.tool_calls.filter(t => t && typeof t === 'object')
})

function getStepName(taskType) {
  const names = {
    contract_extraction: 'Agent-A: 合同条款提取',
    financial_query: 'HTTP调用: ERP财务查询',
    risk_assessment: 'Agent-B: 合规风险评估',
    final_report: '生成最终报告'
  }
  return names[taskType] || taskType
}

function statusType(status) {
  const types = {
    pending: 'info',
    running: 'warning',
    completed: 'success',
    failed: 'danger'
  }
  return types[status] || 'info'
}

function statusText(status) {
  const texts = {
    pending: '等待中',
    running: '执行中',
    completed: '已完成',
    failed: '失败'
  }
  return texts[status] || status
}

function formatDateTime(timeStr) {
  if (!timeStr) return ''
  const date = new Date(timeStr)
  return date.toLocaleString('zh-CN')
}

function getDuration(start, end) {
  if (!start || !end) return '-'
  const diff = new Date(end) - new Date(start)
  const seconds = Math.floor(diff / 1000)
  const ms = diff % 1000
  if (seconds > 0) {
    return `${seconds}.${ms} 秒`
  }
  return `${ms} 毫秒`
}

function formatJson(data) {
  try {
    return JSON.stringify(data, null, 2)
  } catch (e) {
    return String(data)
  }
}
</script>

<style scoped>
.step-detail-card {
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
}

.empty-state {
  padding: 40px 20px;
}

.detail-content {
  max-height: calc(100vh - 200px);
  overflow-y: auto;
  padding-right: 10px;
}

.detail-section {
  margin-bottom: 20px;
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.token-card {
  text-align: center;
  padding: 15px;
  border-radius: 8px;
}

.token-card.input {
  background: #ecf5ff;
}

.token-card.output {
  background: #f0f9eb;
}

.token-card.total {
  background: #fdf6ec;
}

.token-value {
  font-size: 24px;
  font-weight: 700;
  color: #409eff;
}

.token-label {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.tool-detail {
  margin-bottom: 12px;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  overflow: hidden;
}

.tool-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 15px;
  background: #f5f7fa;
}

.tool-name {
  font-weight: 600;
  color: #409eff;
}

.tool-time {
  font-size: 12px;
  color: #909399;
}

.json-preview {
  background: #282c34;
  color: #abb2bf;
  padding: 15px;
  border-radius: 4px;
  font-size: 12px;
  line-height: 1.6;
  max-height: 300px;
  overflow: auto;
  margin: 0;
}
</style>
