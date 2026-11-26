<script setup lang="ts">
import { PhDownloadSimple, PhPaperPlaneTilt, PhPulse } from '@phosphor-icons/vue'
import type { AuthCopy } from './locales'

defineProps<{ copy: AuthCopy }>()
const stageIcons = [PhDownloadSimple, PhPulse, PhPaperPlaneTilt]
</script>

<template>
  <aside class="download-art">
    <div class="art-label"><span></span>{{ copy.heroLabel }}</div>
    <svg class="orbit-art" viewBox="0 0 580 375" fill="none" aria-hidden="true" focusable="false">
      <defs>
        <pattern id="grid-dot" width="18" height="18" patternUnits="userSpaceOnUse">
          <circle cx="1" cy="1" r="1" fill="#a896f8" opacity=".16" />
        </pattern>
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
      <rect x="33" y="27" width="514" height="320" fill="url(#grid-dot)" />
      <ellipse cx="290" cy="187" rx="220" ry="179" fill="url(#art-halo)" />
      <g stroke="#a98af6">
        <circle cx="290" cy="187" r="147" opacity=".35" stroke-dasharray="2 6" />
        <circle cx="290" cy="187" r="112" opacity=".35" />
        <circle cx="290" cy="187" r="85" opacity=".23" />
        <path d="M73 187h434M290 20v334" stroke-dasharray="3 9" opacity=".2" />
      </g>
      <ellipse cx="290" cy="187" rx="211" ry="69" transform="rotate(-27 290 187)" stroke="url(#art-ribbon)" stroke-width="1.5" />
      <path d="M116 103h39m-18-12v25m286 145v26m-13-13h26M469 106h23m-11-11v23" stroke="#b093fa" stroke-opacity=".45" />
      <circle class="orbit-signal" cx="373" cy="66" r="4" fill="#d8c4ff" />
      <circle class="orbit-signal orbit-signal-late" cx="157" cy="245" r="5" fill="#a78afa" />
      <circle cx="380" cy="252" r="3" fill="#e0caff" />
      <circle cx="177" cy="130" r="2.5" fill="#ad90f2" />
      <g transform="translate(231 126)">
        <g class="orbit-tile">
          <rect x="-7" y="-7" width="132" height="132" rx="34" fill="#8165dc" fill-opacity=".07" stroke="#bc9bff" stroke-opacity=".3" />
          <rect width="118" height="118" rx="29" fill="url(#art-tile)" stroke="#e7d8ff" stroke-opacity=".5" />
          <path d="M59 29v41m-17-16 17 17 17-17M32 75v9a5 5 0 0 0 5 5h44a5 5 0 0 0 5-5v-9" stroke="#fff" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round" />
        </g>
      </g>
      <g transform="translate(98 197)">
        <g class="orbit-node">
          <rect width="55" height="55" rx="15" fill="#372765" stroke="#9277d8" stroke-opacity=".8" />
          <path d="M12 28h8l5-10 6 21 5-11h7" stroke="#dbcaff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" />
        </g>
      </g>
      <g transform="translate(423 122)">
        <g class="orbit-node orbit-signal-late">
          <rect width="58" height="58" rx="17" fill="#34245f" stroke="#b193f4" stroke-opacity=".7" />
          <path d="m16 28 26-11-9 25-6-11-11-3Zm11 3 15-14" stroke="#e9daff" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" />
        </g>
      </g>
    </svg>
    <div class="art-copy">
      <h2>{{ copy.heroTitle }}</h2>
      <p>{{ copy.heroDescription }}</p>
      <ol class="art-stages">
        <li v-for="(stage, index) in copy.stages" :key="stage">
          <component :is="stageIcons[index]" :size="16" weight="bold" aria-hidden="true" />
          <span>{{ stage }}</span>
        </li>
      </ol>
    </div>
  </aside>
</template>
