import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useExecutionStore = defineStore('execution', () => {
  const currentChain = ref(null)
  const chainHistory = ref([])
  const isExecuting = ref(false)
  const connectionStatus = ref('disconnected')
  const pendingApproval = ref(null)
  const showApprovalModal = ref(false)

  const currentSteps = computed(() => {
    if (!currentChain.value) return []
    return currentChain.value.steps || []
  })

  const totalTokenUsage = computed(() => {
    if (!currentChain.value) return { input: 0, output: 0, total: 0 }
    return currentChain.value.total_token_usage || { input: 0, output: 0, total: 0 }
  })

  const isWaitingApproval = computed(() => {
    return currentChain.value?.status === 'waiting_approval' && pendingApproval.value !== null
  })

  function setChain(chain) {
    currentChain.value = chain
  }

  function updateChain(chainData) {
    if (!chainData || typeof chainData !== 'object') {
      console.warn('[Store] Invalid chain data received:', chainData)
      return
    }
    try {
      currentChain.value = JSON.parse(JSON.stringify(chainData))
    } catch (e) {
      console.error('[Store] Failed to clone chain data:', e)
      currentChain.value = chainData
    }
  }

  function addToHistory(chain) {
    if (!chain || !chain.chain_id) {
      console.warn('[Store] Invalid chain for history:', chain)
      return
    }
    try {
      const chainCopy = JSON.parse(JSON.stringify(chain))
      const exists = chainHistory.value.find(c => c.chain_id === chain.chain_id)
      if (!exists) {
        chainHistory.value.unshift(chainCopy)
      } else {
        const index = chainHistory.value.findIndex(c => c.chain_id === chain.chain_id)
        chainHistory.value[index] = chainCopy
      }
    } catch (e) {
      console.error('[Store] Failed to process history entry:', e)
    }
  }

  function setExecuting(status) {
    isExecuting.value = status
  }

  function setConnectionStatus(status) {
    connectionStatus.value = status
  }

  function clearCurrent() {
    currentChain.value = null
    pendingApproval.value = null
    showApprovalModal.value = false
  }

  function loadChainFromHistory(chainId) {
    const chain = chainHistory.value.find(c => c.chain_id === chainId)
    if (chain) {
      currentChain.value = chain
    }
    return chain
  }

  function triggerApprovalRequired(approvalData) {
    pendingApproval.value = JSON.parse(JSON.stringify(approvalData))
    showApprovalModal.value = true
    isExecuting.value = true
  }

  function closeApprovalModal() {
    showApprovalModal.value = false
  }

  function clearPendingApproval() {
    pendingApproval.value = null
    showApprovalModal.value = false
  }

  async function submitApproval(decision, approver, comment) {
    if (!pendingApproval.value || !currentChain.value) {
      throw new Error('没有待审批的任务')
    }

    const chainId = currentChain.value.chain_id
    const response = await fetch('http://localhost:8000/api/approvals', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        chain_id: chainId,
        decision,
        approver,
        comment,
      }),
    })

    const result = await response.json()
    
    if (result.success) {
      clearPendingApproval()
    }
    
    return result
  }

  return {
    currentChain,
    chainHistory,
    isExecuting,
    connectionStatus,
    pendingApproval,
    showApprovalModal,
    isWaitingApproval,
    currentSteps,
    totalTokenUsage,
    setChain,
    updateChain,
    addToHistory,
    setExecuting,
    setConnectionStatus,
    clearCurrent,
    loadChainFromHistory,
    triggerApprovalRequired,
    closeApprovalModal,
    clearPendingApproval,
    submitApproval,
  }
})
