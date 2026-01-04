<script setup>
import { RouterView } from 'vue-router'
import { ref, onMounted } from 'vue'

const backendStatus = ref('Waiting for response...')
const isBackendReady = ref(false)

const checkHealth = async () => {
  try {
    const response = await fetch('http://127.0.0.1:8000/api/health');
    const data = await response.json();
    backendStatus.value = `✅ ${data.message}`;
    isBackendReady.value = true;
  } catch (error) {
    backendStatus.value = `❌ Backend Error: ${error.message}`;
    isBackendReady.value = false;
  }
}

onMounted(() => {
  checkHealth();
})
</script>

<template>
  <div class="app-layout">
    <!-- Optional: Global Status Bar or Sidebar -->
    <div class="status-bar" :class="{ error: !isBackendReady }">
      <span>{{ backendStatus }}</span>
      <button v-if="!isBackendReady" @click="checkHealth" class="retry-btn">Retry</button>
    </div>

    <!-- Main Content Area -->
    <main class="main-content">
      <RouterView />
    </main>
  </div>
</template>

<style>
/* Global Reset for App.vue */
html, body, #app {
  height: 100%;
  margin: 0;
  padding: 0;
  background-color: #1e1e1e;
  color: #e0e0e0;
  font-family: 'Inter', sans-serif;
}
</style>

<style scoped>
.app-layout {
  display: flex;
  flex-direction: column;
  height: 100vh;
  width: 100vw;
  overflow: hidden;
}

.status-bar {
  background-color: #2d2d2d;
  padding: 4px 12px;
  font-size: 12px;
  border-bottom: 1px solid #444;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-shrink: 0; /* 강제로 높이 유지 */
}

.status-bar.error {
  background-color: #5a1e1e;
  color: #ffaaaa;
}

.retry-btn {
  background: transparent;
  border: 1px solid currentColor;
  color: inherit;
  font-size: 10px;
  cursor: pointer;
  padding: 2px 6px;
}

.main-content {
  flex: 1;
  overflow: hidden; /* 내부 스크롤은 자식에게 위임 */
  position: relative;
}
</style>
