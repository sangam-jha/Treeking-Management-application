<template>
  <div>
    <!-- Page Heading -->
    <div class="mb-4">
      <h3 class="fw-bold mb-1"><i class="fa-solid fa-user-gear text-success me-2"></i>Staff Dashboard</h3>
      <p class="text-muted mb-0">Welcome {{ staffName }}! Here are the treks assigned to you by the Admin.</p>
    </div>

    <!-- Summary -->
    <div class="row g-3 mb-4">
      <div class="col-6 col-md-4">
        <StatsCard title="Assigned Treks" :value="treks.length" icon-class="fa-mountain-sun" />
      </div>
      <div class="col-6 col-md-4">
        <StatsCard title="Open Treks" :value="openCount" icon-class="fa-door-open" bg-class="bg-primary-subtle" text-class="text-primary" progress-bg-class="bg-primary" />
      </div>
      <div class="col-6 col-md-4">
        <StatsCard title="Total Registered Trekkers" :value="totalRegistered" icon-class="fa-users" bg-class="bg-warning-subtle" text-class="text-warning" progress-bg-class="bg-warning" />
      </div>
    </div>

    <!-- Assigned Treks -->
    <div v-if="treks.length === 0" class="card border-0 shadow-sm rounded-4 p-5 text-center text-muted">
      <i class="fa-solid fa-mountain fa-3x mb-3 text-black-50"></i>
      <h5>No treks assigned yet</h5>
      <p class="mb-0">The Admin will assign treks to you soon.</p>
    </div>

    <div class="row g-3">
      <div class="col-md-6 col-xl-4" v-for="trek in treks" :key="trek.id">
        <div class="card border-0 shadow-sm rounded-4 h-100">
          <div class="card-body p-4 d-flex flex-column">
            <div class="d-flex justify-content-between align-items-start mb-2">
              <h5 class="fw-bold mb-0">{{ trek.name }}</h5>
              <span class="badge" :class="statusBadge(trek.status)">{{ trek.status }}</span>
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

            <div class="row text-center g-2 mb-3">
              <div class="col-6">
                <div class="border rounded-3 p-2">
                  <div class="fw-bold fs-5">{{ trek.registered_users }}</div>
                  <div class="text-muted" style="font-size: 0.72rem;">REGISTERED</div>
                </div>
              </div>
              <div class="col-6">
                <div class="border rounded-3 p-2">
                  <div class="fw-bold fs-5">{{ trek.available_slots }}</div>
                  <div class="text-muted" style="font-size: 0.72rem;">SLOTS LEFT</div>
                </div>
              </div>
            </div>

            <div class="d-flex gap-2 mt-auto">
              <button class="btn btn-sm btn-outline-primary flex-fill" @click="viewParticipants(trek)">
                <i class="fa-solid fa-users me-1"></i>Participants
              </button>
              <button class="btn btn-sm btn-success flex-fill" @click="openManageModal(trek)">
                <i class="fa-solid fa-sliders me-1"></i>Manage
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ============ MANAGE TREK MODAL ============ -->
    <div class="modal fade" id="manageModal" tabindex="-1" aria-hidden="true">
      <div class="modal-dialog modal-dialog-centered">
        <div class="modal-content rounded-4">
          <div class="modal-header">
            <h5 class="modal-title fw-bold"><i class="fa-solid fa-sliders text-success me-2"></i>Manage: {{ manageTrek?.name }}</h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
          </div>
          <div class="modal-body">
            <div v-if="modalError" class="alert alert-danger py-2 small border-0">{{ modalError }}</div>

            <div class="mb-3">
              <label class="form-label small fw-semibold">Trek Status</label>
              <select class="form-select" v-model="manageForm.status">
                <option value="">Keep current ({{ manageTrek?.status }})</option>
                <option value="Open">Open (trek started / accepting bookings)</option>
                <option value="Closed">Closed (stop accepting bookings)</option>
                <option value="Completed">Completed (finish trek, marks bookings completed)</option>
              </select>
              <div class="form-text">Only the assigned staff can manage this trek. Open/Closed control bookings; Completed finishes it.</div>
            </div>

            <div class="mb-2">
              <label class="form-label small fw-semibold">Available Slots</label>
              <input type="number" class="form-control" v-model.number="manageForm.available_slots" min="0" />
              <div class="form-text">Cannot be set below the number of currently registered trekkers.</div>
            </div>
          </div>
          <div class="modal-footer">
            <button type="button" class="btn btn-light" data-bs-dismiss="modal">Cancel</button>
            <button type="button" class="btn btn-success" @click="saveManage" :disabled="saving">
              <span v-if="saving" class="spinner-border spinner-border-sm me-1"></span>Save
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- ============ PARTICIPANTS MODAL ============ -->
    <div class="modal fade" id="participantsModal" tabindex="-1" aria-hidden="true">
      <div class="modal-dialog modal-lg modal-dialog-centered modal-dialog-scrollable">
        <div class="modal-content rounded-4">
          <div class="modal-header">
            <h5 class="modal-title fw-bold">
              <i class="fa-solid fa-users text-success me-2"></i>Participants: {{ participantsTrek?.name }}
            </h5>
            <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
          </div>
          <div class="modal-body">
            <div v-if="participants.length === 0" class="text-center text-muted py-4">
              <i class="fa-solid fa-user-minus fa-2x mb-2"></i>
              <p>No registered participants yet.</p>
            </div>
            <div v-else class="table-responsive">
              <table class="table table-hover align-middle">
                <thead class="table-light">
                  <tr><th>Name</th><th>Email</th><th>Phone</th><th>Booked On</th><th>Status</th><th>Payment</th></tr>
                </thead>
                <tbody>
                  <tr v-for="p in participants" :key="p.booking_id">
                    <td class="fw-semibold">{{ p.name }}</td>
                    <td>{{ p.email }}</td>
                    <td>{{ p.phone || '-' }}</td>
                    <td class="small">{{ p.booking_date }}</td>
                    <td><span class="badge bg-success">{{ p.status }}</span></td>
                    <td><span class="badge" :class="p.payment_status === 'Paid' ? 'bg-success' : 'bg-secondary'">{{ p.payment_status }}</span></td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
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
  name: 'StaffDashboard',
  components: { StatsCard },
  setup() {
    const notificationStore = useNotificationStore()

    const staffName = ref('')
    const treks = ref([])
    const saving = ref(false)
    const modalError = ref(null)

    const manageTrek = ref(null)
    const manageForm = ref({ status: '', available_slots: 0 })
    const participantsTrek = ref(null)
    const participants = ref([])

    let manageModal = null
    let participantsModal = null

    const openCount = computed(() => treks.value.filter(t => t.status === 'Open').length)
    const totalRegistered = computed(() => treks.value.reduce((sum, t) => sum + t.registered_users, 0))

    const difficultyBadge = (d) => d === 'Easy' ? 'bg-success' : (d === 'Moderate' ? 'bg-warning text-dark' : 'bg-danger')
    const statusBadge = (s) => ({
      'Pending': 'bg-secondary',
      'Approved': 'bg-primary',
      'Open': 'bg-success',
      'Closed': 'bg-dark',
      'Completed': 'bg-info text-dark'
    }[s] || 'bg-secondary')

    const loadDashboard = async () => {
      const res = await axios.get('/api/v1/staff/dashboard')
      staffName.value = res.data.staff_name
      treks.value = res.data.treks
    }

    const openManageModal = (trek) => {
      modalError.value = null
      manageTrek.value = trek
      manageForm.value = { status: '', available_slots: trek.available_slots }
      manageModal = manageModal || new bootstrap.Modal(document.getElementById('manageModal'))
      manageModal.show()
    }

    const saveManage = async () => {
      modalError.value = null
      const payload = { available_slots: manageForm.value.available_slots }
      if (manageForm.value.status) payload.status = manageForm.value.status

      saving.value = true
      try {
        await axios.put(`/api/v1/staff/treks/${manageTrek.value.id}`, payload)
        notificationStore.addToast('Trek updated successfully', 'success')
        manageModal.hide()
        await loadDashboard()
      } catch (err) {
        modalError.value = err.response?.data?.message || 'Failed to update trek'
      } finally {
        saving.value = false
      }
    }

    const viewParticipants = async (trek) => {
      participantsTrek.value = trek
      participants.value = []
      try {
        const res = await axios.get(`/api/v1/staff/treks/${trek.id}/participants`)
        participants.value = res.data.participants
        participantsModal = participantsModal || new bootstrap.Modal(document.getElementById('participantsModal'))
        participantsModal.show()
      } catch (err) {
        notificationStore.addToast(err.response?.data?.message || 'Failed to load participants', 'danger')
      }
    }

    onMounted(async () => {
      try {
        await loadDashboard()
      } catch (err) {
        notificationStore.addToast('Failed to load dashboard', 'danger')
      }
    })

    return {
      staffName, treks, openCount, totalRegistered,
      manageTrek, manageForm, openManageModal, saveManage,
      participantsTrek, participants, viewParticipants,
      difficultyBadge, statusBadge, saving, modalError
    }
  }
}
</script>
