import { defineStore } from 'pinia'

export const useNotificationStore = defineStore('notification', {
  state: () => ({
    toasts: []
  }),

  actions: {
    /**
     * Add a toast notification to the stack
     * @param {string} message - Notification text
     * @param {string} type - 'success' | 'danger' | 'warning' | 'info'
     * @param {number} duration - Time in ms before auto-removal
     */
    addToast(message, type = 'success', duration = 4000) {
      const id = Math.random().toString(36).substring(2, 9)
      this.toasts.push({ id, message, type })

      setTimeout(() => {
        this.removeToast(id)
      }, duration)
    },

    removeToast(id) {
      this.toasts = this.toasts.filter(toast => toast.id !== id)
    }
  }
})
