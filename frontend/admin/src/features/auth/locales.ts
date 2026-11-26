import type { Locale } from '../../shared/preferences'

const en = {
  title: 'Sign in',
  introduction: 'Enter your administrator credentials to continue.',
  mobile: 'Mobile number',
  mobileHint: 'Use the mobile number registered for your administrator account.',
  password: 'Password',
  showPassword: 'Show password',
  hidePassword: 'Hide password',
  submit: 'Sign in to panel',
  submitting: 'Signing in…',
  access: 'Administrator access only',
  mobileRequired: 'Enter your mobile number.',
  mobileInvalid: 'Enter an 11-digit mobile number starting with 09.',
  passwordRequired: 'Enter your password.',
  passwordInvalid: 'Use between 8 and 72 characters.',
  rejected: 'The mobile number or password is incorrect.',
  invalid: 'Check your mobile number and password and try again.',
  unavailable: 'Could not connect to the backend. Try again in a moment.',
  expired: 'Your session expired. Sign in again to continue.',
  logoutUnconfirmed: 'You signed out on this device. The server session could not be closed.',
  heroTitle: 'Every download. One place.',
  heroDescription: 'A control panel for your sources, download queues, and Telegram delivery.',
}

export const authCopy = {
  en,
  fa: {
    title: 'ورود به پنل',
    introduction: 'برای ادامه، اطلاعات حساب مدیریت را وارد کنید.',
    mobile: 'شماره موبایل',
    mobileHint: 'شماره‌ای رو وارد کنید که برای حساب مدیر ثبت شده.',
    password: 'رمز عبور',
    showPassword: 'نمایش رمز عبور',
    hidePassword: 'پنهان کردن رمز عبور',
    submit: 'ورود به پنل',
    submitting: 'در حال ورود…',
    access: 'فقط برای مدیران',
    mobileRequired: 'شماره موبایل را وارد کنید.',
    mobileInvalid: 'شماره موبایل باید ۱۱ رقمی باشد و با ۰۹ شروع شود.',
    passwordRequired: 'رمز عبور را وارد کنید.',
    passwordInvalid: 'رمز عبور باید بین ۸ تا ۷۲ کاراکتر باشد.',
    rejected: 'شماره موبایل یا رمز عبور درست نیست.',
    invalid: 'شماره موبایل و رمز عبور را بررسی کنید و دوباره تلاش کنید.',
    unavailable: 'ارتباط با بک‌اند برقرار نشد. کمی بعد دوباره تلاش کنید.',
    expired: 'نشست شما منقضی شده. برای ادامه دوباره وارد شوید.',
    logoutUnconfirmed: 'از این دستگاه خارج شدید، اما بستن نشست روی سرور تأیید نشد.',
    heroTitle: 'همهٔ دانلودها، یک‌جا.',
    heroDescription: 'منابع دانلود، صف پردازش و تحویل تلگرام را از یک پنل مدیریت کنید.',
  },
} satisfies Record<Locale, typeof en>

export type AuthCopy = typeof en
