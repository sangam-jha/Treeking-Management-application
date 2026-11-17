<template>
  <div class="row justify-content-center align-items-center" style="min-vh: 80vh; margin-top: 5vh;">
    <div class="col-md-5">
      <div class="card border-0 shadow-lg p-4 p-md-5 rounded-4">
        <!-- Header -->
        <div class="text-center mb-4">
          <div class="brand-icon-bg bg-success-subtle rounded-circle d-inline-flex align-items-center justify-content-center mb-3">
            <i class="fa-solid fa-user-plus text-success fs-2"></i>
          </div>
          <h2 class="fw-bold">Create Trekker Account</h2>
          <p class="text-muted">Register to discover and book amazing treks</p>
        </div>

        <!-- Error Banner -->
        <div v-if="error" class="alert alert-danger d-flex align-items-center rounded-3 border-0 py-3 mb-4" role="alert">
          <i class="fa-solid fa-circle-exclamation me-2 fs-5"></i>
          <div class="small fw-semibold">{{ error }}</div>
        </div>

        <form @submit.prevent="handleRegister" novalidate>
          <!-- Full Name -->
          <div class="mb-3">
            <label for="name" class="form-label small fw-semibold text-secondary">Full Name</label>
            <div class="input-group">
              <span class="input-group-text bg-light border-end-0 text-muted"><i class="fa-solid fa-user"></i></span>
              <input
                type="text"
                id="name"
                v-model="name"
                class="form-control border-start-0"
                placeholder="Your full name"
                minlength="2"
                required
                :class="{'is-invalid': nameTouched && !isNameValid}"
                @blur="nameTouched = true"
              />
              <div class="invalid-feedback">Name must be at least 2 characters.</div>
            </div>
          </div>

          <!-- Email -->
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

          <!-- Phone -->
          <div class="mb-3">
            <label for="phone" class="form-label small fw-semibold text-secondary">Phone (optional)</label>
            <div class="input-group">
              <span class="input-group-text bg-light border-end-0 text-muted"><i class="fa-solid fa-phone"></i></span>
              <input
                type="tel"
                id="phone"
                v-model="phone"
                class="form-control border-start-0"
                placeholder="10-digit mobile number"
                pattern="[0-9]{10}"
              />
              <div class="invalid-feedback">Enter a 10-digit phone number (or leave blank).</div>
            </div>
          </div>

          <!-- Password + Confirm -->
          <div class="row">
            <div class="col-md-6 mb-4">
              <label for="password" class="form-label small fw-semibold text-secondary">Password</label>
              <div class="input-group">
                <span class="input-group-text bg-light border-end-0 text-muted"><i class="fa-solid fa-lock"></i></span>
                <input
                  :type="showPassword ? 'text' : 'password'"
                  id="password"
                  v-model="password"
                  class="form-control border-start-0"
                  placeholder="Min 6 characters"
                  minlength="6"
                  required
                  :class="{'is-invalid': passwordTouched && !isPasswordValid}"
                  @blur="passwordTouched = true"
                />
                <button type="button" class="input-group-text bg-light border-start-0 text-muted" @click="showPassword = !showPassword">
                  <i class="fa-solid" :class="showPassword ? 'fa-eye-slash' : 'fa-eye'"></i>
                </button>
                <div class="invalid-feedback">Password must be at least 6 characters.</div>
              </div>
            </div>
            <div class="col-md-6 mb-4">
              <label for="confirm" class="form-label small fw-semibold text-secondary">Confirm Password</label>
              <div class="input-group">
                <span class="input-group-text bg-light border-end-0 text-muted"><i class="fa-solid fa-lock"></i></span>
                <input
                  :type="showPassword ? 'text' : 'password'"
                  id="confirm"
                  v-model="confirmPassword"
                  class="form-control border-start-0"
                  placeholder="Repeat password"
                  required
                  :class="{'is-invalid': confirmTouched && !isConfirmValid}"
                  @blur="confirmTouched = true"
                />
                <div class="invalid-feedback">Passwords do not match.</div>
              </div>
            </div>
          </div>

          <!-- Submit -->
          <button
            type="submit"
            class="btn btn-success w-100 py-2 rounded-3 fw-bold mb-3 d-flex align-items-center justify-content-center"
            :disabled="loading"
          >
            <span v-if="loading" class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>
            <span v-if="loading">Creating Account...</span>
            <span v-else><i class="fa-solid fa-user-plus me-2"></i>Register</span>
          </button>
        </form>

        <div class="text-center mt-3">
          <p class="text-muted small mb-0">
            Already have an account?
            <router-link to="/login" class="fw-bold text-decoration-none text-success">Sign In Here</router-link>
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
  name: 'RegisterView',
  setup() {
    const authStore = useAuthStore()
    const notificationStore = useNotificationStore()
    const router = useRouter()

    const name = ref('')
    const email = ref('')
    const phone = ref('')
    const password = ref('')
    const confirmPassword = ref('')
    const showPassword = ref(false)

    const nameTouched = ref(false)
    const emailTouched = ref(false)
    const passwordTouched = ref(false)
    const confirmTouched = ref(false)
    const error = ref(null)
    const loading = ref(false)

    const isNameValid = computed(() => name.value.trim().length >= 2)
    const isEmailValid = computed(() => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value))
    const isPasswordValid = computed(() => password.value.length >= 6)
    const isConfirmValid = computed(() => confirmPassword.value === password.value && confirmPassword.value.length > 0)

    const handleRegister = async () => {
      nameTouched.value = true
      emailTouched.value = true
      passwordTouched.value = true
      confirmTouched.value = true
      error.value = null

      if (!isNameValid.value || !isEmailValid.value || !isPasswordValid.value || !isConfirmValid.value) {
        return
      }

      loading.value = true
      try {
        await authStore.register({
          name: name.value.trim(),
          email: email.value.trim(),
          phone: phone.value.trim(),
          password: password.value
        })
        notificationStore.addToast('Registered successfully! Please login.', 'success')
        router.push('/login')
      } catch (err) {
        error.value = err.response?.data?.message || 'Registration failed.'
      } finally {
        loading.value = false
      }
    }

    return {
      name, email, phone, password, confirmPassword, showPassword,
      nameTouched, emailTouched, passwordTouched, confirmTouched,
      isNameValid, isEmailValid, isPasswordValid, isConfirmValid,
      error, loading, handleRegister
    }
  }
}
</script>

<style scoped>
.brand-icon-bg {
  width: 64px;
  height: 64px;
}
</style>
