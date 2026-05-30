<template>
  <el-card class="task-form-card card-shadow">
    <template #header>
      <div class="card-header">
        <el-icon :size="20" color="#409eff"><DocumentAdd /></el-icon>
        <span class="card-title">提交合同审查任务</span>
      </div>
    </template>

    <el-form :model="form" label-width="100px">
      <el-form-item label="任务名称">
        <el-input
          v-model="form.taskName"
          placeholder="请输入任务名称"
          :disabled="isExecuting"
        />
      </el-form-item>

      <el-form-item label="客户ID">
        <el-input
          v-model="form.customerId"
          placeholder="可选，留空将根据合同内容自动识别"
          :disabled="isExecuting"
        />
      </el-form-item>

      <el-form-item label="合同内容">
        <el-input
          v-model="form.contractContent"
          type="textarea"
          :rows="10"
          placeholder="请粘贴合同文本内容..."
          :disabled="isExecuting"
        />
      </el-form-item>

      <el-form-item label="执行模式">
        <el-radio-group v-model="form.useMock" :disabled="isExecuting">
          <el-radio :value="false">真实模式 (需API Key)</el-radio>
          <el-radio :value="true">模拟模式 (演示用)</el-radio>
        </el-radio-group>
        <div class="mode-hint">
          <el-icon :size="14" color="#e6a23c"><Warning /></el-icon>
          <span>无 OpenAI API Key 时请使用模拟模式</span>
        </div>
      </el-form-item>

      <el-form-item>
        <el-button
          type="primary"
          :icon="VideoPlay"
          @click="handleSubmit"
          :loading="isExecuting"
          :disabled="!form.contractContent"
        >
          {{ isExecuting ? '执行中...' : '开始审查' }}
        </el-button>
        <el-button @click="loadSample" :disabled="isExecuting">
          加载示例合同（低风险）
        </el-button>
        <el-button type="warning" @click="loadHighRiskSample" :disabled="isExecuting">
          加载高风险示例（演示人工审批）
        </el-button>
        <el-button @click="clearForm" :disabled="isExecuting">
          清空
        </el-button>
      </el-form-item>
    </el-form>
  </el-card>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useExecutionStore } from '@/stores/execution'
import { ExecutionWebSocket } from '@/utils/websocket'
import { ElMessage } from 'element-plus'
import { VideoPlay, Warning } from '@element-plus/icons-vue'

const store = useExecutionStore()
const emit = defineEmits(['chain-update'])

const form = reactive({
  taskName: '合同合规审查',
  customerId: '',
  contractContent: '',
  useMock: true
})

const isExecuting = ref(false)
let ws = null

const sampleContract = `合同编号：HT-2026-001
甲方（买方）：华为技术有限公司
乙方（卖方）：本公司

一、合同标的
甲方同意向乙方采购以下产品：
1. 企业级服务器设备，数量100台，单价50,000元
2. 配套软件授权许可，数量100套，单价10,000元

二、合同金额
合同总金额：人民币陆佰万元整（¥6,000,000.00）

三、付款方式
1. 预付款：合同签订后10日内支付30%，即¥1,800,000.00
2. 到货款：设备到货验收后15日内支付50%，即¥3,000,000.00
3. 质保金：验收满1年后10日内支付20%，即¥1,200,000.00

四、合同期限
本合同有效期自签订之日起24个月。

五、违约责任
1. 乙方逾期交货的，每逾期一日按逾期金额的0.05%支付违约金
2. 甲方逾期付款的，每逾期一日按逾期金额的0.03%支付违约金

六、特殊条款
若甲方连续3个月未按时支付货款，乙方有权暂停后续服务并追索全部未付款项。`

const highRiskContract = `合同编号：HT-2026-008
甲方（买方）：小米科技
乙方（卖方）：本公司

一、合同标的
甲方同意向乙方采购以下产品：
1. 高端智能终端设备，数量5000台，单价1,200元
2. 配套云端服务平台，年费1,000,000元/年，共3年

二、合同金额
合同总金额：人民币玖佰万元整（¥9,000,000.00）

三、付款方式
1. 到货款：设备到货验收后30日内支付100%全款

四、合同期限
本合同有效期自签订之日起36个月。

五、违约责任
1. 乙方逾期交货的，每逾期一日按逾期金额的0.1%支付违约金
2. 甲方逾期付款的，每逾期一日按逾期金额的0.05%支付违约金

六、特殊条款
甲方有权在合同履行期间单方面调整采购数量和价格，乙方不得有异议。
甲方可以延期付款最长不超过180天，不视为违约。`

function loadSample() {
  form.taskName = '华为技术有限公司合同审查'
  form.customerId = 'CUST-001'
  form.contractContent = sampleContract
}

function loadHighRiskSample() {
  form.taskName = '小米科技合同审查（高风险）'
  form.customerId = 'CUST-005'
  form.contractContent = highRiskContract
}

function clearForm() {
  form.taskName = '合同合规审查'
  form.customerId = ''
  form.contractContent = ''
  form.useMock = true
  store.clearCurrent()
}

async function handleSubmit() {
  if (!form.contractContent.trim()) {
    ElMessage.warning('请输入合同内容')
    return
  }

  isExecuting.value = true
  store.setExecuting(true)
  store.setConnectionStatus('connecting')

  try {
    const wsUrl = '/ws/execute'
    
    ws = new ExecutionWebSocket(wsUrl, {
      onOpen: () => {
        store.setConnectionStatus('connected')
        const sent = ws.send({
          task_id: Date.now().toString(),
          task_name: form.taskName,
          contract_content: form.contractContent,
          customer_id: form.customerId,
          use_mock: form.useMock
        })
        if (!sent) {
          ElMessage.error('发送任务请求失败')
          cleanupConnection()
        }
      },
      onMessage: (data) => {
        handleMessage(data)
      },
      onClose: () => {
        store.setConnectionStatus('disconnected')
        isExecuting.value = false
        store.setExecuting(false)
      },
      onError: (error) => {
        console.error('WebSocket error:', error)
        if (error.message && error.message.includes('解析失败')) {
          ElMessage.error('数据接收异常，请刷新页面重试')
        } else {
          ElMessage.error('连接出错')
        }
        cleanupConnection()
      }
    })

    await ws.connect()
  } catch (e) {
    console.error('Connection error:', e)
    ElMessage.error('无法连接到服务端')
    isExecuting.value = false
    store.setExecuting(false)
  }
}

function cleanupConnection() {
  if (ws) {
    try {
      ws.close()
    } catch (e) {
      console.error('Error closing connection:', e)
    }
    ws = null
  }
  isExecuting.value = false
  store.setExecuting(false)
  store.setConnectionStatus('disconnected')
}

function handleMessage(data) {
  if (!data || !data.type) {
    console.warn('Received invalid message:', data)
    return
  }

  console.log('Received:', data.type)
  
  if (data.data) {
    try {
      store.updateChain(data.data)
      emit('chain-update', data.data)
      
      if (data.type === 'chain_start' || data.type === 'chain_complete') {
        store.addToHistory(data.data)
      }
    } catch (e) {
      console.error('Error updating chain data:', e)
    }
  }

  switch (data.type) {
    case 'chain_start':
      ElMessage.info('任务开始执行')
      break
    case 'step_start':
      break
    case 'step_complete':
      break
    case 'approval_required':
      store.triggerApprovalRequired(data.data)
      break
    case 'chain_rejected':
      ElMessage.warning('合同已被驳回，流程终止')
      store.clearPendingApproval()
      setTimeout(() => {
        cleanupConnection()
      }, 1000)
      break
    case 'chain_complete':
      ElMessage.success('任务执行完成')
      store.clearPendingApproval()
      setTimeout(() => {
        cleanupConnection()
      }, 500)
      break
    case 'chain_error':
      ElMessage.error(`执行出错: ${data.error}`)
      store.clearPendingApproval()
      cleanupConnection()
      break
    case 'error':
      ElMessage.error(data.message || '发生错误')
      store.clearPendingApproval()
      cleanupConnection()
      break
    default:
      console.log('Unknown message type:', data.type)
  }
}
</script>

<style scoped>
.task-form-card {
  margin-bottom: 20px;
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

.mode-hint {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #e6a23c;
  margin-top: 6px;
}
</style>
