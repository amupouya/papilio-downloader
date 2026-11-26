<script setup lang="ts">
import type { AuthCopy } from './locales'

defineProps<{ copy: AuthCopy }>()
</script>

<template>
  <aside class="download-art">
    <svg class="orbit-art" viewBox="0 0 580 375" fill="none" aria-hidden="true" focusable="false">
      <defs>
        <radialGradient id="art-halo">
          <stop stop-color="#8760ff" stop-opacity=".28" />
          <stop offset="1" stop-color="#8760ff" stop-opacity="0" />
        </radialGradient>
        <linearGradient id="art-tile" x1="5" y1="0" x2="120" y2="130" gradientUnits="userSpaceOnUse">
          <stop stop-color="#b49bff" />
          <stop offset=".5" stop-color="#7b53f3" />
          <stop offset="1" stop-color="#4a2bae" />
        </linearGradient>
        <linearGradient id="art-ribbon" x1="98" y1="300" x2="477" y2="72" gradientUnits="userSpaceOnUse">
          <stop stop-color="#7455d7" stop-opacity="0" />
          <stop offset=".5" stop-color="#d1bfff" />
          <stop offset="1" stop-color="#9778f5" stop-opacity="0" />
        </linearGradient>
      </defs>
      <ellipse cx="290" cy="187" rx="220" ry="179" fill="url(#art-halo)" />
      <g stroke="#a98af6">
        <circle cx="290" cy="187" r="147" opacity=".25" />
        <circle cx="290" cy="187" r="112" opacity=".35" />
      </g>
      <ellipse cx="290" cy="187" rx="211" ry="69" transform="rotate(-27 290 187)" stroke="url(#art-ribbon)" stroke-width="1.5" />
      <circle cx="373" cy="66" r="4" fill="#d8c4ff" />
      <circle cx="380" cy="252" r="3" fill="#e0caff" />
      <g transform="translate(231 126)">
        <g class="orbit-tile">
          <rect x="-7" y="-7" width="132" height="132" rx="34" fill="#8165dc" fill-opacity=".07" stroke="#bc9bff" stroke-opacity=".3" />
          <rect width="118" height="118" rx="29" fill="url(#art-tile)" stroke="#e7d8ff" stroke-opacity=".5" />
          <path d="M59 29v41m-17-16 17 17 17-17M32 75v9a5 5 0 0 0 5 5h44a5 5 0 0 0 5-5v-9" stroke="#fff" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round" />
        </g>
      </g>
    </svg>
    <div class="art-copy motion-enter">
      <h2>{{ copy.heroTitle }}</h2>
      <p>{{ copy.heroDescription }}</p>
    </div>
  </aside>
</template>
