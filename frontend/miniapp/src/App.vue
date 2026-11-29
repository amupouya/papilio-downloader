<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { PhInfo, PhTelegramLogo, PhUsersThree } from '@phosphor-icons/vue'
import { brandStyle, type Theme } from './appearance/branding'
import { usePreview } from './appearance/preview'
import { createMiniAppAPI } from './downloads/api'
import type { Hit, Source } from './downloads/contracts'
import DeliveryStatus from './downloads/DeliveryStatus.vue'
import FormatSheet from './downloads/FormatSheet.vue'
import { useFormats } from './downloads/formats'
import LinkForm from './downloads/LinkForm.vue'
import { useRequests, useSearch } from './downloads/requests'
import SearchForm from './downloads/SearchForm.vue'
import SearchSources from './downloads/SearchSources.vue'
import { useSession } from './telegram/session'
import { isStandalone, telegramLaunch } from './telegram/launch'
import { colorTelegramChrome, useTelegram } from './telegram/web-app'
import BrandHeader from './ui/BrandHeader.vue'
import { copy } from './ui/copy'
import { localeKey, readLocale, type Locale } from './ui/locales'
import TaskNavigation from './ui/TaskNavigation.vue'

const params = new URLSearchParams(window.location.search)
const botParam = params.get('bot_id')
const botId = botParam && /^[1-9][0-9]{0,18}$/.test(botParam) ? botParam : null
const { enabled: preview, brand: sampleBrand, previewLogo, previewLocale, previewTheme } = usePreview(params)
const api = !preview && botId ? createMiniAppAPI(botId) : undefined
const standalone = isStandalone()
const launchUrl = preview ? undefined : telegramLaunch(params)
const { webApp, loading } = useTelegram(!preview && !standalone && botId !== null)
const theme = ref<Theme>('dark')
const colorScheme = computed(() => preview ? previewTheme.value : theme.value)
const { branding, logo, connected, connecting, issue, connect, token } = useSession(api)
const requests = useRequests(api, token)
const search = useSearch(api, token)
const { busy, membership, delivery, progress, rejected, cancelled, issue: requestIssue } = requests
const { busy: searching, hits, issue: searchFailed } = search
const localeChoice = ref<Locale>(
  readLocale(params.get('lang')) ?? readLocale(localStorage.getItem(localeKey)) ?? readLocale(navigator.language) ?? 'en',
)
const locale = computed(() => preview && window.parent !== window ? previewLocale.value : localeChoice.value)
const words = computed(() => copy[locale.value])
const current = computed(() => preview ? sampleBrand.value : branding.value)
const brandName = computed(() => current.value.brand_name || words.value.app)
const themeStyle = computed(() => brandStyle(current.value, colorScheme.value))
const active = ref<'links' | 'search'>('links')
const source = ref<Source>('youtube')
const text = ref('')
const formats = useFormats(api, token, text)
const { choice, inspection, preference, checking, saving, problem, saved } = formats
const connectingToTelegram = computed(() => loading.value || connecting.value)

watch(webApp, telegram => {
  if (telegram) void connect(telegram.initData)
})

watch([webApp, themeStyle], ([telegram, style]) => {
  const background = style['--background']
  document.documentElement.style.backgroundColor = background
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', background)
  if (telegram) colorTelegramChrome(telegram, background)
}, { immediate: true })

watch([locale, brandName], ([language, name]) => {
  document.documentElement.lang = language
  document.documentElement.dir = language === 'fa' ? 'rtl' : 'ltr'
  document.title = name
}, { immediate: true })

function setLanguage(language: Locale) {
  if (preview && window.parent !== window) {
    previewLocale.value = language
  } else {
    localeChoice.value = language
    if (!preview) localStorage.setItem(localeKey, language)
  }
}

function toggleTheme() {
  const preference = preview ? previewTheme : theme
  preference.value = preference.value === 'dark' ? 'light' : 'dark'
}

function openSource(selected: Source) {
  if (source.value !== selected) search.clear()
  source.value = selected
  active.value = 'search'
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
  <div class="canvas" :data-template="current.template" :data-preview="preview || undefined"
    :data-mode="webApp ? 'telegram' : standalone ? 'standalone' : 'browser'" :style="themeStyle">
    <div class="layout">
      <BrandHeader :name="brandName" :tagline="current.tagline" :logo="preview ? previewLogo : logo" :locale="locale"
        :theme="colorScheme" :theme-label="colorScheme === 'dark' ? words.lightTheme : words.darkTheme"
        :language-label="words.language" @language="setLanguage" @toggle-theme="toggleTheme" />
      <TaskNavigation v-if="current.template !== 'focus'" v-model="active" :copy="words" />
      <main class="workspace">
        <div class="tool-card">
          <LinkForm v-show="active === 'links'" v-model="text" :copy="words" :disabled="!connected" :busy="busy"
            @submit="requests.submit(text.trim(), choice)">
            <template #format>
              <FormatSheet v-model="choice" :copy="words" :locale="locale" :connected="connected"
                :inspection="inspection" :preference="preference" :checking="checking" :saving="saving"
                :problem="problem" :saved="saved" @inspect="formats.inspect" @preference="formats.loadPreference"
                @save="formats.savePreference" />
            </template>
          </LinkForm>
          <SearchForm v-show="active === 'search'" v-model="source" :copy="words" :disabled="!connected" :busy="searching"
            :hits="hits" :failed="searchFailed" @search="search.find" @choose="useHit" @clear="search.clear" />
        </div>

        <Transition>
          <div v-if="!preview && (!connected || requestIssue)" class="notice" role="status">
            <PhInfo :size="19" aria-hidden="true" />
            <span>{{ issue ? words[issue] : requestIssue ? words[requestIssue] : connectingToTelegram ? words.starting : words.security }}</span>
            <button v-if="issue === 'unavailable' && webApp?.initData" class="quiet" type="button" @click="reconnect">
              {{ words.retry }}
            </button>
            <a v-else-if="launchUrl && !webApp" class="telegram-launch" :href="launchUrl">
              <PhTelegramLogo :size="18" weight="fill" aria-hidden="true" />{{ words.openTelegram }}
            </a>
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

        <section v-if="active === 'links' && current.template === 'focus'" class="search-shortcuts">
          <h2>{{ words.quickSearch }}</h2>
          <SearchSources :label="words.quickSearch" :disabled="searching" @select="openSource" />
        </section>

        <Transition>
          <DeliveryStatus v-if="delivery" :copy="words" :locale="locale" :delivery="delivery" :progress="progress"
            :rejected="rejected" :cancelled="cancelled" :busy="busy" @cancel="requests.cancel" />
        </Transition>
      </main>
      <TaskNavigation v-if="current.template === 'focus'" v-model="active" :copy="words" />
    </div>
  </div>
</template>
