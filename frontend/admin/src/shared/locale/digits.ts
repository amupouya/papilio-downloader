import type { Locale } from '../preferences'

const persianDigits = '۰۱۲۳۴۵۶۷۸۹'
const arabicDigits = '٠١٢٣٤٥٦٧٨٩'

export function asciiDigits(value: string): string {
  return value.replace(/[۰-۹٠-٩]/g, digit => {
    const persianIndex = persianDigits.indexOf(digit)
    return String(persianIndex >= 0 ? persianIndex : arabicDigits.indexOf(digit))
  })
}

export function localizeDigits(value: string, locale: Locale): string {
  const ascii = asciiDigits(value)
  return locale === 'fa' ? ascii.replace(/[0-9]/g, digit => persianDigits[Number(digit)] ?? digit) : ascii
}
