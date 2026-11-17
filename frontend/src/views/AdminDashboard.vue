<template>
  <div>
    <!-- Page Heading -->
    <div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-2">
      <div>
        <h3 class="fw-bold mb-1"><i class="fa-solid fa-user-shield text-success me-2"></i>Admin Dashboard</h3>
        <p class="text-muted mb-0">Manage treks, staff, trekkers and monitor the whole system.</p>
      </div>
      <div class="d-flex gap-2">
        <button class="btn btn-outline-primary btn-sm" @click="triggerDailyReminders" :disabled="taskRunning">
          <i class="fa-solid fa-bell me-1"></i>Run Daily Reminders
        </button>
        <button class="btn btn-outline-primary btn-sm" @click="triggerMonthlyReport" :disabled="taskRunning">
          <i class="fa-solid fa-file-lines me-1"></i>Run Monthly Report
        </button>
      </div>
    </div>

    <!-- Stats Cards -->
    <div class="row g-3 mb-4">
      <div class="col-6 col-md-3">
        <StatsCard title="Total Treks" :value="stats.total_treks" icon-class="fa-mountain-sun" />
      </div>
      <div class="col-6 col-md-3">
        <StatsCard title="Total Users" :value="stats.total_users" icon-class="fa-users" bg-class="bg-primary-subtle" text-class="text-primary" progress-bg-class="bg-primary" />
      </div>
      <div class="col-6 col-md-3">
        <StatsCard title="Total Staff" :value="stats.total_staff" icon-class="fa-user-gear" bg-class="bg-warning-subtle" text-class="text-warning" progress-bg-class="bg-warning" />
      </div>
      <div class="col-6 col-md-3">
        <StatsCard title="Total Bookings" :value="stats.total_bookings" icon-class="fa-ticket" bg-class="bg-danger-subtle" text-class="text-danger" progress-bg-class="bg-danger" />
      </div>
    </div>

    <!-- Tabs -->
    <ul class="nav nav-tabs mb-3" role="tablist">
      <li class="nav-item" role="presentation">
        <button class="nav-link" :class="{active: activeTab === 'treks'}" @click="switchTab('treks')" type="button">
          <i class="fa-solid fa-mountain-sun me-1"></i>Treks
        </button>
      </li>
      <li class="nav-item" role="presentation">
        <button class="nav-link" :class="{active: activeTab === 'staff'}" @click="switchTab('staff')" type="button">
          <i class="fa-solid fa-user-gear me-1"></i>Staff
        </button>
      </li>
      <li class="nav-item" role="presentation">
        <button class="nav-link" :class="{active: activeTab === 'users'}" @click="switchTab('users')" type="button">
          <i class="fa-solid fa-users me-1"></i>Users
        </button>
      </li>
      <li class="nav-item" role="presentation">
        <button class="nav-link" :class="{active: activeTab === 'bookings'}" @click="switchTab('bookings')" type="button">
          <i class="fa-solid fa-ticket me-1"></i>Bookings
        </button>
      </li>
      <li class="nav-item" role="presentation">
        <button class="nav-link" :class="{active: activeTab === 'statistics'}" @click="switchTab('statistics')" type="button">
          <i class="fa-solid fa-chart-simple me-1"></i>Statistics
        </button>
      </li>
    </ul>

    <!-- ============ TREKS TAB ============ -->
    <div v-if="activeTab === 'treks'" class="card border-0 shadow-sm rounded-4 p-3 p-md-4">
      <div class="d-flex justify-content-between align-items-center mb-3 flex-wrap gap-2">
        <div class="input-group" style="max-width: 320px;">
          <span class="input-group-text bg-light"><i class="fa-solid fa-magnifying-glass"></i></span>
          <input type="text" class="form-control" placeholder="Search treks by name / location" v-model="trekSearch" @input="searchTreks" />
        </div>
        <button class="btn btn-success" @click="openTrekModal()">
          <i class="fa-solid fa-plus me-1"></i>Create Trek
        </button>
      </div>

      <div class="table-responsive">
        <table class="table table-hover align-middle">
          <thead class="table-light">
            <tr>
              <th>ID</th><th>Name</th><th>Location</th><th>Difficulty</th><th>Duration</th>
              <th>Slots</th><th>Booked</th><th>Assigned Staff</th><th>Dates</th><th>Status</th><th class="text-end">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="treks.length === 0"><td colspan="11" class="text-center text-muted py-4">No treks found.</td></tr>
            <tr v-for="trek in treks" :key="trek.id">
              <td class="fw-bold">#{{ trek.id }}</td>
              <td class="fw-semibold">{{ trek.name }}</td>
              <td>{{ trek.location }}</td>
              <td><span class="badge" :class="difficultyBadge(trek.difficulty)">{{ trek.difficulty }}</span></td>
              <td>{{ trek.duration_days }}d</td>
              <td>{{ trek.available_slots }}</td>
              <td>{{ trek.booked_count }}</td>
              <td>{{ trek.assigned_staff_name || '-' }}</td>
              <td class="small">{{ trek.start_date }} <i class="fa-solid fa-arrow-right-long mx-1 text-muted"></i> {{ trek.end_date }}</td>
              <td><span class="badge" :class="statusBadge(trek.status)">{{ trek.status }}</span></td>
              <td class="text-end">
                <div class="btn-group btn-group-sm">
                  <button v-if="trek.status === 'Pending'" class="btn btn-outline-success" title="Approve trek" @click="updateTrekStatus(trek, 'Approved')">
                    <i class="fa-solid fa-check"></i>
                  </button>
                  <button class="btn btn-outline-primary" title="Assign staff" @click="openAssignModal(trek)">
                    <i class="fa-solid fa-user-plus"></i>
                  </button>
                  <button class="btn btn-outline-secondary" title="Edit trek" @click="openTrekModal(trek)">
                    <i class="fa-solid fa-pen"></i>
                  </button>
                  <button class="btn btn-outline-danger" title="Remove trek" @click="removeTrek(trek)">
                    <i class="fa-solid fa-trash"></i>
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- ============ STAFF TAB ============ -->
    <div v-if="activeTab === 'staff'" class="card border-0 shadow-sm rounded-4 p-3 p-md-4">
      <div class="d-flex justify-content-between align-items-center mb-3 flex-wrap gap-2">
        <div class="input-group" style="max-width: 320px;">
          <span class="input-group-text bg-light"><i class="fa-solid fa-magnifying-glass"></i></span>
          <input type="text" class="form-control" placeholder="Search staff by name / email / contact" v-model="staffSearch" @input="searchStaff" />
        </div>
        <button class="btn btn-success" @click="openStaffModal()">
          <i class="fa-solid fa-plus me-1"></i>Add Trek Staff
        </button>
      </div>

      <div class="table-responsive">
        <table class="table table-hover align-middle">
          <thead class="table-light">
            <tr>
              <th>ID</th><th>Name</th><th>Email</th><th>Contact</th><th>Assigned Treks</th><th>Status</th><th class="text-end">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="staff.length === 0"><td colspan="7" class="text-center text-muted py-4">No staff found.</td></tr>
            <tr v-for="member in staff" :key="member.id">
              <td class="fw-bold">#{{ member.id }}</td>
              <td class="fw-semibold">{{ member.name }}</td>
              <td>{{ member.email }}</td>
              <td>{{ member.contact || '-' }}</td>
              <td>
                <span v-if="member.assigned_treks.length === 0" class="text-muted">None</span>
                <span v-else v-for="t in member.assigned_treks" :key="t.id" class="badge bg-light text-dark border me-1 mb-1">{{ t.name }}</span>
              </td>
              <td><span class="badge" :class="accountBadge(member.status)">{{ member.status }}</span></td>
              <td class="text-end">
                <div class="btn-group btn-group-sm">
                  <button v-if="member.status === 'Active'" class="btn btn-outline-warning" @click="staffAction(member, 'deactivate')" title="Deactivate">
                    <i class="fa-solid fa-user-slash"></i>
                  </button>
                  <button v-if="member.status === 'Inactive'" class="btn btn-outline-success" @click="staffAction(member, 'activate')" title="Activate">
                    <i class="fa-solid fa-user-check"></i>
                  </button>
                  <button v-if="member.status !== 'Blacklisted'" class="btn btn-outline-danger" @click="staffAction(member, 'blacklist')" title="Blacklist">
                    <i class="fa-solid fa-ban"></i>
                  </button>
                  <button v-else class="btn btn-outline-success" @click="staffAction(member, 'unblacklist')" title="Remove from blacklist">
                    <i class="fa-solid fa-rotate-left"></i>
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- ============ USERS TAB ============ -->
    <div v-if="activeTab === 'users'" class="card border-0 shadow-sm rounded-4 p-3 p-md-4">
      <div class="d-flex justify-content-between align-items-center mb-3 flex-wrap gap-2">
        <div class="input-group" style="max-width: 320px;">
          <span class="input-group-text bg-light"><i class="fa-solid fa-magnifying-glass"></i></span>
          <input type="text" class="form-control" placeholder="Search users by name / email" v-model="userSearch" @input="searchUsers" />
        </div>
      </div>

      <div class="table-responsive">
        <table class="table table-hover align-middle">
          <thead class="table-light">
            <tr>
              <th>ID</th><th>Name</th><th>Email</th><th>Phone</th><th>Total Bookings</th><th>Status</th><th class="text-end">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="users.length === 0"><td colspan="7" class="text-center text-muted py-4">No users found.</td></tr>
            <tr v-for="user in users" :key="user.id">
              <td class="fw-bold">#{{ user.id }}</td>
              <td class="fw-semibold">{{ user.name }}</td>
              <td>{{ user.email }}</td>
              <td>{{ user.phone || '-' }}</td>
              <td>{{ user.total_bookings }} ({{ user.active_bookings }} active)</td>
              <td><span class="badge" :class="accountBadge(user.status)">{{ user.status }}</span></td>
              <td class="text-end">
                <div class="btn-group btn-group-sm">
                  <button v-if="user.status === 'Active'" class="btn btn-outline-warning" @click="userAction(user, 'deactivate')" title="Deactivate">
                    <i class="fa-solid fa-user-slash"></i>
                  </button>
                  <button v-if="user.status === 'Inactive'" class="btn btn-outline-success" @click="userAction(user, 'activate')" title="Activate">
                    <i class="fa-solid fa-user-check"></i>
                  </button>
                  <button v-if="user.status !== 'Blacklisted'" class="btn btn-outline-danger" @click="userAction(user, 'blacklist')" title="Blacklist">
                    <i class="fa-solid fa-ban"></i>
                  </button>
                  <button v-else class="btn btn-outline-success" @click="userAction(user, 'unblacklist')" title="Remove from blacklist">
                    <i class="fa-solid fa-rotate-left"></i>
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- ============ BOOKINGS TAB ============ -->
    <div v-if="activeTab === 'bookings'" class="card border-0 shadow-sm rounded-4 p-3 p-md-4">
      <div class="d-flex justify-content-between align-items-center mb-3 flex-wrap gap-2">
        <h5 class="fw-bold mb-0"><i class="fa-solid fa-clock-rotate-left text-success me-2"></i>All Historical Bookings</h5>
        <div class="input-group" style="max-width: 320px;">
          <span class="input-group-text bg-light"><i class="fa-solid fa-magnifying-glass"></i></span>
          <input type="text" class="form-control" placeholder="Search by user / trek / status" v-model="bookingSearch" @input="searchBookings" />
        </div>
      </div>

      <div class="table-responsive">
        <table class="table table-hover align-middle">
          <thead class="table-light">
            <tr>
              <th>ID</th><th>User</th><th>Trek</th><th>Location</th><th>Booked On</th><th>Trek Dates</th><th>Status</th><th>Payment</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="bookings.length === 0"><td colspan="8" class="text-center text-muted py-4">No bookings found.</td></tr>
            <tr v-for="booking in bookings" :key="booking.id">
              <td class="fw-bold">#{{ booking.id }}</td>
              <td>{{ booking.user_name }}<br><small class="text-muted">{{ booking.user_email }}</small></td>
              <td class="fw-semibold">{{ booking.trek_name }}</td>
              <td>{{ booking.location }}</td>
              <td class="small">{{ booking.booking_date }}</td>
              <td class="small">{{ booking.trek_start_date }} <i class="fa-solid fa-arrow-right-long mx-1 text-muted"></i> {{ booking.trek_end_date }}</td>
              <td><span class="badge" :class="bookingBadge(booking.status)">{{ booking.status }}</span></td>
              <td><span class="badge" :class="booking.payment_status === 'Paid' ? 'bg-success' : 'bg-secondary'">{{ booking.payment_status }}</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- ============ STATISTICS TAB ============ -->
    <div v-if="activeTab === 'statistics'" class="card border-0 shadow-sm rounded-4 p-3 p-md-4">
      <h5 class="fw-bold mb-3"><i class="fa-solid fa-chart-simple text-success me-2"></i>Trekking Statistics</h5>

      <div class="row g-3 mb-4">
        <div class="col-6 col-md-4">
          <StatsCard title="Active Bookings" :value="stats.bookings_booked" icon-class="fa-ticket" />
        </div>
        <div class="col-6 col-md-4">
          <StatsCard title="Completed Treks" :value="stats.bookings_completed" icon-class="fa-flag-checkered" bg-class="bg-primary-subtle" text-class="text-primary" progress-bg-class="bg-primary" />
        </div>
        <div class="col-6 col-md-4">
          <StatsCard title="Cancelled Bookings" :value="stats.bookings_cancelled" icon-class="fa-circle-xmark" bg-class="bg-danger-subtle" text-class="text-danger" progress-bg-class="bg-danger" />
        </div>
      </div>

      <h6 class="fw-bold text-muted text-uppercase small">Most Popular Treks (by bookings)</h6>
      <div class="table-responsive">
        <table class="table table-striped align-middle">
          <thead class="table-light">
            <tr><th>#</th><th>Trek Name</th><th>Location</th><th>Total Bookings</th></tr>
          </thead>
          <tbody>
            <tr v-if="stats.popular_treks.length === 0"><td colspan="4" class="text-center text-muted py-4">No booking data yet.</td></tr>
            <tr v-for="(pop, index) in stats.popular_treks" :key="pop.name">
              <td>
                <span class="badge" :class="index === 0 ? 'bg-warning text-dark' : 'bg-light text-dark'">{{ index + 1 }}</span>
              </td>
              <td class="fw-semibold">{{ pop.name }}</td>
              <td>{{ pop.location }}</td>
              <td><span class="badge bg-success">{{ pop.bookings }}</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- ============ CREATE/EDIT TREK MODAL ============ -->
    <div class="modal fade" id="trekModal" tabindex="-1" aria-hidden="true">
      <div class="modal-dialog modal-lg modal-dialog-centered">
        <div class="modal-content rounded-4">
          <div class="modal-header">
            <h5 class="modal-title fw-bold">
              <i class="fa-solid fa-mountain-sun text-success me-2"></i>{{ editTrekId ? 'Edit Trek' : 'Create New Trek' }}
            </h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
          </div>
          <form @submit.prevent="saveTrek" novalidate>
            <div class="modal-body">
              <div v-if="modalError" class="alert alert-danger py-2 small border-0">{{ modalError }}</div>
              <div class="row">
                <div class="col-md-6 mb-3">
                  <label class="form-label small fw-semibold">Trek Name *</label>
                  <input type="text" class="form-control" v-model="trekForm.name" required minlength="3" placeholder="e.g. Everest Base Camp" />
                </div>
                <div class="col-md-6 mb-3">
                  <label class="form-label small fw-semibold">Location *</label>
                  <input type="text" class="form-control" v-model="trekForm.location" required minlength="2" placeholder="e.g. Nepal" />
                </div>
                <div class="col-md-4 mb-3">
                  <label class="form-label small fw-semibold">Difficulty *</label>
                  <select class="form-select" v-model="trekForm.difficulty" required>
                    <option value="" disabled>Select...</option>
                    <option>Easy</option>
                    <option>Moderate</option>
                    <option>Hard</option>
                  </select>
                </div>
                <div class="col-md-4 mb-3">
                  <label class="form-label small fw-semibold">Duration (days) *</label>
                  <input type="number" class="form-control" v-model.number="trekForm.duration_days" required min="1" />
                </div>
                <div class="col-md-4 mb-3">
                  <label class="form-label small fw-semibold">Available Slots *</label>
                  <input type="number" class="form-control" v-model.number="trekForm.available_slots" required min="1" />
                </div>
                <div class="col-md-6 mb-3">
                  <label class="form-label small fw-semibold">Start Date *</label>
                  <input type="date" class="form-control" v-model="trekForm.start_date" :min="minStartDate" required />
                </div>
                <div class="col-md-6 mb-3">
                  <label class="form-label small fw-semibold">End Date *</label>
                  <input type="date" class="form-control" v-model="trekForm.end_date" :min="minEndDate" required />
                </div>
                <div class="col-12 mb-2">
                  <label class="form-label small fw-semibold">Description / Instructions</label>
                  <textarea class="form-control" rows="3" v-model="trekForm.description" placeholder="Things to carry, meeting point, instructions..."></textarea>
                </div>
              </div>
            </div>
            <div class="modal-footer">
              <button type="button" class="btn btn-light" data-bs-dismiss="modal">Cancel</button>
              <button type="submit" class="btn btn-success" :disabled="saving">
                <span v-if="saving" class="spinner-border spinner-border-sm me-1"></span>
                {{ editTrekId ? 'Save Changes' : 'Create Trek' }}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>

    <!-- ============ ASSIGN STAFF MODAL ============ -->
    <div class="modal fade" id="assignModal" tabindex="-1" aria-hidden="true">
      <div class="modal-dialog modal-dialog-centered">
        <div class="modal-content rounded-4">
          <div class="modal-header">
            <h5 class="modal-title fw-bold"><i class="fa-solid fa-user-plus text-success me-2"></i>Assign Staff</h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
          </div>
          <div class="modal-body">
            <p class="text-muted small">Select the staff member responsible for <b>{{ assignTrek?.name }}</b>:</p>
            <select class="form-select" v-model="assignStaffId">
              <option :value="null">-- Unassigned --</option>
              <option v-for="member in staff" :key="member.id" :value="member.id" :disabled="member.status !== 'Active'">
                {{ member.name }} ({{ member.email }}){{ member.status !== 'Active' ? ' - ' + member.status : '' }}
              </option>
            </select>
          </div>
          <div class="modal-footer">
            <button type="button" class="btn btn-light" data-bs-dismiss="modal">Cancel</button>
            <button type="button" class="btn btn-success" @click="saveAssignment" :disabled="saving">
              <span v-if="saving" class="spinner-border spinner-border-sm me-1"></span>Assign
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- ============ ADD STAFF MODAL ============ -->
    <div class="modal fade" id="staffModal" tabindex="-1" aria-hidden="true">
      <div class="modal-dialog modal-dialog-centered">
        <div class="modal-content rounded-4">
          <div class="modal-header">
            <h5 class="modal-title fw-bold"><i class="fa-solid fa-user-gear text-success me-2"></i>Add Trek Staff</h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
          </div>
          <form @submit.prevent="saveStaff" novalidate>
            <div class="modal-body">
              <div v-if="modalError" class="alert alert-danger py-2 small border-0">{{ modalError }}</div>
              <div class="mb-3">
                <label class="form-label small fw-semibold">Full Name *</label>
                <input type="text" class="form-control" v-model="staffForm.name" required minlength="2" placeholder="Staff member name" />
              </div>
              <div class="mb-3">
                <label class="form-label small fw-semibold">Email (login) *</label>
                <input type="email" class="form-control" v-model="staffForm.email" required placeholder="staff@trekapp.com" />
              </div>
              <div class="mb-3">
                <label class="form-label small fw-semibold">Contact Details</label>
                <input type="text" class="form-control" v-model="staffForm.contact" placeholder="Phone / contact info" />
              </div>
              <div class="mb-2">
                <label class="form-label small fw-semibold">Password *</label>
                <input type="password" class="form-control" v-model="staffForm.password" required minlength="6" placeholder="Min 6 characters" />
              </div>
            </div>
            <div class="modal-footer">
              <button type="button" class="btn btn-light" data-bs-dismiss="modal">Cancel</button>
              <button type="submit" class="btn btn-success" :disabled="saving">
                <span v-if="saving" class="spinner-border spinner-border-sm me-1"></span>Create Staff
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { computed, ref, onMounted } from 'vue'
import axios from 'axios'
import StatsCard from '../components/StatsCard.vue'
import { useNotificationStore } from '../stores/notification'

export default {
  name: 'AdminDashboard',
  components: { StatsCard },
  setup() {
    const notificationStore = useNotificationStore()

    const stats = ref({
      total_treks: 0, total_users: 0, total_staff: 0, total_bookings: 0,
      bookings_booked: 0, bookings_completed: 0, bookings_cancelled: 0, popular_treks: []
    })
    const activeTab = ref('treks')
    const treks = ref([])
    const staff = ref([])
    const users = ref([])
    const bookings = ref([])
    const trekSearch = ref('')
    const staffSearch = ref('')
    const userSearch = ref('')
    const bookingSearch = ref('')
    const saving = ref(false)
    const taskRunning = ref(false)
    const modalError = ref(null)

    const getTomorrowDate = () => {
      const tomorrow = new Date()
      tomorrow.setDate(tomorrow.getDate() + 1)
      const year = tomorrow.getFullYear()
      const month = String(tomorrow.getMonth() + 1).padStart(2, '0')
      const day = String(tomorrow.getDate()).padStart(2, '0')
      return `${year}-${month}-${day}`
    }

    // Trek create/edit form
    const editTrekId = ref(null)
    const trekForm = ref({ name: '', location: '', description: '', difficulty: '', duration_days: 1, available_slots: 1, start_date: '', end_date: '' })
    const minTrekDate = ref(getTomorrowDate())
    const minStartDate = computed(() => editTrekId.value ? undefined : minTrekDate.value)
    const minEndDate = computed(() => {
      const startDate = trekForm.value.start_date
      const minimumDate = minStartDate.value
      return startDate && (!minimumDate || startDate > minimumDate) ? startDate : minimumDate
    })

    // Assign staff
    const assignTrek = ref(null)
    const assignStaffId = ref(null)

    // Add staff form
    const staffForm = ref({ name: '', email: '', contact: '', password: '' })

    let trekModal = null
    let assignModal = null
    let staffModal = null

    // ---------- badge helpers ----------
    const difficultyBadge = (d) => d === 'Easy' ? 'bg-success' : (d === 'Moderate' ? 'bg-warning text-dark' : 'bg-danger')
    const statusBadge = (s) => ({
      'Pending': 'bg-secondary',
      'Approved': 'bg-primary',
      'Open': 'bg-success',
      'Closed': 'bg-dark',
      'Completed': 'bg-info text-dark'
    }[s] || 'bg-secondary')
    const accountBadge = (s) => s === 'Active' ? 'bg-success' : (s === 'Blacklisted' ? 'bg-danger' : 'bg-secondary')
    const bookingBadge = (s) => s === 'Booked' ? 'bg-success' : (s === 'Completed' ? 'bg-info text-dark' : 'bg-danger')

    // ---------- data loaders ----------
    const loadStats = async () => {
      const res = await axios.get('/api/v1/admin/stats')
      stats.value = res.data
    }

    const loadTreks = async () => {
      const res = await axios.get('/api/v1/admin/treks', { params: { q: trekSearch.value } })
      treks.value = res.data
    }

    const loadStaff = async () => {
      const res = await axios.get('/api/v1/admin/staff', { params: { q: staffSearch.value } })
      staff.value = res.data
    }

    const loadUsers = async () => {
      const res = await axios.get('/api/v1/admin/users', { params: { q: userSearch.value } })
      users.value = res.data
    }

    const loadBookings = async () => {
      const res = await axios.get('/api/v1/admin/bookings', { params: { q: bookingSearch.value } })
      bookings.value = res.data
    }

    const searchTreks = () => { clearTimeout(window._ts); window._ts = setTimeout(loadTreks, 300) }
    const searchStaff = () => { clearTimeout(window._ss); window._ss = setTimeout(loadStaff, 300) }
    const searchUsers = () => { clearTimeout(window._us); window._us = setTimeout(loadUsers, 300) }
    const searchBookings = () => { clearTimeout(window._bs); window._bs = setTimeout(loadBookings, 300) }

    const switchTab = async (tab) => {
      activeTab.value = tab
      try {
        if (tab === 'treks') await loadTreks()
        else if (tab === 'staff') await loadStaff()
        else if (tab === 'users') await loadUsers()
        else if (tab === 'bookings') await loadBookings()
        else if (tab === 'statistics') await loadStats()
      } catch (err) {
        notificationStore.addToast('Failed to load data', 'danger')
      }
    }

    // ---------- trek CRUD ----------
    const openTrekModal = (trek = null) => {
      modalError.value = null
      minTrekDate.value = getTomorrowDate()
      if (trek) {
        editTrekId.value = trek.id
        trekForm.value = {
          name: trek.name, location: trek.location, description: trek.description || '',
          difficulty: trek.difficulty, duration_days: trek.duration_days,
          available_slots: trek.available_slots, start_date: trek.start_date, end_date: trek.end_date
        }
      } else {
        editTrekId.value = null
        trekForm.value = { name: '', location: '', description: '', difficulty: '', duration_days: 1, available_slots: 1, start_date: '', end_date: '' }
      }
      trekModal = trekModal || new bootstrap.Modal(document.getElementById('trekModal'))
      trekModal.show()
    }

    const saveTrek = async () => {
      const f = trekForm.value
      if (!f.name || !f.location || !f.difficulty || !f.start_date || !f.end_date || f.duration_days < 1 || f.available_slots < 1) {
        modalError.value = 'Please fill all required fields correctly.'
        return
      }
      if (!editTrekId.value && f.start_date < minTrekDate.value) {
        modalError.value = 'Trek start date must be in the future.'
        return
      }
      saving.value = true
      modalError.value = null
      try {
        if (editTrekId.value) {
          await axios.put(`/api/v1/admin/treks/${editTrekId.value}`, f)
          notificationStore.addToast('Trek updated successfully', 'success')
        } else {
          await axios.post('/api/v1/admin/treks', f)
          notificationStore.addToast('Trek created (status: Pending). Approve it to make it visible.', 'success')
        }
        trekModal.hide()
        await loadTreks()
        await loadStats()
      } catch (err) {
        modalError.value = err.response?.data?.message || 'Failed to save trek'
      } finally {
        saving.value = false
      }
    }

    const updateTrekStatus = async (trek, status) => {
      try {
        await axios.put(`/api/v1/admin/treks/${trek.id}`, { status })
        notificationStore.addToast(`Trek '${trek.name}' approved! Staff can now open it.`, 'success')
        await loadTreks()
      } catch (err) {
        notificationStore.addToast(err.response?.data?.message || 'Failed to update trek', 'danger')
      }
    }

    const removeTrek = async (trek) => {
      if (!confirm(`Remove trek '${trek.name}'? This cannot be undone.`)) return
      try {
        await axios.delete(`/api/v1/admin/treks/${trek.id}`)
        notificationStore.addToast('Trek removed', 'success')
        await loadTreks()
        await loadStats()
      } catch (err) {
        notificationStore.addToast(err.response?.data?.message || 'Failed to remove trek', 'danger')
      }
    }

    // ---------- assign staff ----------
    const openAssignModal = async (trek) => {
      assignTrek.value = trek
      assignStaffId.value = trek.assigned_staff_id
      await loadStaff() // refresh staff list for the dropdown
      assignModal = assignModal || new bootstrap.Modal(document.getElementById('assignModal'))
      assignModal.show()
    }

    const saveAssignment = async () => {
      saving.value = true
      try {
        const res = await axios.put(`/api/v1/admin/treks/${assignTrek.value.id}/assign`, { staff_id: assignStaffId.value })
        notificationStore.addToast(res.data.message, 'success')
        assignModal.hide()
        await loadTreks()
      } catch (err) {
        notificationStore.addToast(err.response?.data?.message || 'Failed to assign staff', 'danger')
      } finally {
        saving.value = false
      }
    }

    // ---------- staff management ----------
    const openStaffModal = () => {
      modalError.value = null
      staffForm.value = { name: '', email: '', contact: '', password: '' }
      staffModal = staffModal || new bootstrap.Modal(document.getElementById('staffModal'))
      staffModal.show()
    }

    const saveStaff = async () => {
      const f = staffForm.value
      if (!f.name || !f.email || !f.password || f.password.length < 6) {
        modalError.value = 'Name, email and a password (min 6 chars) are required.'
        return
      }
      saving.value = true
      modalError.value = null
      try {
        await axios.post('/api/v1/admin/staff', f)
        notificationStore.addToast('Staff member created successfully', 'success')
        staffModal.hide()
        await loadStaff()
        await loadStats()
      } catch (err) {
        modalError.value = err.response?.data?.message || 'Failed to create staff'
      } finally {
        saving.value = false
      }
    }

    const staffAction = async (member, action) => {
      if (action === 'blacklist' && !confirm(`Blacklist staff '${member.name}'? They will not be able to login.`)) return
      try {
        const res = await axios.put(`/api/v1/admin/staff/${member.id}/action`, { action })
        notificationStore.addToast(res.data.message, 'success')
        await loadStaff()
      } catch (err) {
        notificationStore.addToast(err.response?.data?.message || 'Action failed', 'danger')
      }
    }

    // ---------- user management ----------
    const userAction = async (user, action) => {
      if (action === 'blacklist' && !confirm(`Blacklist user '${user.name}'? They will not be able to login.`)) return
      try {
        const res = await axios.put(`/api/v1/admin/users/${user.id}/action`, { action })
        notificationStore.addToast(res.data.message, 'success')
        await loadUsers()
      } catch (err) {
        notificationStore.addToast(err.response?.data?.message || 'Action failed', 'danger')
      }
    }

    // ---------- background task triggers (for demo) ----------
    const triggerDailyReminders = async () => {
      taskRunning.value = true
      try {
        await axios.post('/api/v1/admin/tasks/trigger-daily-reminders')
        notificationStore.addToast('Daily reminders task queued! Check sent_emails.log / notifications shortly.', 'info')
      } catch (err) {
        notificationStore.addToast('Failed to trigger task', 'danger')
      } finally {
        taskRunning.value = false
      }
    }

    const triggerMonthlyReport = async () => {
      taskRunning.value = true
      try {
        await axios.post('/api/v1/admin/tasks/trigger-monthly-report')
        notificationStore.addToast('Monthly report task queued! Check the notification bell shortly.', 'info')
      } catch (err) {
        notificationStore.addToast('Failed to trigger task', 'danger')
      } finally {
        taskRunning.value = false
      }
    }

    onMounted(async () => {
      try {
        await Promise.all([loadStats(), loadTreks()])
      } catch (err) {
        notificationStore.addToast('Failed to load dashboard data', 'danger')
      }
    })

    return {
      stats, activeTab, treks, staff, users, bookings,
      trekSearch, staffSearch, userSearch, bookingSearch,
      searchTreks, searchStaff, searchUsers, searchBookings, switchTab,
      editTrekId, trekForm, minStartDate, minEndDate, openTrekModal, saveTrek, updateTrekStatus, removeTrek,
      assignTrek, assignStaffId, openAssignModal, saveAssignment,
      staffForm, openStaffModal, saveStaff, staffAction, userAction,
      triggerDailyReminders, triggerMonthlyReport,
      difficultyBadge, statusBadge, accountBadge, bookingBadge,
      saving, taskRunning, modalError
    }
  }
}
</script>
