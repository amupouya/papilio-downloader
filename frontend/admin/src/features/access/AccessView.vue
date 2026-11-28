<script setup lang="ts">
import { computed, onMounted, ref, shallowRef, useTemplateRef } from 'vue'
import { PhKey, PhShield, PhUsers } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import type { AccessGateway, Definition } from './api'
import { accessCopy } from './locales'
import DefinitionList from './DefinitionList.vue'
import OperatorList from './OperatorList.vue'
import RolePermissions from './RolePermissions.vue'
import './access.css'

const props = defineProps<{ locale: Locale; gateway: AccessGateway }>()
const copy = computed(() => accessCopy[props.locale])
const heading = useTemplateRef('heading')
const tabs = [
  { key: 'operators', icon: PhUsers }, { key: 'roles', icon: PhShield }, { key: 'scopes', icon: PhKey },
] as const
const section = ref<typeof tabs[number]['key']>('operators')
const role = shallowRef<Definition>()
onMounted(() => heading.value?.focus())
</script>

<template>
  <main class="panel-page motion-enter" aria-labelledby="access-title">
    <header class="panel-heading"><div><h1 id="access-title" ref="heading" tabindex="-1">{{ copy.title }}</h1><p>{{ copy.intro }}</p></div></header>
    <div class="access-tabs" role="group" :aria-label="copy.title">
      <UiButton v-for="tab in tabs" :key="tab.key" variant="secondary" :aria-pressed="section === tab.key" @click="section = tab.key; role = undefined">
        <template #icon><component :is="tab.icon" :size="15" aria-hidden="true" /></template>{{ copy[tab.key] }}
      </UiButton>
    </div>
    <OperatorList v-if="section === 'operators'" :locale="locale" :gateway="gateway" />
    <template v-else>
      <DefinitionList :key="section" class="access-section" :kind="section" :gateway="gateway[section]" :locale="locale" @permissions="role = $event" />
      <RolePermissions v-if="role" :key="role.id" :role="role" :gateway="gateway" :locale="locale" @close="role = undefined" />
    </template>
  </main>
</template>
