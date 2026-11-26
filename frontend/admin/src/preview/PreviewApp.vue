<script setup lang="ts">
import { PhFlask } from '@phosphor-icons/vue'
import SiteFrame from '../app/SiteFrame.vue'
import WorkspaceView from '../app/WorkspaceView.vue'
import { sampleBots } from './bots'

const empty = new URLSearchParams(location.search).has('empty')
const gateway = sampleBots(empty)
</script>

<template>
  <SiteFrame v-slot="{ locale }">
    <aside class="preview-note">
      <PhFlask :size="19" weight="duotone" aria-hidden="true" />
      <p v-if="locale === 'fa'">
        پیش‌نمایش با دادهٔ نمونه. برای امتحان فرم ثبت از <bdi dir="ltr"><code>123456789:preview-token</code></bdi> استفاده کن.
      </p>
      <p v-else>
        Preview with sample data. Try <bdi dir="ltr"><code>123456789:preview-token</code></bdi> in the registration form.
      </p>
    </aside>
    <WorkspaceView :locale="locale" :gateway="gateway" :operator-name="locale === 'fa' ? 'مدیر آزمایشی' : 'Demo Operator'" demo />
  </SiteFrame>
</template>

<style scoped>
.preview-note {
  display: flex;
  gap: .5rem;
  align-items: center;
  max-inline-size: 76rem;
  margin: 0 auto 1rem;
  padding: .7rem .9rem;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--accent-soft);
  color: var(--accent);
  font-size: .81rem;
  line-height: 1.65;
}
.preview-note code { overflow-wrap: anywhere; }
</style>
