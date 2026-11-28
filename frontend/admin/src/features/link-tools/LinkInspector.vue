<script setup lang="ts">
import { computed, onBeforeUnmount, ref, shallowRef } from 'vue'
import { PhLinkSimple } from '@phosphor-icons/vue'
import { AdminHttpError } from '../../shared/http/admin'
import ChannelMark from '../../shared/panel/ChannelMark.vue'
import { channelName } from '../../shared/panel/format'
import type { Locale } from '../../shared/preferences'
import CopyValue from '../../shared/ui/CopyValue.vue'
import UiButton from '../../shared/ui/UiButton.vue'
import UiSelect from '../../shared/ui/UiSelect.vue'
import type { LinkMatch, LinkToolsGateway } from './api'

const props = defineProps<{ locale: Locale; gateway: LinkToolsGateway }>()
const copy = computed(() => props.locale === 'fa' ? {
  title: 'تشخیص لینک', mode: 'نوع ورودی', single: 'یک لینک', text: 'متن چندلینکی', run: 'بررسی', output: 'نتیجهٔ تشخیص',
  empty: 'لینکی در متن پیدا نشد.', invalid: 'ورودی برای بررسی معتبر نیست.', forbidden: 'دسترسی بررسی لینک را نداری.',
  unavailable: 'بررسی لینک ممکن نشد.', id: 'کپی شناسه', owner: 'مالک', member: 'عضو', variant: 'نوع لینک کوتاه',
  hint: 'فقط نوع لینک تشخیص داده می‌شود. دانلودی شروع نمی‌شود.',
} : {
  title: 'Link inspector', mode: 'Input mode', single: 'One link', text: 'Text with links', run: 'Inspect', output: 'Inspection results',
  empty: 'No links found in the text.', invalid: 'Enter valid input to inspect.', forbidden: 'You do not have access to link inspection.',
  unavailable: 'Could not inspect the input.', id: 'Copy identifier', owner: 'Owner', member: 'Member', variant: 'Short link type',
  hint: 'Classifies links without starting a download.',
})
const options = computed(() => [{ value: 'single', label: copy.value.single }, { value: 'text', label: copy.value.text }])
const mode = ref('single')
const input = ref('')
const rows = shallowRef<LinkMatch[]>()
const issue = ref<'invalid' | 'forbidden' | 'unavailable'>()
const busy = ref(false)
const controller = new AbortController()
onBeforeUnmount(() => controller.abort())

async function inspect() {
  issue.value = undefined
  rows.value = undefined
  busy.value = true
  try {
    rows.value = mode.value === 'single' ? await props.gateway.inspect(input.value.trim(), controller.signal)
      : await props.gateway.scan(input.value, controller.signal)
  } catch (error) {
    const status = error instanceof AdminHttpError ? error.status : undefined
    if (!controller.signal.aborted) issue.value = status === 422 ? 'invalid' : status === 403 ? 'forbidden' : 'unavailable'
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="panel-card" aria-labelledby="link-inspector">
    <header class="panel-card-header"><h2 id="link-inspector"><PhLinkSimple :size="17" aria-hidden="true" /> {{ copy.title }}</h2></header>
    <form class="tool-form" @submit.prevent="inspect">
      <p class="panel-muted">{{ copy.hint }}</p>
      <UiSelect v-model="mode" :disabled="busy" :label="copy.mode" :options="options" :dir="locale === 'fa' ? 'rtl' : 'ltr'" />
      <div class="field">
        <label for="link-tool-input">{{ mode === 'single' ? copy.single : copy.text }}</label>
        <textarea id="link-tool-input" v-model="input" class="control tool-text" dir="auto" :rows="mode === 'single' ? 2 : 5" :disabled="busy" required spellcheck="false" />
      </div>
      <UiButton type="submit" :busy="busy" :disabled="!input.trim()">{{ copy.run }}</UiButton>
    </form>
    <p v-if="issue" role="alert" class="panel-alert">{{ copy[issue] }}</p>
    <p v-else-if="rows && !rows.length" class="panel-message">{{ copy.empty }}</p>
    <ol v-else-if="rows" class="tool-results" :aria-label="copy.output">
      <li v-for="row in rows" :key="row.offset" class="motion-enter">
        <template v-if="row.target">
          <ChannelMark :channel="row.target.channel" />
          <strong><bdi>{{ channelName(row.target.channel, locale) }}</bdi></strong>
          <span class="panel-pill"><bdi>{{ row.target.operation }}</bdi></span>
          <CopyValue v-if="row.target.identity" :value="row.target.identity" :label="copy.id" :locale="locale" />
          <small v-if="row.target.owner">{{ copy.owner }} <bdi>{{ row.target.owner }}</bdi></small>
          <small v-if="row.target.member">{{ copy.member }} <bdi>{{ row.target.member }}</bdi></small>
          <small v-if="row.target.variant">{{ copy.variant }} <bdi>{{ row.target.variant }}</bdi></small>
        </template>
        <small v-else><bdi>{{ row.error ?? copy.invalid }}</bdi></small>
      </li>
    </ol>
  </section>
</template>

<style scoped>
.tool-form { display: grid; gap: .65rem; padding: .8rem; }
.tool-form .ui-button, .tool-form .select-trigger { justify-self: start; }
.tool-text { inline-size: 100%; min-block-size: 3.5rem; resize: vertical; padding: .45rem .55rem; font: inherit; }
.tool-results { display: grid; gap: .3rem; list-style: none; padding: .4rem .8rem .8rem; margin: 0; }
.tool-results li { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem; padding: .45rem; border-radius: 7px; background: var(--field); font-size: .8rem; }
</style>
