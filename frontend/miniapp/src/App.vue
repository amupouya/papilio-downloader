<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { PhInfo, PhLinkSimple, PhMagnifyingGlass, PhUsersThree } from '@phosphor-icons/vue'
import { brandStyle, type Locale } from './appearance/branding'
import { usePreview } from './appearance/preview'
import { createMiniAppAPI } from './downloads/api'
import type { Hit } from './downloads/contracts'
import DeliveryStatus from './downloads/DeliveryStatus.vue'
import LinkForm from './downloads/LinkForm.vue'
import { useRequests, useSearch } from './downloads/requests'
import SearchForm from './downloads/SearchForm.vue'
import { useSession } from './telegram/session'
import { useTelegram } from './telegram/web-app'
import BrandHeader from './ui/BrandHeader.vue'
import { copy } from './ui/copy'

const params = new URLSearchParams(window.location.search)
const botParam = params.get('bot_id')
const botId = botParam && /^[1-9][0-9]{0,18}$/.test(botParam) ? botParam : null
const { enabled: preview, brand: sampleBrand, previewLogo, previewLocale, previewTheme } = usePreview(params)
const api = !preview && botId ? createMiniAppAPI(botId) : undefined
const { webApp, theme, loading } = useTelegram(!preview, botId)
const { branding, logo, connected, connecting, issue, connect, token } = useSession(api)
const requests = useRequests(api, token)
const search = useSearch(api, token)
const { busy, membership, delivery, progress, rejected, issue: requestIssue } = requests
const { busy: searching, hits, issue: searchFailed } = search
const localeChoice = ref<Locale>(params.get('lang') === 'fa' || (!params.has('lang') && navigator.language.startsWith('fa')) ? 'fa' : 'en')
const locale = computed(() => preview && window.parent !== window ? previewLocale.value : localeChoice.value)
const words = computed(() => copy[locale.value])
const current = computed(() => preview ? sampleBrand.value : branding.value)
const brandName = computed(() => current.value.brand_name || words.value.app)
const themeStyle = computed(() => brandStyle(current.value, preview ? previewTheme.value : theme.value))
const active = ref<'links' | 'search'>('links')
const text = ref('')
const connectingToTelegram = computed(() => loading.value || connecting.value)

watch(webApp, telegram => {
  if (telegram?.initData) void connect(telegram.initData)
})

watch([locale, brandName], ([language, name]) => {
  document.documentElement.lang = language
  document.documentElement.dir = language === 'fa' ? 'rtl' : 'ltr'
  document.title = name
}, { immediate: true })

function toggleLanguage() {
  if (preview && window.parent !== window) {
    previewLocale.value = previewLocale.value === 'fa' ? 'en' : 'fa'
  } else {
    localeChoice.value = localeChoice.value === 'fa' ? 'en' : 'fa'
  }
}

function useHit(hit: Hit) {
  text.value = hit.url
  active.value = 'links'
}

function reconnect() {
  if (webApp.value?.initData) void connect(webApp.value.initData)
}
</script>

<template>
  <div class="canvas" :data-template="current.template" :data-preview="preview ? 'true' : undefined" :style="themeStyle">
    <div class="layout">
      <BrandHeader :name="brandName" :tagline="current.tagline" :logo="preview ? previewLogo : logo" :locale="locale"
        @language="toggleLanguage" />
      <main class="workspace">
        <nav class="mode-switch" :aria-label="words.app">
          <button type="button" :aria-pressed="active === 'links'" @click="active = 'links'">
            <PhLinkSimple :size="17" weight="bold" aria-hidden="true" /> {{ words.links }}
          </button>
          <button type="button" :aria-pressed="active === 'search'" @click="active = 'search'">
            <PhMagnifyingGlass :size="17" weight="bold" aria-hidden="true" /> {{ words.search }}
          </button>
        </nav>

        <div class="tool-card">
          <LinkForm v-show="active === 'links'" v-model="text" :copy="words" :disabled="!connected" :busy="busy"
            @submit="format => requests.submit(text.trim(), format)" />
          <SearchForm v-show="active === 'search'" :copy="words" :disabled="!connected" :busy="searching"
            :hits="hits" :failed="searchFailed" @search="search.find" @choose="useHit" @clear="search.clear" />
        </div>

        <Transition>
          <div v-if="!preview && (!connected || requestIssue)" class="notice" role="status">
            <PhInfo :size="19" aria-hidden="true" />
            <span>{{ issue ? words[issue] : requestIssue ? words[requestIssue] : connectingToTelegram ? words.starting : words.security }}</span>
            <button v-if="issue === 'unavailable' && webApp?.initData" class="quiet" type="button" @click="reconnect">
              {{ words.retry }}
            </button>
          </div>
        </Transition>

        <Transition>
          <section v-if="membership && !membership.allowed" class="notice membership" :aria-label="words.membership">
            <PhUsersThree :size="19" aria-hidden="true" />
            <div>
              <strong>{{ words.membership }}</strong>
              <ul v-if="membership.missing.length">
                <li v-for="channel in membership.missing" :key="channel.url">
                  <a :href="channel.url" target="_blank" rel="noopener noreferrer">{{ channel.title }}</a>
                </li>
              </ul>
              <button class="quiet" type="button" :disabled="busy" @click="requests.checkMembership">{{ words.verify }}</button>
            </div>
          </section>
        </Transition>

        <Transition>
          <DeliveryStatus v-if="delivery" :copy="words" :locale="locale" :delivery="delivery" :progress="progress" :rejected="rejected" />
        </Transition>
      </main>
    </div>
  </div>
</template>
