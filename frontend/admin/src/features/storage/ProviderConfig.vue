<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { AdminHttpError } from '../../shared/http/admin'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import UiSelect from '../../shared/ui/UiSelect.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { ProvidersGateway, StorageProvider } from './providers'
import { providerCopy } from './provider-copy'

const props = defineProps<{ locale: Locale; record: StorageProvider; gateway: ProvidersGateway }>()
const emit = defineEmits<{ close: []; saved: [] }>()
const copy = computed(() => providerCopy[props.locale])
const options = ['auto', 'path', 'virtual'].map(value => ({ value, label: value }))
const draft = reactive({ bucket: '', endpoint: '', region: '', style: 'auto', access: '', secret: '', token: '' })
const ready = ref<boolean>()
const busy = ref(false)
const issue = ref<'forbidden' | 'rejected' | 'unavailable' | 'uncertain'>()
const controller = new AbortController()

async function load() {
  busy.value = true
  try {
    const result = await props.gateway.config(props.record.id, controller.signal)
    ready.value = result.keys
    Object.assign(draft, { bucket: result.bucket, endpoint: result.endpoint, region: result.region, style: result.style })
  } catch (error) {
    if (!controller.signal.aborted) issue.value = error instanceof AdminHttpError && error.status === 403 ? 'forbidden' : 'unavailable'
  } finally { busy.value = false }
}

async function save() {
  busy.value = true
  issue.value = undefined
  try {
    await props.gateway.saveConfig(props.record.id, {
      bucket: draft.bucket.trim(), endpoint_url: draft.endpoint.trim() || null, region_name: draft.region.trim() || null,
      addressing_style: draft.style, aws_access_key_id: draft.access, aws_secret_access_key: draft.secret, aws_session_token: draft.token || null,
    }, controller.signal)
    emit('saved')
  } catch (error) {
    if (!controller.signal.aborted) issue.value = error instanceof AdminHttpError && error.status < 500 ? 'rejected' : 'uncertain'
  } finally {
    draft.access = ''
    draft.secret = ''
    draft.token = ''
    busy.value = false
  }
}
onMounted(load)
onBeforeUnmount(() => controller.abort())
</script>

<template>
  <section class="panel-card motion-enter provider-config" aria-labelledby="s3-config-title">
    <header class="panel-card-header"><h2 id="s3-config-title">{{ copy.config }} · <bdi>{{ record.title }}</bdi></h2>
      <UiButton variant="secondary" :disabled="busy" @click="emit('close')">{{ copy.cancel }}</UiButton>
    </header>
    <p v-if="issue" class="panel-alert" role="alert">{{ copy[issue] }}</p>
    <p v-if="busy && ready === undefined" class="panel-message" role="status">{{ copy.loading }}</p>
    <template v-if="ready !== undefined">
      <p class="panel-message">{{ ready ? copy.present : copy.absent }} · {{ copy.safeHint }}</p>
      <form class="panel-toolbar" @submit.prevent="save">
        <UiTextField id="s3-bucket" v-model="draft.bucket" :label="copy.bucket" type="text" autocomplete="off" direction="ltr" />
        <UiTextField id="s3-endpoint" v-model="draft.endpoint" :label="copy.endpoint" type="url" autocomplete="off" direction="ltr" :required="false" />
        <UiTextField id="s3-region" v-model="draft.region" :label="copy.region" type="text" autocomplete="off" direction="ltr" :required="false" />
        <UiSelect v-model="draft.style" :label="copy.style" :options="options" :dir="locale === 'fa' ? 'rtl' : 'ltr'" />
        <UiTextField id="s3-access" v-model="draft.access" :label="copy.access" type="password" autocomplete="off" direction="ltr" />
        <UiTextField id="s3-secret" v-model="draft.secret" :label="copy.secret" type="password" autocomplete="off" direction="ltr" />
        <UiTextField id="s3-token" v-model="draft.token" :label="copy.token" type="password" autocomplete="off" direction="ltr" :required="false" />
        <UiButton type="submit" :busy="busy">{{ copy.save }}</UiButton>
      </form>
    </template>
  </section>
</template>

<style scoped>
.provider-config { margin-block: .6rem; }
.provider-config .panel-toolbar { margin: 0; padding: 0 .8rem .75rem; }
.provider-config .panel-toolbar > .field { inline-size: min(100%, 12rem); }
</style>
