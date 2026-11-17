<template>
  <nav class="navbar navbar-expand-lg navbar-dark bg-dark border-bottom border-secondary shadow-sm py-2">
    <div class="container">
      <router-link class="navbar-brand d-flex align-items-center fw-bold text-gradient" to="/">
        <i class="fa-solid fa-mountain-sun me-2 text-success fs-3"></i>
        <span>Trek<span class="text-success">Mate</span></span>
      </router-link>

      <button
        class="navbar-toggler"
        type="button"
        data-bs-toggle="collapse"
        data-bs-target="#navbarNav"
        aria-controls="navbarNav"
        aria-expanded="false"
        aria-label="Toggle navigation"
      >
        <span class="navbar-toggler-icon"></span>
      </button>

      <div class="collapse navbar-collapse" id="navbarNav">
        <!-- Center-left role badge -->
        <ul class="navbar-nav me-auto" v-if="auth.isAuthenticated">
          <li class="nav-item">
            <span class="badge bg-secondary px-3 py-2 text-uppercase fs-7 font-monospace">
              <i class="fa-solid fa-user-shield me-1"></i>
              {{ roleLabel }}
            </span>
          </li>
        </ul>

        <!-- Right-side actions -->
        <ul class="navbar-nav ms-auto align-items-center gap-2">
          <!-- Auth links -->
          <template v-if="!auth.isAuthenticated">
            <li class="nav-item">
              <router-link class="nav-link text-white-50" to="/login">
                <i class="fa-solid fa-right-to-bracket me-1"></i>Login
              </router-link>
            </li>
            <li class="nav-item">
              <router-link class="btn btn-success px-3 rounded-pill" to="/register">
                <i class="fa-solid fa-user-plus me-1"></i>Register
              </router-link>
            </li>
          </template>

          <template v-else>
            <!-- Notifications Dropdown -->
            <li class="nav-item dropdown me-2">
              <a
                class="nav-link position-relative dropdown-toggle no-caret"
                href="#"
                id="notificationsDropdown"
                role="button"
                data-bs-toggle="dropdown"
                aria-expanded="false"
                @click="loadNotifications"
              >
                <i class="fa-solid fa-bell text-light fs-5"></i>
                <span
                  v-if="unreadCount > 0"
                  class="position-absolute top-0 start-100 translate-middle badge rounded-pill bg-danger border border-light"
                  style="font-size: 0.65rem;"
                >
                  {{ unreadCount }}
                </span>
              </a>

              <ul class="dropdown-menu dropdown-menu-end shadow border-0 mt-2 py-0" aria-labelledby="notificationsDropdown" style="width: 320px; max-height: 400px; overflow-y: auto;">
                <li class="p-3 border-bottom d-flex justify-content-between align-items-center bg-light">
                  <h6 class="mb-0 fw-bold">Notifications</h6>
                  <span class="badge bg-success rounded-pill">{{ unreadCount }} New</span>
                </li>

                <li v-if="notifications.length === 0" class="p-4 text-center text-muted">
                  <i class="fa-solid fa-envelope-open d-block fs-3 mb-2 text-black-50"></i>
                  No notifications yet.
                </li>

                <template v-else>
                  <li v-for="notif in notifications" :key="notif.id" class="border-bottom p-3" :class="{'bg-unread': !notif.is_read}">
                    <div class="d-flex justify-content-between align-items-start gap-2">
                      <p class="mb-1 small text-dark" style="white-space: normal; word-break: break-word;" v-html="formatMessage(notif.message)">
                      </p>
                      <button
                        v-if="!notif.is_read"
                        class="btn btn-sm btn-link text-success p-0 flex-shrink-0"
                        title="Mark as read"
                        @click="markAsRead(notif.id)"
                      >
                        <i class="fa-solid fa-check-double"></i>
                      </button>
                    </div>
                    <small class="text-muted d-block mt-1 font-monospace" style="font-size: 0.75rem;">
                      <i class="fa-regular fa-clock me-1"></i>{{ notif.created_at }}
                    </small>
                  </li>
                </template>
              </ul>
            </li>

            <!-- User Name + Email (Label) -->
            <li class="nav-item me-2 d-none d-md-block">
              <span class="text-white-50 font-monospace small">
                <i class="fa-solid fa-circle-user me-1 text-light"></i>
                {{ auth.user?.name }} ({{ auth.user?.email }})
              </span>
            </li>

            <!-- Logout Button -->
            <li class="nav-item">
              <button class="btn btn-outline-danger px-3 rounded-pill btn-sm" @click="handleLogout">
                <i class="fa-solid fa-right-from-bracket me-1"></i>Logout
              </button>
            </li>
          </template>
        </ul>
      </div>
    </div>
  </nav>
</template>

<script>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useAuthStore } from '../stores/auth'
import { useNotificationStore } from '../stores/notification'
import { useRouter } from 'vue-router'
import axios from 'axios'

export default {
  name: 'CustomNavbar',
  setup() {
    const auth = useAuthStore()
    const notificationStore = useNotificationStore()
    const router = useRouter()

    const notifications = ref([])
    let intervalId = null

    const roleLabel = computed(() => {
      if (auth.isAdmin) return 'Admin'
      if (auth.isStaff) return 'Trek Staff'
      if (auth.isUser) return 'Trekker'
      return 'Guest'
    })

    const unreadCount = computed(() => {
      return notifications.value.filter(n => !n.is_read).length
    })

    const loadNotifications = async () => {
      if (!auth.isAuthenticated) return
      try {
        const response = await axios.get('/api/v1/notifications')
        notifications.value = response.data
      } catch (err) {
        console.error('Failed to load notifications:', err)
      }
    }

    const markAsRead = async (id) => {
      try {
        await axios.put(`/api/v1/notifications/${id}/read`)
        // Update local status
        const notif = notifications.value.find(n => n.id === id)
        if (notif) notif.is_read = true
        notificationStore.addToast('Notification marked as read', 'success')
      } catch (err) {
        console.error('Failed to mark notification as read:', err)
      }
    }

    // Converts a "/static/exports/<file>.csv" or "/static/reports/<file>.html"
    // path embedded in a notification message into a real clickable link.
    const formatMessage = (msg) => {
      if (!msg) return ''
      const exportRegex = /(\/static\/exports\/[a-zA-Z0-9_\-.]+)/g
      const reportRegex = /(\/static\/reports\/[a-zA-Z0-9_\-.]+)/g
      let formatted = msg.replace(
        exportRegex,
        '<a href="$1" target="_blank" class="fw-bold text-decoration-none text-success"><i class="fa-solid fa-file-arrow-down me-1"></i>Download CSV</a>'
      )
      formatted = formatted.replace(
        reportRegex,
        '<a href="$1" target="_blank" class="fw-bold text-decoration-none text-success"><i class="fa-solid fa-chart-simple me-1"></i>View Report</a>'
      )
      return formatted
    }

    const handleLogout = async () => {
      if (confirm('Are you sure you want to log out?')) {
        await auth.logout()
        notificationStore.addToast('Logged out successfully', 'info')
        router.push('/login')
      }
    }

    onMounted(() => {
      if (auth.isAuthenticated) {
        loadNotifications()
        // Poll notifications every 30 seconds
        intervalId = setInterval(loadNotifications, 30000)
      }
    })

    onUnmounted(() => {
      if (intervalId) clearInterval(intervalId)
    })

    return {
      auth,
      roleLabel,
      notifications,
      unreadCount,
      loadNotifications,
      markAsRead,
      handleLogout,
      formatMessage
    }
  }
}
</script>

<style scoped>
.no-caret::after {
  display: none !important;
}
.bg-unread {
  background-color: #f1f5f9;
}
.font-monospace {
  font-family: SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace !important;
}
.fs-7 {
  font-size: 0.8rem;
}
.bg-dark {
  background-color: #0f172a !important;
}
.text-gradient {
  background: linear-gradient(45deg, #ffffff, #94a3b8);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}
</style>
