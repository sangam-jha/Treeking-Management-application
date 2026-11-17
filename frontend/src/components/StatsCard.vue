<template>
  <div class="card border-0 shadow-sm rounded-4 h-100 overflow-hidden bg-white">
    <div class="card-body p-4 position-relative">
      <div class="d-flex justify-content-between align-items-center">
        <div>
          <span class="text-uppercase text-muted font-monospace fw-bold tracking-wider fs-7 d-block mb-1">
            {{ title }}
          </span>
          <h2 class="display-6 fw-extrabold mb-0 text-slate-800">{{ value }}</h2>
        </div>
        <div class="stats-icon-wrapper rounded-3 p-3" :class="bgClass">
          <i class="fa-solid fs-4" :class="[iconClass, textClass]"></i>
        </div>
      </div>
      <!-- Subtle progress bar decoration -->
      <div class="progress mt-3" style="height: 4px;">
        <div class="progress-bar" :class="progressBgClass" role="progressbar" style="width: 100%" aria-valuenow="100" aria-valuemin="0" aria-valuemax="100"></div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'StatsCard',
  props: {
    title: {
      type: String,
      required: true
    },
    value: {
      type: [Number, String],
      required: true
    },
    iconClass: {
      type: String,
      required: true
    },
    bgClass: {
      type: String,
      default: 'bg-success-subtle'
    },
    textClass: {
      type: String,
      default: 'text-success'
    },
    progressBgClass: {
      type: String,
      default: 'bg-success'
    }
  }
}
</script>

<style scoped>
.tracking-wider {
  letter-spacing: 0.05em;
}
.fs-7 {
  font-size: 0.75rem;
}
.fw-extrabold {
  font-weight: 800;
}
.text-slate-800 {
  color: #1e293b;
}
.stats-icon-wrapper {
  transition: transform 0.2s ease;
}
.card:hover .stats-icon-wrapper {
  transform: scale(1.1);
}
</style>
