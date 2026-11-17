<template>
  <div class="toast-container position-fixed top-0 end-0 p-3" style="z-index: 1080;">
    <div
      v-for="toast in notificationStore.toasts"
      :key="toast.id"
      class="toast show align-items-center border-0 shadow-lg mb-2"
      :class="'bg-' + toast.type + ' text-white'"
      role="alert"
      aria-live="assertive"
      aria-atomic="true"
    >
      <div class="d-flex">
        <div class="toast-body d-flex align-items-center">
          <i class="fa-solid me-2" :class="getIcon(toast.type)"></i>
          <span>{{ toast.message }}</span>
        </div>
        <button
          type="button"
          class="btn-close btn-close-white me-2 m-auto"
          aria-label="Close"
          @click="notificationStore.removeToast(toast.id)"
        ></button>
      </div>
    </div>
  </div>
</template>

<script>
import { useNotificationStore } from '../stores/notification'

export default {
  name: 'ToastNotification',
  setup() {
    const notificationStore = useNotificationStore()

    const getIcon = (type) => {
      switch (type) {
        case 'success': return 'fa-circle-check'
        case 'danger': return 'fa-circle-exclamation'
        case 'warning': return 'fa-triangle-exclamation'
        case 'info': return 'fa-circle-info'
        default: return 'fa-bell'
      }
    }

    return {
      notificationStore,
      getIcon
    }
  }
}
</script>

<style scoped>
.toast {
  min-width: 280px;
  max-width: 380px;
  border-radius: 8px;
  transition: all 0.3s ease-in-out;
}
.toast-container {
  animation: slideIn 0.3s ease;
}

@keyframes slideIn {
  from {
    transform: translateY(-20px);
    opacity: 0;
  }
  to {
    transform: translateY(0);
    opacity: 1;
  }
}
</style>
