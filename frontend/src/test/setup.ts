import '@testing-library/jest-dom'
import { beforeEach } from 'vitest'
import { setLanguage } from '../i18n'

beforeEach(() => { setLanguage('en'); localStorage.removeItem('trustline.language') })

// jsdom has no layout engine. Result cards scroll into view in a real browser.
Element.prototype.scrollIntoView ??= () => {}
