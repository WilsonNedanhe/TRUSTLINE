import { useSyncExternalStore } from 'react'
import type { Language } from './types/api'
import en from './locales/en.json'
import sn from './locales/sn.json'
import nd from './locales/nd.json'

const resources: Record<Language, Record<keyof typeof en, string>> = { en, sn, nd }
const preferenceKey = 'trustline.language'
export const languageOptions = [
  { value: 'en', label: 'English' }, { value: 'sn', label: 'Shona' }, { value: 'nd', label: 'Ndebele' },
] as const

function supported(value: unknown): Language {
  return value === 'sn' || value === 'nd' ? value : 'en'
}

export function readLanguage(): Language {
  try { return supported(localStorage.getItem(preferenceKey)) } catch { return 'en' }
}

let current = readLanguage()
const listeners = new Set<() => void>()

export function setLanguage(value: string) {
  current = supported(value)
  try { localStorage.setItem(preferenceKey, current) } catch { /* Preference still works in memory. */ }
  document.documentElement.lang = current
  listeners.forEach(listener => listener())
}

function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => { listeners.delete(listener) }
}

export function translate(language: Language, key: string, values: Record<string, string | number> = {}) {
  const table: Record<string, string> = resources[language]
  const english: Record<string, string> = en
  const template = Object.hasOwn(table, key) ? table[key] : Object.hasOwn(english, key) ? english[key] : key
  return template.replace(/\{(\w+)\}/g, (token, name: string) =>
    Object.hasOwn(values, name) ? String(values[name]) : token)
}

export function displayError(language: Language, message: string) {
  if (language === 'en') return message
  if (/too many requests/i.test(message)) return translate(language, 'Too many requests. Try again shortly.')
  if (/recently|duplicate/i.test(message)) return translate(language, 'This message was recently submitted. Try again later.')
  return translate(language, Object.hasOwn(en, message) ? message : 'Check your entries and try again.')
}

export function useLocale() {
  const language = useSyncExternalStore(subscribe, () => current, () => 'en' as const)
  return { language, setLanguage, t: (key: string, values?: Record<string, string | number>) => translate(language, key, values) }
}

