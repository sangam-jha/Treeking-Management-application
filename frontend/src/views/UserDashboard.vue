<template>
  <div>
    <!-- Page Heading -->
    <div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-2">
      <div>
        <h3 class="fw-bold mb-1"><i class="fa-solid fa-person-hiking text-success me-2"></i>Trekker Dashboard</h3>
        <p class="text-muted mb-0">Welcome {{ profile.name || 'Trekker' }}! Discover and book your next adventure.</p>
      </div>
      <button class="btn btn-outline-success btn-sm" @click="exportHistory">
        <i class="fa-solid fa-file-csv me-1"></i>Export My History (CSV)
      </button>
    </div>

    <!-- Summary -->
    <div class="row g-3 mb-4">
      <div class="col-6 col-md-3">
        <StatsCard title="Available Treks" :value="treks.length" icon-class="fa-mountain-sun" />
      </div>
      <div class="col-6 col-md-3">
        <StatsCard title="My Bookings" :value="bookings.length" icon-class="fa-ticket" bg-class="bg-primary-subtle" text-class="text-primary" progress-bg-class="bg-primary" />
      </div>
      <div class="col-6 col-md-3">
        <StatsCard title="Upcoming" :value="upcomingCount" icon-class="fa-hourglass-half" bg-class="bg-warning-subtle" text-class="text-warning" progress-bg-class="bg-warning" />
      </div>
      <div class="col-6 col-md-3">
        <StatsCard title="Completed Treks" :value="completedCount" icon-class="fa-flag-checkered" bg-class="bg-danger-subtle" text-class="text-danger" progress-bg-class="bg-danger" />
      </div>
    </div>

    <!-- Tabs -->
    <ul class="nav nav-tabs mb-3" role="tablist">
      <li class="nav-item" role="presentation">
        <button class="nav-link" :class="{active: activeTab === 'browse'}" @click="activeTab = 'browse'" type="button">
          <i class="fa-solid fa-compass me-1"></i>Browse Treks
        </button>
      </li>
      <li class="nav-item" role="presentation">
        <button class="nav-link" :class="{active: activeTab === 'bookings'}" @click="loadBookings" type="button">
          <i class="fa-solid fa-ticket me-1"></i>My Bookings
        </button>
      </li>
      <li class="nav-item" role="presentation">
        <button class="nav-link" :class="{active: activeTab === 'profile'}" @click="activeTab = 'profile'" type="button">
          <i class="fa-solid fa-user-pen me-1"></i>My Profile
        </button>
      </li>
    </ul>

    <!-- ============ BROWSE TREKS TAB ============ -->
    <div v-if="activeTab === 'browse'">
      <!-- Search & Filter bar -->
      <div class="card border-0 shadow-sm rounded-4 p-3 mb-3">
        <div class="row g-2 align-items-end">
          <div class="col-md-4">
            <label class="form-label small fw-semibold text-secondary mb-1">Search by location</label>
            <div class="input-group">
              <span class="input-group-text bg-light"><i class="fa-solid fa-magnifying-glass"></i></span>
              <input type="text" class="form-control" placeholder="e.g. Nepal, Uttarakhand..." v-model="filters.location" />
            </div>
          </div>
          <div class="col-md-3">
            <label class="form-label small fw-semibold text-secondary mb-1">Difficulty</label>
            <select class="form-select" v-model="filters.difficulty">
              <option value="">All difficulties</option>
              <option>Easy</option>
              <option>Moderate</option>
              <option>Hard</option>
            </select>
          </div>
          <div class="col-md-3">
            <label class="form-label small fw-semibold text-secondary mb-1">Max duration (days)</label>
            <input type="number" class="form-control" min="1" placeholder="e.g. 7" v-model="filters.max_duration" />
          </div>
          <div class="col-md-2">
            <button class="btn btn-success w-100" @click="loadTreks">
              <i class="fa-solid fa-filter me-1"></i>Filter
            </button>
          </div>
        </div>
      </div>

      <!-- Trek cards -->
      <div v-if="filteredTreks.length === 0" class="card border-0 shadow-sm rounded-4 p-5 text-center text-muted">
        <i class="fa-solid fa-mountain fa-3x mb-3 text-black-50"></i>
        <h5>No treks match your search</h5>
        <p class="mb-0">Try changing the filters, or check back later for new treks.</p>
      </div>

      <div class="row g-3">
        <div class="col-md-6 col-xl-4" v-for="trek in filteredTreks" :key="trek.id">
          <div class="card border-0 shadow-sm rounded-4 h-100">
            <div class="card-body p-4 d-flex flex-column">
              <div class="d-flex justify-content-between align-items-start mb-2">
                <h5 class="fw-bold mb-0">{{ trek.name }}</h5>
                <span class="badge" :class="trek.status === 'Open' ? 'bg-success' : 'bg-primary'">{{ trek.status }}</span>
              </div>
              <p class="text-muted small mb-2">
                <i class="fa-solid fa-location-dot me-1"></i>{{ trek.location }}
                <span class="mx-1">|</span>
                <i class="fa-solid fa-clock me-1"></i>{{ trek.duration_days }} day(s)
              </p>
              <p class="small mb-2">
                <span class="badge" :class="difficultyBadge(trek.difficulty)">{{ trek.difficulty }}</span>
                <span class="ms-2 text-muted"><i class="fa-regular fa-calendar me-1"></i>{{ trek.start_date }} → {{ trek.end_date }}</span>
              </p>
              <p v-if="trek.description" class="small text-muted mb-3 flex-grow-1">{{ trek.description }}</p>

              <div class="d-flex justify-content-between align-items-center mt-auto">
                <span class="small" :class="trek.available_slots > 0 ? 'text-success fw-bold' : 'text-danger fw-bold'">
                  <i class="fa-solid fa-chair me-1"></i>{{ trek.available_slots }} slot(s) left
                </span>
                <button
                  class="btn btn-sm btn-success"
                  :disabled="trek.status !== 'Open' || trek.available_slots <= 0 || isBooked(trek.id)"
                  @click="bookTrek(trek)"
                  :title="trek.status !== 'Open' ? 'Bookings allowed only when trek is Open' : (isBooked(trek.id) ? 'Already booked' : 'Book this trek')"
                >
                  <i v-if="isBooked(trek.id)" class="fa-solid fa-check me-1"></i>
                  {{ isBooked(trek.id) ? 'Booked' : 'Book Now' }}
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ============ MY BOOKINGS TAB ============ -->
    <div v-if="activeTab === 'bookings'" class="card border-0 shadow-sm rounded-4 p-3 p-md-4">
      <h5 class="fw-bold mb-3"><i class="fa-solid fa-clock-rotate-left text-success me-2"></i>My Booking Status &amp; Trekking History</h5>

      <div class="table-responsive">
        <table class="table table-hover align-middle">
          <thead class="table-light">
            <tr>
              <th>Trek</th><th>Location</th><th>Booked On</th><th>Trek Dates</th><th>Trek Status</th><th>Booking Status</th><th>Payment</th><th class="text-end">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="bookings.length === 0"><td colspan="8" class="text-center text-muted py-4">No bookings yet. Browse treks to make your first booking!</td></tr>
            <tr v-for="booking in bookings" :key="booking.id">
              <td class="fw-semibold">{{ booking.trek_name }}</td>
              <td>{{ booking.location }}</td>
              <td class="small">{{ booking.booking_date }}</td>
              <td class="small">{{ booking.start_date }} <i class="fa-solid fa-arrow-right-long mx-1 text-muted"></i> {{ booking.end_date }}</td>
              <td><span class="badge bg-light text-dark border">{{ booking.trek_status }}</span></td>
              <td><span class="badge" :class="bookingBadge(booking.status)">{{ booking.status }}</span></td>
              <td><span class="badge" :class="booking.payment_status === 'Paid' ? 'bg-success' : 'bg-secondary'">{{ booking.payment_status }}</span></td>
              <td class="text-end">
                <div class="btn-group btn-group-sm">
                  <button
                    v-if="booking.status === 'Booked' && booking.payment_status === 'Unpaid'"
                    class="btn btn-outline-success"
                    @click="payBooking(booking)"
                    title="Pay now (simulation)"
                  >
                    <i class="fa-solid fa-credit-card"></i> Pay
                  </button>
                  <button
                    v-if="booking.status === 'Booked'"
                    class="btn btn-outline-danger"
                    @click="cancelBooking(booking)"
                    title="Cancel booking"
                  >
                    <i class="fa-solid fa-xmark"></i> Cancel
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- ============ PROFILE TAB ============ -->
    <div v-if="activeTab === 'profile'" class="row justify-content-center">
      <div class="col-md-6">
        <div class="card border-0 shadow-sm rounded-4 p-4">
          <h5 class="fw-bold mb-3"><i class="fa-solid fa-user-pen text-success me-2"></i>Edit Profile</h5>
          <form @submit.prevent="saveProfile" novalidate>
            <div class="mb-3">
              <label class="form-label small fw-semibold text-secondary">Full Name</label>
              <input type="text" class="form-control" v-model="profileForm.name" required minlength="2" />
              <div class="invalid-feedback d-none">Name must be at least 2 characters.</div>
            </div>
            <div class="mb-3">
              <label class="form-label small fw-semibold text-secondary">Email (cannot be changed)</label>
              <input type="email" class="form-control" :value="profile.email" disabled />
            </div>
            <div class="mb-4">
              <label class="form-label small fw-semibold text-secondary">Phone</label>
              <input type="tel" class="form-control" v-model="profileForm.phone" pattern="[0-9]{10}" placeholder="10-digit mobile number" />
              <div class="form-text">Leave empty if you don't want to add a phone number.</div>
            </div>
            <button type="submit" class="btn btn-success w-100" :disabled="saving">
              <span v-if="saving" class="spinner-border spinner-border-sm me-1"></span>Save Changes
            </button>
          </form>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import axios from 'axios'
import StatsCard from '../components/StatsCard.vue'
import { useNotificationStore } from '../stores/notification'

export default {
  name: 'UserDashboard',
  components: { StatsCard },
  setup() {
    const notificationStore = useNotificationStore()

    const activeTab = ref('browse')
    const treks = ref([])
    const bookings = ref([])
    const profile = ref({ name: '', email: '', phone: '' })
    const profileForm = ref({ name: '', phone: '' })
    const filters = ref({ difficulty: '', location: '', max_duration: '' })
    const saving = ref(false)

    const difficultyBadge = (d) => d === 'Easy' ? 'bg-success' : (d === 'Moderate' ? 'bg-warning text-dark' : 'bg-danger')
    const bookingBadge = (s) => s === 'Booked' ? 'bg-success' : (s === 'Completed' ? 'bg-info text-dark' : 'bg-danger')

    const upcomingCount = computed(() => bookings.value.filter(b => b.status === 'Booked').length)
    const completedCount = computed(() => bookings.value.filter(b => b.status === 'Completed').length)

    // Search & filter applied client-side (server also supports the same filters)
    const filteredTreks = computed(() => {
      let list = treks.value
      const f = filters.value
      if (f.difficulty) list = list.filter(t => t.difficulty === f.difficulty)
      if (f.location) list = list.filter(t => t.location.toLowerCase().includes(f.location.toLowerCase()))
      if (f.max_duration) {
        const maxDays = parseInt(f.max_duration)
        if (!isNaN(maxDays)) list = list.filter(t => t.duration_days <= maxDays)
      }
      return list
    })

    const isBooked = (trekId) => bookings.value.some(b => b.trek_id === trekId && (b.status === 'Booked' || b.status === 'Completed'))

    // ---------- data loaders ----------
    const loadTreks = async () => {
      const params = {}
      if (filters.value.difficulty) params.difficulty = filters.value.difficulty
      if (filters.value.location) params.location = filters.value.location
      if (filters.value.max_duration) params.max_duration = filters.value.max_duration
      const res = await axios.get('/api/v1/user/treks', { params })
      treks.value = res.data
    }

    const loadBookings = async () => {
      activeTab.value = 'bookings'
      const res = await axios.get('/api/v1/user/bookings')
      bookings.value = res.data
    }

    const loadProfile = async () => {
      const res = await axios.get('/api/v1/user/profile')
      profile.value = res.data
      profileForm.value = { name: res.data.name, phone: res.data.phone || '' }
    }

    // ---------- actions ----------
    const bookTrek = async (trek) => {
      if (!confirm(`Book '${trek.name}' (${trek.start_date} → ${trek.end_date})?`)) return
      try {
        await axios.post('/api/v1/user/bookings', { trek_id: trek.id })
        notificationStore.addToast(`Trek '${trek.name}' booked successfully! Check your notifications.`, 'success')
        await Promise.all([loadTreks(), loadBookingsSilently()])
      } catch (err) {
        notificationStore.addToast(err.response?.data?.message || 'Booking failed', 'danger')
      }
    }

    const loadBookingsSilently = async () => {
      const res = await axios.get('/api/v1/user/bookings')
      bookings.value = res.data
    }

    const cancelBooking = async (booking) => {
      if (!confirm(`Cancel your booking for '${booking.trek_name}'?`)) return
      try {
        await axios.put(`/api/v1/user/bookings/${booking.id}/cancel`)
        notificationStore.addToast('Booking cancelled. The slot has been freed.', 'info')
        await Promise.all([loadBookingsSilently(), loadTreks()])
      } catch (err) {
        notificationStore.addToast(err.response?.data?.message || 'Cancellation failed', 'danger')
      }
    }

    const payBooking = async (booking) => {
      try {
        await axios.put(`/api/v1/user/bookings/${booking.id}/pay`)
        notificationStore.addToast('Payment successful (simulated)!', 'success')
        await loadBookingsSilently()
      } catch (err) {
        notificationStore.addToast(err.response?.data?.message || 'Payment failed', 'danger')
      }
    }

    const exportHistory = async () => {
      try {
        await axios.post('/api/v1/user/bookings/export')
        notificationStore.addToast('CSV export started! You will get a notification when it is ready.', 'info')
      } catch (err) {
        notificationStore.addToast(err.response?.data?.message || 'Export failed', 'danger')
      }
    }

    const saveProfile = async () => {
      if (!profileForm.value.name || profileForm.value.name.trim().length < 2) {
        notificationStore.addToast('Name must be at least 2 characters', 'warning')
        return
      }
      saving.value = true
      try {
        await axios.put('/api/v1/user/profile', profileForm.value)
        notificationStore.addToast('Profile updated successfully', 'success')
        await loadProfile()
      } catch (err) {
        notificationStore.addToast(err.response?.data?.message || 'Profile update failed', 'danger')
      } finally {
        saving.value = false
      }
    }

    onMounted(async () => {
      try {
        await Promise.all([loadTreks(), loadBookingsSilently(), loadProfile()])
      } catch (err) {
        notificationStore.addToast('Failed to load dashboard data', 'danger')
      }
    })

    return {
      activeTab, treks, bookings, profile, profileForm, filters,
      filteredTreks, upcomingCount, completedCount, isBooked,
      loadTreks, loadBookings, bookTrek, cancelBooking, payBooking, exportHistory, saveProfile,
      difficultyBadge, bookingBadge, saving
    }
  }
}
</script>
