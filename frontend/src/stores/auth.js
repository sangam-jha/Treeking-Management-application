import { defineStore } from 'pinia'
import axios from 'axios'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('auth_token') || null,
    user: JSON.parse(localStorage.getItem('user')) || null,
    loading: false,
    error: null
  }),

  getters: {
    isAuthenticated: (state) => !!state.token,
    isAdmin: (state) => state.user?.roles?.includes('admin') || false,
    isStaff: (state) => state.user?.roles?.includes('staff') || false,
    isUser: (state) => state.user?.roles?.includes('user') || false,
    currentUser: (state) => state.user
  },

  actions: {
    async login(email, password) {
      this.loading = true
      this.error = null
      try {
        const response = await axios.post('/api/v1/auth/login', { email, password })
        const { auth_token } = response.data

        this.token = auth_token
        this.user = response.data

        localStorage.setItem('auth_token', auth_token)
        localStorage.setItem('user', JSON.stringify(this.user))

        return this.user
      } catch (err) {
        this.error = err.response?.data?.message || 'Login failed. Please check your credentials.'
        throw err
      } finally {
        this.loading = false
      }
    },

    async register(userData) {
      this.loading = true
      this.error = null
      try {
        const response = await axios.post('/api/v1/auth/register', userData)
        return response.data
      } catch (err) {
        this.error = err.response?.data?.message || 'Registration failed.'
        throw err
      } finally {
        this.loading = false
      }
    },

    async logout() {
      try {
        await axios.post('/api/v1/auth/logout')
      } catch (e) {
        console.warn("Logout request failed:", e)
      } finally {
        this.token = null
        this.user = null
        localStorage.removeItem('auth_token')
        localStorage.removeItem('user')
      }
    },

    init() {
      // Rehydrate state from localStorage
      const token = localStorage.getItem('auth_token')
      const user = localStorage.getItem('user')
      if (token && user) {
        this.token = token
        this.user = JSON.parse(user)
      }
    }
  }
})
