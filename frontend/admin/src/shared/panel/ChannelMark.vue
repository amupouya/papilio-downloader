<script setup lang="ts">
import { computed } from 'vue'
import type { Component } from 'vue'
import {
  PhBroadcast, PhGlobe, PhInstagramLogo, PhLinkSimple, PhPaperclip, PhPinterestLogo,
  PhQuestion, PhSoundcloudLogo, PhSpotifyLogo, PhThreadsLogo, PhTiktokLogo, PhXLogo, PhYoutubeLogo,
} from '@phosphor-icons/vue'

const props = defineProps<{ channel: string | null }>()
const marks = new Map<string, Component>([
  ['youtube', PhYoutubeLogo], ['instagram', PhInstagramLogo], ['x', PhXLogo],
  ['pinterest', PhPinterestLogo], ['soundcloud', PhSoundcloudLogo], ['spotify', PhSpotifyLogo],
  ['tiktok', PhTiktokLogo], ['threads', PhThreadsLogo], ['radiojavan', PhBroadcast],
  ['direct', PhLinkSimple], ['public-page', PhGlobe], ['ph', PhPaperclip],
])
const mark = computed(() => marks.get(props.channel ?? '') ?? PhQuestion)
</script>

<template>
  <span class="channel-mark channel-tone" :data-channel="channel ?? 'unknown'" aria-hidden="true">
    <component :is="mark" :size="16" weight="fill" />
  </span>
</template>

<style>
.channel-mark {
  display: inline-grid;
  flex: none;
  place-items: center;
  inline-size: var(--channel-mark-size, 1.8rem);
  block-size: var(--channel-mark-size, 1.8rem);
  border-radius: 28%;
  color: var(--channel-color, var(--muted));
  background: color-mix(in srgb, currentColor 10%, var(--surface));
  box-shadow: inset 0 0 0 1px color-mix(in srgb, currentColor 13%, transparent);
}
.channel-tone[data-channel='youtube'] { --channel-color: light-dark(#dc1937, #ff8294); }
.channel-tone[data-channel='instagram'] { --channel-color: light-dark(#b63782, #f39ccf); }
.channel-tone[data-channel='x'] { --channel-color: var(--ink); }
.channel-tone[data-channel='pinterest'] { --channel-color: light-dark(#bd133c, #ff8ca6); }
.channel-tone[data-channel='soundcloud'] { --channel-color: light-dark(#a84116, #ffae77); }
.channel-tone[data-channel='spotify'] { --channel-color: light-dark(#097445, #6bdda5); }
.channel-tone[data-channel='tiktok'] { --channel-color: light-dark(#087983, #83dce1); }
.channel-tone[data-channel='threads'] { --channel-color: light-dark(#202124, #f2f3f4); }
.channel-tone[data-channel='radiojavan'] { --channel-color: light-dark(#6351ae, #b9a7ff); }
.channel-tone[data-channel='direct'] { --channel-color: var(--accent); }
.channel-tone[data-channel='public-page'] { --channel-color: light-dark(#20736c, #70d6c4); }
.channel-tone[data-channel='ph'] { --channel-color: light-dark(#596a8e, #aebfe8); }
</style>
