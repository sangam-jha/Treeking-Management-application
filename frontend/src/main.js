import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import axios from 'axios'

// Configure Axios Defaults
axios.defaults.baseURL = window.location.origin

// Request Interceptor to automatically add Flask-Security Authentication Token
axios.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('auth_token')
    if (token) {
      config.headers['Authentication-Token'] = token
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// Response Interceptor to handle authentication failures
axios.interceptors.response.use(
  (response) => response,
  (error) => {
    // 401 = token invalid/expired -> clear session and go to login.
    // 403 is a permission denial (e.g. business rule) - the user stays logged in.
    if (error.response && error.response.status === 401) {
      if (window.location.pathname !== '/login') {
        localStorage.removeItem('auth_token')
        localStorage.removeItem('user')
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  }
)

const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
app.use(router)

app.mount('#app')
