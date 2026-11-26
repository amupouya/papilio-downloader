<script setup lang="ts">
import { computed, nextTick, ref, useTemplateRef } from 'vue'
import { PhArrowRight, PhDeviceMobile, PhEye, PhEyeSlash, PhLockSimple, PhWarningCircle } from '@phosphor-icons/vue'
import UiButton from '../../shared/ui/UiButton.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { AuthCopy } from './locales'
import type { SignInInput } from './api'

const props = defineProps<{ copy: AuthCopy; busy: boolean; notice?: string }>()
const emit = defineEmits<{ submit: [input: SignInInput]; edit: [] }>()
const mobile = ref('')
const password = ref('')
const visiblePassword = ref(false)
const mobileError = ref<'mobileRequired' | 'mobileInvalid'>()
const passwordError = ref<'passwordRequired' | 'passwordInvalid'>()
const mobileInput = useTemplateRef('mobileInput')
const passwordInput = useTemplateRef('passwordInput')
const revealLabel = computed(() => visiblePassword.value ? props.copy.hidePassword : props.copy.showPassword)

function asciiMobile(value: string): string {
  return value.replace(/[\s-]+/g, '').replace(/[۰-۹٠-٩]/g, (digit) => String(digit.charCodeAt(0) & 0x0f))
}

async function submit() {
  if (props.busy) return
  const normalizedMobile = asciiMobile(mobile.value)
  mobileError.value = !normalizedMobile ? 'mobileRequired' : /^09\d{9}$/.test(normalizedMobile) ? undefined : 'mobileInvalid'
  const passwordLength = Array.from(password.value).length
  passwordError.value = passwordLength === 0 ? 'passwordRequired' : passwordLength < 8 || passwordLength > 72 ? 'passwordInvalid' : undefined

  if (mobileError.value || passwordError.value) {
    await nextTick()
    if (mobileError.value) mobileInput.value?.focus()
    else passwordInput.value?.focus()
  } else {
    emit('submit', { mobile: normalizedMobile, password: password.value })
  }
}
</script>

<template>
  <div class="auth-content">
    <div class="console-tag"><span></span>{{ copy.console }}</div>
    <header class="auth-heading">
      <h1 id="auth-title">{{ copy.title }}</h1>
      <p>{{ copy.introduction }}</p>
    </header>

    <form class="sign-in-form" novalidate :aria-busy="busy" @submit.prevent="submit">
      <UiTextField
        id="mobile" ref="mobileInput" v-model="mobile" :label="copy.mobile" type="tel"
        autocomplete="username" inputmode="tel" direction="ltr" :placeholder="copy.mobileExample"
        :error="mobileError && copy[mobileError]" :disabled="busy"
        @update:model-value="mobileError = undefined; emit('edit')"
      >
        <template #icon><PhDeviceMobile :size="20" /></template>
      </UiTextField>

      <UiTextField
        id="password" ref="passwordInput" v-model="password" :label="copy.password"
        :type="visiblePassword ? 'text' : 'password'" autocomplete="current-password"
        :placeholder="copy.passwordExample" :error="passwordError && copy[passwordError]" :disabled="busy"
        @update:model-value="passwordError = undefined; emit('edit')"
      >
        <template #icon><PhLockSimple :size="19" /></template>
        <template #trailing>
          <button type="button" class="reveal-button" :aria-label="revealLabel" aria-controls="password"
            :aria-pressed="visiblePassword" :disabled="busy" @click="visiblePassword = !visiblePassword">
            <component :is="visiblePassword ? PhEyeSlash : PhEye" :size="19" aria-hidden="true" />
          </button>
        </template>
      </UiTextField>

      <Transition name="feedback">
        <p v-if="notice" class="auth-notice" role="alert"><PhWarningCircle :size="19" aria-hidden="true" /> {{ notice }}</p>
      </Transition>

      <UiButton type="submit" :busy="busy">
        <template #icon><PhArrowRight class="directional-icon" :size="18" weight="bold" aria-hidden="true" /></template>
        {{ busy ? copy.submitting : copy.submit }}
      </UiButton>
    </form>
  </div>
</template>
