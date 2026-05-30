<template>
  <div class="dashboard">
    <el-row :gutter="20">
      <el-col :span="24">
        <el-card class="stats-card card-shadow">
          <el-row :gutter="20">
            <el-col :span="6">
              <div class="stat-item">
                <div class="stat-icon blue">
                  <el-icon :size="28"><DocumentChecked /></el-icon>
                </div>
                <div class="stat-content">
                  <div class="stat-value">{{ store.chainHistory.length }}</div>
                  <div class="stat-label">执行任务数</div>
                </div>
              </div>
            </el-col>
            <el-col :span="6">
              <div class="stat-item">
                <div class="stat-icon green">
                  <el-icon :size="28"><CircleCheck /></el-icon>
                </div>
                <div class="stat-content">
                  <div class="stat-value">{{ completedCount }}</div>
                  <div class="stat-label">完成任务</div>
                </div>
              </div>
            </el-col>
            <el-col :span="6">
              <div class="stat-item">
                <div class="stat-icon orange">
                  <el-icon :size="28"><Coin /></el-icon>
                </div>
                <div class="stat-content">
                  <div class="stat-value">{{ totalTokens }}</div>
                  <div class="stat-label">总Token消耗</div>
                </div>
              </div>
            </el-col>
            <el-col :span="6">
              <div class="stat-item">
                <div class="stat-icon" :class="connectionClass">
                  <el-icon :size="28">
                    <component :is="connectionIcon" />
                  </el-icon>
                </div>
                <div class="stat-content">
                  <div class="stat-value">{{ connectionText }}</div>
                  <div class="stat-label">连接状态</div>
                </div>
              </div>
            </el-col>
          </el-row>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="8">
        <TaskForm @chain-update="handleChainUpdate" />
      </el-col>
      <el-col :span="8">
        <ExecutionTree :chain="store.currentChain" @select-step="handleSelectStep" />
      </el-col>
      <el-col :span="8">
        <StepDetail :step="selectedStep" />
      </el-col>
    </el-row>

    <div class="quick-nav">
      <el-button type="primary" @click="$router.push('/history')">
        <el-icon><History /></el-icon>
        查看历史记录
      </el-button>
    </div>

    <HumanApprovalModal />
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useExecutionStore } from '@/stores/execution'
import TaskForm from '@/components/TaskForm.vue'
import ExecutionTree from '@/components/ExecutionTree.vue'
import StepDetail from '@/components/StepDetail.vue'
import HumanApprovalModal from '@/components/HumanApprovalModal.vue'
import { 
  DocumentChecked, CircleCheck, Coin, 
  Connection, Close, History
} from '@element-plus/icons-vue'

const store = useExecutionStore()
const selectedStep = ref(null)

const completedCount = computed(() => {
  return store.chainHistory.filter(c => c.status === 'completed').length
})

const totalTokens = computed(() => {
  return store.chainHistory.reduce((sum, c) => {
    return sum + (c.total_token_usage?.total || 0)
  }, 0)
})

const connectionClass = computed(() => {
  const classes = {
    connected: 'green',
    connecting: 'orange',
    disconnected: 'gray'
  }
  return classes[store.connectionStatus] || 'gray'
})

const connectionIcon = computed(() => {
  const icons = {
    connected: Connection,
    connecting: Connection,
    disconnected: Close
  }
  return icons[store.connectionStatus] || Close
})

const connectionText = computed(() => {
  const texts = {
    connected: '已连接',
    connecting: '连接中',
    disconnected: '未连接'
  }
  return texts[store.connectionStatus] || '未连接'
})

function handleChainUpdate(chain) {
}

function handleSelectStep(step) {
  selectedStep.value = step
}
</script>

<style scoped>
.dashboard {
  padding-bottom: 40px;
}

.stats-card {
  padding: 10px 0;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 10px;
}

.stat-icon {
  width: 56px;
  height: 56px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

.stat-icon.blue {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.stat-icon.green {
  background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
}

.stat-icon.orange {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.stat-icon.gray {
  background: #909399;
}

.stat-content {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: #303133;
  line-height: 1.2;
}

.stat-label {
  font-size: 13px;
  color: #909399;
  margin-top: 4px;
}

.quick-nav {
  text-align: center;
  margin-top: 30px;
}
</style>
