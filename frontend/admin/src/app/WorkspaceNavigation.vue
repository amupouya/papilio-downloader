<script setup lang="ts">
import { computed } from 'vue'
import { PhChartBar, PhChartLine, PhDownloadSimple, PhHardDrives, PhLinkSimple, PhListChecks, PhPaperPlaneTilt, PhShield, PhSignOut, PhUserCircle, PhUsers } from '@phosphor-icons/vue'
import type { Locale } from '../shared/preferences'
import UiButton from '../shared/ui/UiButton.vue'
import type { Section } from './workspace-route'

const props = defineProps<{ locale: Locale; section: Section; operatorName: string; loggingOut?: boolean }>()
const emit = defineEmits<{ logout: [] }>()
const copy = computed(() => props.locale === 'fa'
  ? { navigation: 'منوی مدیریت', workspace: 'فضای کاری', administration: 'مدیریت', overview: 'نمای کلی', users: 'کاربران', downloads: 'دانلودها', stats: 'آمار', bots: 'بات‌ها', storage: 'ذخیره‌سازی', tools: 'ابزار لینک', audit: 'رویدادها', account: 'حساب من', access: 'دسترسی', operator: 'مدیر', logout: 'خروج از حساب' }
  : { navigation: 'Admin navigation', workspace: 'Workspace', administration: 'Administration', overview: 'Overview', users: 'Users', downloads: 'Downloads', stats: 'Stats', bots: 'Bots', storage: 'Storage', tools: 'Link tools', audit: 'Audit', account: 'My account', access: 'Access', operator: 'Administrator', logout: 'Sign out' })
const groups = [
  { key: 'workspace', items: [
    { id: 'overview', icon: PhChartBar }, { id: 'downloads', icon: PhDownloadSimple }, { id: 'stats', icon: PhChartLine },
    { id: 'tools', icon: PhLinkSimple },
  ] },
  { key: 'administration', items: [
    { id: 'users', icon: PhUsers }, { id: 'bots', icon: PhPaperPlaneTilt },
    { id: 'storage', icon: PhHardDrives }, { id: 'audit', icon: PhListChecks }, { id: 'access', icon: PhShield },
  ] },
] as const
</script>

<template>
  <aside class="workspace-navigation">
    <nav class="workspace-links" :aria-label="copy.navigation">
      <div v-for="group in groups" :key="group.key" class="workspace-group">
        <p class="navigation-label">{{ copy[group.key] }}</p>
        <a v-for="item in group.items" :key="item.id" :href="'#/' + item.id" :aria-current="section === item.id ? 'page' : undefined">
          <component :is="item.icon" :size="17" aria-hidden="true" />
          <span>{{ copy[item.id] }}</span>
        </a>
      </div>
    </nav>
    <footer class="workspace-operator">
      <a href="#/account" class="operator-profile" :aria-label="copy.account" :aria-current="section === 'account' ? 'page' : undefined">
        <PhUserCircle :size="19" aria-hidden="true" />
        <div><small>{{ copy.operator }}</small><strong><bdi>{{ operatorName }}</bdi></strong></div>
      </a>
      <UiButton variant="secondary" :busy="loggingOut" :aria-label="copy.logout" :title="copy.logout" @click="emit('logout')">
        <template #icon><PhSignOut :size="16" class="directional-icon" aria-hidden="true" /></template>
      </UiButton>
    </footer>
  </aside>
</template>

<style scoped>
.workspace-navigation {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  position: sticky;
  inset-block-start: 3.45rem;
  align-self: start;
  min-block-size: calc(100svh - 3.45rem);
  min-inline-size: 0;
  padding: 1rem .7rem .8rem;
  border-inline-end: 1px solid var(--line);
  background: var(--surface);
}
.navigation-label { padding: .22rem .62rem .55rem; color: var(--muted); font-size: .75rem; font-weight: 650; }
.workspace-links { display: grid; gap: .95rem; }
.workspace-group { display: grid; gap: .17rem; }
.workspace-links a {
  display: flex;
  align-items: center;
  gap: .52rem;
  min-block-size: 2.15rem;
  padding: .32rem .62rem;
  border: 1px solid transparent;
  border-radius: 6px;
  color: var(--muted);
  font-size: .83rem;
  font-weight: 570;
  text-decoration: none;
  transition: background var(--motion-fast), color var(--motion-fast), border-color var(--motion-fast);
}
.workspace-links a:hover { background: var(--hover); color: var(--ink); }
.workspace-links a[aria-current='page'] { border-color: transparent; background: var(--accent-soft); color: var(--accent); font-weight: 670; }
.workspace-links a[aria-current='page'] svg { animation: icon-in var(--motion) var(--ease-out) both; }
.workspace-links a:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }
.workspace-operator { display: flex; align-items: center; justify-content: space-between; gap: .35rem; padding-block-start: .55rem; border-block-start: 1px solid var(--line); }
.workspace-operator .ui-button { padding-inline: .43rem; gap: 0; }
.operator-profile { display: flex; align-items: center; gap: .4rem; min-inline-size: 0; padding: .2rem .3rem; border-radius: 6px; font-size: .76rem; text-decoration: none; color: var(--ink); }
.operator-profile:hover, .operator-profile[aria-current='page'] { background: var(--accent-soft); color: var(--accent); }
.operator-profile div { min-inline-size: 0; }
.operator-profile svg, .operator-profile small { color: var(--muted); }
.operator-profile strong { display: block; font-weight: 620; overflow-wrap: anywhere; }
.operator-profile small { display: block; font-size: .65rem; }
@media (max-width: 760px) {
  .workspace-navigation { position: static; min-block-size: 0; gap: .45rem; padding: .46rem .65rem; border-inline-end: 0; border-block-end: 1px solid var(--line); }
  .navigation-label { display: none; }
  .workspace-links { gap: .3rem; }
  .workspace-group { grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); gap: .2rem; }
  .workspace-links a { justify-content: center; flex-direction: column; gap: .1rem; padding-inline: .15rem; font-size: .74rem; }
  .workspace-links svg { inline-size: 15px; block-size: 15px; }
  .workspace-operator { padding-block-start: .2rem; }
  .operator-profile small { display: none; }
}
</style>
