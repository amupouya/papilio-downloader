<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import MarkdownIt from 'markdown-it'
import type { AppearanceCopy } from './locales'
import type { MessageDraft } from './message-draft'

const parser = new MarkdownIt('commonmark', { html: false, breaks: true, maxNesting: 16 })
  .enable(['strikethrough', 'table'])
const validateLink = parser.validateLink.bind(parser)
const customEmoji = /^tg:\/\/emoji\?id=[1-9][0-9]{0,19}$/
parser.validateLink = url => customEmoji.test(url) || (/^https?:\/\//i.test(url) && validateLink(url))
parser.renderer.rules.image = (tokens, index) => parser.utils.escapeHtml(tokens[index]?.content ?? '')
parser.renderer.rules.link_open = (tokens, index, options, _env, renderer) => {
  const href = tokens[index]?.attrGet('href')
  if (typeof href === 'string' && customEmoji.test(href)) return '<a>'
  tokens[index]?.attrSet('target', '_blank')
  tokens[index]?.attrSet('rel', 'noopener noreferrer')
  return renderer.renderToken(tokens, index, options)
}

const props = defineProps<{
  botName: string; draft: MessageDraft; imageUrl?: string; imageUnavailable?: boolean;
  fallback: string; copy: AppearanceCopy
}>()
const imageError = ref(false)
watch(() => props.imageUrl, () => { imageError.value = false })
const markup = computed(() => props.draft.format === 'markdown' ? parser.render(props.draft.source) : '')
</script>

<template>
  <section class="message-preview" :aria-label="copy.messagePreview">
    <header class="message-preview-header">
      <h3>{{ copy.messagePreview }}</h3>
      <small lang="en">Telegram</small>
    </header>
    <div class="message-preview-body">
      <div class="message-bubble">
        <strong class="message-sender"><bdi>{{ botName }}</bdi></strong>
        <img v-if="imageUrl && !imageError" :key="imageUrl" class="appearance-image" :src="imageUrl"
          alt="" loading="lazy" referrerpolicy="no-referrer" @error="imageError = true"
        >
        <p v-else-if="imageError || imageUnavailable" class="appearance-muted">{{ copy.imageUnavailable }}</p>
        <p v-if="!draft.source" class="appearance-muted">{{ fallback }}</p>
        <div v-else-if="draft.format === 'markdown'" class="message-prose" dir="auto" v-html="markup"></div>
        <p v-else class="message-prose message-plain" dir="auto">{{ draft.source }}</p>
      </div>
    </div>
  </section>
</template>
