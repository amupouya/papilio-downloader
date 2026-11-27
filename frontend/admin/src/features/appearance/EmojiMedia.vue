<script setup lang="ts">
import { computed, ref, useTemplateRef, watch } from 'vue'
import { usePreviewURL } from './preview-url'
import { decodeTGS } from './tgs'

const props = defineProps<{ media: Blob; label: string; size: number; interactive?: boolean }>()
const emit = defineEmits<{ unavailable: [] }>()
const host = useTemplateRef<HTMLElement>('animation')
const url = usePreviewURL(computed(() => props.media))
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches
const failed = ref(false)
const loaded = ref(false)
const vector = computed(() => props.media.type === 'application/x-tgsticker')
watch(failed, value => { if (value) emit('unavailable') })

watch([() => props.media, host], ([file, stage], _, cleanup) => {
  failed.value = false
  loaded.value = false
  if (!stage || file.type !== 'application/x-tgsticker') return

  let disposed = false
  let dispose: (() => void) | undefined
  cleanup(() => {
    disposed = true
    dispose?.()
  })

  void Promise.all([decodeTGS(file), import('lottie-web/build/player/lottie_light.min.js')])
    .then(([data, { default: player }]) => {
      if (disposed) return
      const animation = player.loadAnimation({
        container: stage, renderer: 'svg', loop: !reduce, autoplay: !reduce, animationData: data,
      })
      dispose = () => animation.destroy()
      animation.addEventListener('DOMLoaded', () => {
        if (reduce) animation.goToAndStop(0, true)
        loaded.value = true
      })
      animation.addEventListener('data_failed', () => { failed.value = true })
    })
    .catch(() => { if (!disposed) failed.value = true })
}, { flush: 'post' })
</script>

<template>
  <span
    v-if="vector" v-show="!failed" ref="animation" class="emoji-media" role="img"
    :aria-label="label" :aria-busy="!loaded" :style="{ width: size + 'px', height: size + 'px' }"
  ></span>
  <video
    v-else-if="media.type === 'video/webm'" v-show="!failed" class="emoji-media" :src="url" :aria-label="label"
    :width="size" :height="size" muted playsinline loop :autoplay="!reduce" :controls="reduce && interactive"
    preload="auto" @error="failed = true"
  ></video>
  <img v-else v-show="!failed" class="emoji-media" :src="url" :alt="label" :width="size" :height="size" @error="failed = true">
  <slot v-if="failed" />
</template>
