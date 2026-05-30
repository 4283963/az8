<template>
  <div class="history-page">
    <el-card class="card-shadow">
      <template #header>
        <div class="card-header">
          <div class="header-left">
            <el-icon :size="20" color="#409eff"><History /></el-icon>
            <span class="card-title">执行历史</span>
          </div>
          <el-button type="primary" @click="$router.push('/')">
            <el-icon><Back /></el-icon>
            返回执行
          </el-button>
        </div>
      </template>

      <el-table :data="store.chainHistory" v-loading="false" empty-text="暂无执行记录">
        <el-table-column prop="task_name" label="任务名称" min-width="200">
          <template #default="{ row }">
            <div class="task-name-cell">
              <el-icon color="#409eff"><Document /></el-icon>
              <span>{{ row.task_name || '未命名任务' }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small">
              {{ statusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="执行步骤" width="120">
          <template #default="{ row }">
            <span>{{ row.steps?.length || 0 }} 步</span>
          </template>
        </el-table-column>

        <el-table-column label="Token消耗" width="120">
          <template #default="{ row }">
            <span class="token-count">
              <el-icon :size="14" color="#e6a23c"><Coin /></el-icon>
              {{ row.total_token_usage?.total || 0 }}
            </span>
          </template>
        </el-table-column>

        <el-table-column label="风险等级" width="100">
          <template #default="{ row }">
            <el-tag 
              v-if="row.final_result" 
              :type="riskType(row.final_result.overall_risk_level)" 
              size="small"
            >
              {{ riskText(row.final_result.overall_risk_level) }}
            </el-tag>
            <span v-else class="text-muted">-</span>
          </template>
        </el-table-column>

        <el-table-column prop="start_time" label="开始时间" width="180">
          <template #default="{ row }">
            {{ formatDateTime(row.start_time) }}
          </template>
        </el-table-column>

        <el-table-column label="耗时" width="120">
          <template #default="{ row }">
            {{ getDuration(row.start_time, row.end_time) }}
          </template>
        </el-table-column>

        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="viewDetail(row)">
              查看详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog
      v-model="detailVisible"
      title="执行详情"
      width="90%"
      :close-on-click-modal="false"
    >
      <div v-if="currentChain" class="detail-dialog">
        <el-row :gutter="20">
          <el-col :span="12">
            <ExecutionTree :chain="currentChain" @select-step="handleSelectStep" />
          </el-col>
          <el-col :span="12">
            <StepDetail :step="selectedStep" />
          </el-col>
        </el-row>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useExecutionStore } from '@/stores/execution'
import ExecutionTree from '@/components/ExecutionTree.vue'
import StepDetail from '@/components/StepDetail.vue'
import { History, Back, Document, Coin } from '@element-plus/icons-vue'

const store = useExecutionStore()
const detailVisible = ref(false)
const currentChain = ref(null)
const selectedStep = ref(null)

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

function formatDateTime(timeStr) {
  if (!timeStr) return '-'
  const date = new Date(timeStr)
  return date.toLocaleString('zh-CN')
}

function getDuration(start, end) {
  if (!start) return '-'
  if (!end) return '执行中'
  const diff = new Date(end) - new Date(start)
  const seconds = Math.floor(diff / 1000)
  if (seconds > 60) {
    return `${Math.floor(seconds / 60)}分${seconds % 60}秒`
  }
  return `${seconds}秒`
}

function viewDetail(chain) {
  currentChain.value = chain
  selectedStep.value = null
  detailVisible.value = true
}

function handleSelectStep(step) {
  selectedStep.value = step
}
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
}

.task-name-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.token-count {
  display: flex;
  align-items: center;
  gap: 4px;
}

.text-muted {
  color: #c0c4cc;
}

.detail-dialog {
  min-height: 500px;
}
</style>
