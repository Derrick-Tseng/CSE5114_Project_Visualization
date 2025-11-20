<script setup lang="ts">
import { onMounted, ref } from 'vue'

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'
const message = ref('Loading backend message...')
const errorText = ref('')

const fetchMessage = async () => {
  errorText.value = ''
  try {
    const response = await fetch(`${apiBaseUrl}/api/message`)
    if (!response.ok) {
      throw new Error(`API returned ${response.status}`)
    }
    const payload: { message: string } = await response.json()
    message.value = payload.message
  } catch (error) {
    errorText.value = error instanceof Error ? error.message : 'Unknown error'
  }
}

onMounted(fetchMessage)
</script>

<template>
  <main class="home">
    <h1>CSE5114 Visualization</h1>
    <p class="subtitle">Starter stack: Vue + FastAPI</p>

    <section class="card">
      <p class="label">Backend says:</p>
      <p class="message" data-testid="api-message">{{ message }}</p>
      <p v-if="errorText" class="error">Failed to reach backend: {{ errorText }}</p>
      <button type="button" class="refresh" @click="fetchMessage">Refresh message</button>
    </section>
  </main>
</template>

<style scoped>
.home {
  padding: 2rem;
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.subtitle {
  color: #4b5563;
}

.card {
  border: 1px solid #e5e7eb;
  border-radius: 0.75rem;
  padding: 1.5rem;
  background-color: #fff;
  max-width: 28rem;
}

.label {
  font-weight: 600;
  margin-bottom: 0.5rem;
}

.message {
  font-size: 1.1rem;
  margin-bottom: 0.75rem;
}

.error {
  color: #dc2626;
  margin-bottom: 0.75rem;
}

.refresh {
  border: none;
  background-color: #2563eb;
  color: #fff;
  padding: 0.5rem 1rem;
  border-radius: 0.5rem;
  cursor: pointer;
}

.refresh:hover {
  background-color: #1d4ed8;
}
</style>
