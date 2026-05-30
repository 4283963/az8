<template>
  <el-dialog
    v-model="visible"
    title="紧急：高风险合同需要人工审批"
    width="900px"
    :close-on-click-modal="false"
    :close-on-press-escape="false"
    :show-close="false"
    class="approval-dialog"
  >
    <div class="approval-container">
      <div class="risk-alert">
        <el-alert
          title="系统检测到高风险合同"
          :description="`风险评分：${riskScore}分，超过80分阈值，需法务经理人工介入审批`"
          type="error"
          :closable="false"
          show-icon
        >
          <template #icon>
            <el-icon :size="24"><Warning /></el-icon>
          </template>
        </el-alert>
      </div>

      <div class="deadline-info">
        <el-icon color="#f56c6c"><Timer /></el-icon>
        <span> 审批截止时间：{{ formatDeadline(approvalDeadline) }}</span>
        <el-tag size="small" type="danger" style="margin-left: 12px;">24小时内必须处理</el-tag>
      </div>

      <el-tabs v-model="activeTab" class="approval-tabs">
        <el-tab-pane label="风险详情" name="risk">
          <div class="risk-details">
            <div class="score-circle">
              <div class="score-value" :class="scoreClass">{{ riskScore }}</div>
              <div class="score-label">风险分值</div>
            </div>
            
            <div class="risk-factors">
              <h4>风险因素</h4>
              <ul>
                <li v-for="(factor, idx) in riskFactors" :key="idx">
                  <el-icon><WarningFilled /></el-icon>
                  {{ factor }}
                </li>
              </ul>
            </div>

            <div class="recommendations">
              <h4>系统建议</h4>
              <el-alert
                v-for="(rec, idx) in recommendations"
                :key="idx"
                :title="rec"
                type="warning"
                :closable="false"
                show-icon
                class="recommendation-item"
              />
            </div>
          </div>
        </el-tab-pane>

        <el-tab-pane label="合同预览" name="contract">
          <div class="contract-preview">
            <pre class="contract-text">{{ contractSnapshot }}</pre>
          </div>
        </el-tab-pane>

        <el-tab-pane label="AI 分析结果" name="analysis">
          <div class="analysis-results">
            <div class="analysis-section">
              <h4>合同条款提取</h4>
              <el-descriptions :column="2" border>
                <el-descriptions-item label="客户名称">
                  {{ extractedInfo?.customer_name || '-' }}
                </el-descriptions-item>
                <el-descriptions-item label="合同金额">
                  ¥{{ formatAmount(extractedInfo?.contract_amount) }}
                </el-descriptions-item>
                <el-descriptions-item label="合同期限">
                  {{ extractedInfo?.contract_duration_months || '-' }} 个月
                </el-descriptions-item>
                <el-descriptions-item label="付款方式">
                  {{ extractedInfo?.payment_terms || '-' }}
                </el-descriptions-item>
              </el-descriptions>

              <h4 style="margin-top: 20px;">关键条款</h4>
              <el-table :data="extractedInfo?.key_clauses || []" size="small">
                <el-table-column prop="clause_type" label="条款类型" width="150" />
                <el-table-column prop="content" label="内容" />
                <el-table-column prop="risk_level" label="风险等级" width="120">
                  <template #default="{ row }">
                    <el-tag :type="getRiskTagType(row.risk_level)" size="small">
                      {{ getRiskLabel(row.risk_level) }}
                    </el-tag>
                  </template>
                </el-table-column>
              </el-table>
            </div>

            <div class="analysis-section">
              <h4>财务征信信息</h4>
              <el-descriptions :column="2" border>
                <el-descriptions-item label="信用评分">
                  {{ financialInfo?.credit_score || '-' }}
                </el-descriptions-item>
                <el-descriptions-item label="信用等级">
                  <el-tag :type="getCreditTagType(financialInfo?.credit_level)" size="small">
                    {{ financialInfo?.credit_level || '-' }}
                  </el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="未结清债务">
                  ¥{{ formatAmount(financialInfo?.outstanding_debt) }}
                </el-descriptions-item>
                <el-descriptions-item label="付款历史评分">
                  {{ financialInfo?.payment_history_score || '-' }}
                </el-descriptions-item>
              </el-descriptions>

              <h4 style="margin-top: 20px;">风险指标</h4>
              <el-table :data="financialInfo?.risk_indicators?.map(r => ({ indicator: r })) || []" size="small">
                <el-table-column prop="indicator" label="风险指标描述" />
              </el-table>
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>

      <div class="approval-form">
        <el-form :model="approvalForm" label-width="100px">
          <el-form-item label="审批人" required>
            <el-input v-model="approvalForm.approver" placeholder="请输入法务经理姓名" />
          </el-form-item>
          <el-form-item label="审批意见" required>
            <el-input
              v-model="approvalForm.comment"
              type="textarea"
              :rows="3"
              placeholder="请输入审批意见（必填）"
            />
          </el-form-item>
        </el-form>
      </div>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button type="danger" size="large" :loading="submitting" @click="handleReject">
          <el-icon><Close /></el-icon>
          驳回
        </el-button>
        <el-button type="success" size="large" :loading="submitting" @click="handleApprove">
          <el-icon><Check /></el-icon>
          同意
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Warning, Timer, WarningFilled, Close, Check } from '@element-plus/icons-vue'
import { useExecutionStore } from '../stores/execution'

const store = useExecutionStore()

const visible = computed({
  get: () => store.showApprovalModal,
  set: (val) => { if (!val) store.closeApprovalModal() }
})

const pendingApproval = computed(() => store.pendingApproval)
const activeTab = ref('risk')
const submitting = ref(false)

const approvalForm = ref({
  approver: '',
  comment: '',
})

const riskScore = computed(() => pendingApproval.value?.risk_score || 0)
const riskFactors = computed(() => pendingApproval.value?.risk_factors || [])
const recommendations = computed(() => pendingApproval.value?.recommendations || [])
const contractSnapshot = computed(() => pendingApproval.value?.contract_snapshot || '')
const extractedInfo = computed(() => pendingApproval.value?.intermediate_data?.extracted_info)
const financialInfo = computed(() => pendingApproval.value?.intermediate_data?.financial_info)
const approvalDeadline = computed(() => pendingApproval.value?.approval_deadline)

const scoreClass = computed(() => {
  const score = riskScore.value
  if (score >= 80) return 'score-high'
  if (score >= 60) return 'score-medium'
  return 'score-low'
})

function formatDeadline(deadline) {
  if (!deadline) return '-'
  return new Date(deadline).toLocaleString('zh-CN')
}

function formatAmount(amount) {
  if (!amount) return '0'
  return Number(amount).toLocaleString('zh-CN')
}

function getRiskTagType(level) {
  const map = { high: 'danger', medium: 'warning', low: 'success' }
  return map[level] || 'info'
}

function getRiskLabel(level) {
  const map = { high: '高风险', medium: '中风险', low: '低风险' }
  return map[level] || '未知'
}

function getCreditTagType(level) {
  const map = { 'AAA': 'success', 'AA': 'success', 'A': 'success', 'BBB': 'warning', 'BB': 'warning', 'B': 'danger', 'C': 'danger', 'D': 'danger' }
  return map[level] || 'info'
}

async function handleApprove() {
  if (!approvalForm.value.approver.trim()) {
    ElMessage.warning('请输入审批人姓名')
    return
  }
  if (!approvalForm.value.comment.trim()) {
    ElMessage.warning('请输入审批意见')
    return
  }

  submitting.value = true
  try {
    const result = await store.submitApproval('approve', approvalForm.value.approver, approvalForm.value.comment)
    if (result.success) {
      ElMessage.success('审批已提交，流程继续执行')
      approvalForm.value = { approver: '', comment: '' }
      activeTab.value = 'risk'
    } else {
      ElMessage.error(result.message || '审批提交失败')
    }
  } catch (e) {
    ElMessage.error('审批提交失败：' + e.message)
  } finally {
    submitting.value = false
  }
}

async function handleReject() {
  if (!approvalForm.value.approver.trim()) {
    ElMessage.warning('请输入审批人姓名')
    return
  }
  if (!approvalForm.value.comment.trim()) {
    ElMessage.warning('请输入驳回原因')
    return
  }

  submitting.value = true
  try {
    const result = await store.submitApproval('reject', approvalForm.value.approver, approvalForm.value.comment)
    if (result.success) {
      ElMessage.info('已驳回，流程终止')
      approvalForm.value = { approver: '', comment: '' }
      activeTab.value = 'risk'
    } else {
      ElMessage.error(result.message || '审批提交失败')
    }
  } catch (e) {
    ElMessage.error('审批提交失败：' + e.message)
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.approval-dialog :deep(.el-dialog__header) {
  background: linear-gradient(135deg, #f56c6c 0%, #c45656 100%);
  margin-right: 0;
  padding: 20px 24px;
}

.approval-dialog :deep(.el-dialog__title) {
  color: white;
  font-size: 20px;
  font-weight: 600;
}

.approval-dialog :deep(.el-dialog__headerbtn .el-dialog__close) {
  color: white;
}

.approval-container {
  padding: 10px 0;
}

.risk-alert {
  margin-bottom: 16px;
}

.deadline-info {
  display: flex;
  align-items: center;
  padding: 12px 16px;
  background: #fef0f0;
  border-radius: 8px;
  margin-bottom: 16px;
  color: #f56c6c;
  font-weight: 500;
}

.approval-tabs {
  margin-bottom: 20px;
}

.risk-details {
  display: flex;
  gap: 30px;
  padding: 20px 0;
}

.score-circle {
  flex-shrink: 0;
  width: 180px;
  height: 180px;
  border-radius: 50%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border: 8px solid #f56c6c;
  box-shadow: 0 0 30px rgba(245, 108, 108, 0.3);
}

.score-circle .score-value {
  font-size: 56px;
  font-weight: bold;
  line-height: 1;
}

.score-circle .score-value.score-high {
  color: #f56c6c;
}

.score-circle .score-value.score-medium {
  color: #e6a23c;
}

.score-circle .score-value.score-low {
  color: #67c23a;
}

.score-circle .score-label {
  font-size: 14px;
  color: #909399;
  margin-top: 8px;
}

.risk-factors, .recommendations {
  flex: 1;
}

.risk-factors h4, .recommendations h4, .analysis-section h4 {
  font-size: 16px;
  margin-bottom: 12px;
  color: #303133;
}

.risk-factors ul {
  list-style: none;
  padding: 0;
  margin: 0;
}

.risk-factors li {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 8px 0;
  color: #606266;
  border-bottom: 1px dashed #ebeef5;
}

.risk-factors li:last-child {
  border-bottom: none;
}

.risk-factors li .el-icon {
  color: #f56c6c;
  margin-top: 4px;
  flex-shrink: 0;
}

.recommendation-item {
  margin-bottom: 8px;
}

.contract-preview {
  max-height: 400px;
  overflow: auto;
  background: #f5f7fa;
  padding: 20px;
  border-radius: 8px;
}

.contract-text {
  font-family: 'SF Mono', Monaco, 'Courier New', monospace;
  font-size: 13px;
  line-height: 1.8;
  color: #303133;
  white-space: pre-wrap;
  word-break: break-word;
  margin: 0;
}

.analysis-results {
  display: flex;
  flex-direction: column;
  gap: 30px;
}

.analysis-section {
  padding: 20px;
  background: #fafafa;
  border-radius: 8px;
}

.approval-form {
  padding: 20px;
  background: #f5f7fa;
  border-radius: 8px;
  margin-top: 20px;
}

.dialog-footer {
  display: flex;
  gap: 20px;
  justify-content: center;
  padding: 20px 0 0;
}

.dialog-footer .el-button {
  min-width: 150px;
  padding: 12px 40px;
  font-size: 16px;
  font-weight: 600;
}
</style>
