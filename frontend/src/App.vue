<template>
  <div class="app-container d-flex flex-column min-vh-100">
    <CustomNavbar />

    <main class="flex-grow-1 py-4">
      <div class="container">
        <!-- Router transitions -->
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </div>
    </main>

    <footer class="footer mt-auto py-3 bg-light border-top">
      <div class="container text-center text-muted small">
        &copy; {{ currentYear }} Trekking Management Application. All rights reserved.
      </div>
    </footer>

    <Toast />
  </div>
</template>

<script>
import CustomNavbar from './components/CustomNavbar.vue'
import Toast from './components/Toast.vue'
import { onMounted } from 'vue'
import { useAuthStore } from './stores/auth'

export default {
  name: 'App',
  components: {
    CustomNavbar,
    Toast
  },
  setup() {
    const authStore = useAuthStore()
    const currentYear = new Date().getFullYear()

    onMounted(() => {
      authStore.init()
    })

    return {
      currentYear
    }
  }
}
</script>

<style>
/* Global Styles */
:root {
  --primary-color: #16a34a;   /* nature green */
  --success-color: #10b981;
  --warning-color: #f59e0b;
  --danger-color: #ef4444;
}

body {
  background-color: #f8fafc !important;
  color: #1e293b !important;
  font-family: 'Inter', sans-serif !important;
}

/* Card custom designs */
.card {
  border-radius: 12px !important;
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03) !important;
}

/* Form controls */
.form-control, .form-select {
  border-radius: 8px !important;
  padding: 0.6rem 1rem !important;
  border: 1px solid #cbd5e1 !important;
}
.form-control:focus, .form-select:focus {
  border-color: #16a34a !important;
  box-shadow: 0 0 0 3px rgba(22, 163, 74, 0.15) !important;
}

/* Slide/Fade Transitions */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

/* Button style extensions */
.btn {
  border-radius: 8px !important;
  font-weight: 500 !important;
  transition: all 0.2s ease !important;
}
.btn-success {
  background-color: #16a34a !important;
  border-color: #16a34a !important;
}
.btn-success:hover {
  background-color: #15803d !important;
  border-color: #15803d !important;
  transform: translateY(-1px);
}
</style>
