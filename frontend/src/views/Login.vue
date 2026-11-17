<template>
  <div class="row justify-content-center align-items-center" style="min-vh: 80vh; margin-top: 5vh;">
    <div class="col-md-5">
      <div class="card border-0 shadow-lg p-4 p-md-5 rounded-4">
        <!-- Logo Header -->
        <div class="text-center mb-4">
          <div class="brand-icon-bg bg-success-subtle rounded-circle d-inline-flex align-items-center justify-content-center mb-3">
            <i class="fa-solid fa-mountain-sun text-success fs-2"></i>
          </div>
          <h2 class="fw-bold">Sign In</h2>
          <p class="text-muted">Access the Trekking Management System</p>
        </div>

        <!-- Error Banner -->
        <div v-if="error" class="alert alert-danger d-flex align-items-center rounded-3 border-0 py-3 mb-4" role="alert">
          <i class="fa-solid fa-circle-exclamation me-2 fs-5"></i>
          <div class="small fw-semibold">{{ error }}</div>
        </div>

        <form @submit.prevent="handleLogin" class="needs-validation" novalidate>
          <!-- Email Input -->
          <div class="mb-3">
            <label for="email" class="form-label small fw-semibold text-secondary">Email Address</label>
            <div class="input-group">
              <span class="input-group-text bg-light border-end-0 text-muted"><i class="fa-solid fa-envelope"></i></span>
              <input
                type="email"
                id="email"
                v-model="email"
                class="form-control border-start-0"
                placeholder="name@example.com"
                required
                :class="{'is-invalid': emailTouched && !isEmailValid}"
                @blur="emailTouched = true"
              />
              <div class="invalid-feedback">Please enter a valid email address.</div>
            </div>
          </div>

          <!-- Password Input -->
          <div class="mb-4">
            <label for="password" class="form-label small fw-semibold text-secondary">Password</label>
            <div class="input-group">
              <span class="input-group-text bg-light border-end-0 text-muted"><i class="fa-solid fa-lock"></i></span>
              <input
                :type="showPassword ? 'text' : 'password'"
                id="password"
                v-model="password"
                class="form-control border-start-0 border-end-0"
                placeholder="••••••••"
                required
                :class="{'is-invalid': passwordTouched && !password}"
                @blur="passwordTouched = true"
              />
              <button
                type="button"
                class="input-group-text bg-light border-start-0 text-muted"
                @click="showPassword = !showPassword"
              >
                <i class="fa-solid" :class="showPassword ? 'fa-eye-slash' : 'fa-eye'"></i>
              </button>
              <div class="invalid-feedback">Please enter your password.</div>
            </div>
          </div>

          <!-- Submit Button -->
          <button
            type="submit"
            class="btn btn-success w-100 py-2 rounded-3 fw-bold mb-3 d-flex align-items-center justify-content-center"
            :disabled="loading"
          >
            <span v-if="loading" class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>
            <span v-if="loading">Signing In...</span>
            <span v-else><i class="fa-solid fa-right-to-bracket me-2"></i>Sign In</span>
          </button>
        </form>

        <div class="text-center mt-3">
          <p class="text-muted small mb-0">
            New here?
            <router-link to="/register" class="fw-bold text-decoration-none text-success">Register as Trekker</router-link>
          </p>
          <p class="text-muted very-small mt-2 mb-0">
            Admin &amp; Staff accounts are created by the system / Admin only.
          </p>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed } from 'vue'
import { useAuthStore } from '../stores/auth'
import { useNotificationStore } from '../stores/notification'
import { useRouter } from 'vue-router'

export default {
  name: 'LoginView',
  setup() {
    const authStore = useAuthStore()
    const notificationStore = useNotificationStore()
    const router = useRouter()

    const email = ref('')
    const password = ref('')
    const showPassword = ref(false)

    const emailTouched = ref(false)
    const passwordTouched = ref(false)
    const error = ref(null)
    const loading = ref(false)

    const isEmailValid = computed(() => {
      const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
      return re.test(email.value)
    })

    const handleLogin = async () => {
      emailTouched.value = true
      passwordTouched.value = true
      error.value = null

      if (!isEmailValid.value || !password.value) {
        return
      }

      loading.value = true
      try {
        const user = await authStore.login(email.value, password.value)
        notificationStore.addToast('Successfully signed in!', 'success')

        // Redirect based on role
        if (user.roles.includes('admin')) {
          router.push('/admin')
        } else if (user.roles.includes('staff')) {
          router.push('/staff')
        } else if (user.roles.includes('user')) {
          router.push('/user')
        } else {
          router.push('/')
        }
      } catch (err) {
        error.value = err.response?.data?.message || 'Login failed. Verify credentials.'
      } finally {
        loading.value = false
      }
    }

    return {
      email,
      password,
      showPassword,
      emailTouched,
      passwordTouched,
      isEmailValid,
      error,
      loading,
      handleLogin
    }
  }
}
</script>

<style scoped>
.brand-icon-bg {
  width: 64px;
  height: 64px;
}
.very-small {
  font-size: 0.75rem;
}
</style>
