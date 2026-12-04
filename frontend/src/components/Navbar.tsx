import { languageOptions, useLocale } from '../i18n'
import { Shield } from 'lucide-react'

type Page = 'home' | 'checker' | 'charges'

interface NavbarProps {
  currentPage: Page
  onNavigate: (page: Page) => void
}

export function Navbar({ currentPage, onNavigate }: NavbarProps) {
  const { t, language, setLanguage } = useLocale()
  return (
    <nav className="fixed top-0 left-0 right-0 z-50 bg-navy/95 backdrop-blur border-b border-white/10">
      <div className="max-w-6xl mx-auto px-3 py-1 sm:h-16 flex flex-wrap items-center justify-between gap-x-2">
        <button
          onClick={() => onNavigate('home')}
          className="flex items-center gap-2 group"
          aria-label={t("TrustLine home")}
        >
          <div className="w-8 h-8 rounded-lg bg-teal flex items-center justify-center">
            <Shield className="w-5 h-5 text-navy" aria-hidden="true" />
          </div>
          <span className="font-bold text-lg tracking-tight text-white group-hover:text-teal transition-colors">
            TrustLine
          </span>
        </button>

        <select aria-label={t('Language')} value={language} onChange={event => setLanguage(event.target.value)}
          className="order-1 sm:order-2 min-h-10 rounded-lg bg-navy text-teal border border-teal/40 px-2">
          {languageOptions.map(option => <option key={option.value} value={option.value}>
            {{ en: 'English', sn: 'ChiShona', nd: 'IsiNdebele' }[option.value]}
          </option>)}
        </select>
        <div className="order-2 sm:order-1 w-full sm:w-auto flex justify-between gap-1">
          <NavLink
            label={t("Home")}
            active={currentPage === 'home'}
            onClick={() => onNavigate('home')}
          />
          <NavLink
            label={t("Scam Checker")}
            active={currentPage === 'checker'}
            onClick={() => onNavigate('checker')}
          />
          <NavLink
            label={t("Charge Explainer")}
            active={currentPage === 'charges'}
            onClick={() => onNavigate('charges')}
          />
        </div>
      </div>
    </nav>
  )
}

function NavLink({
  label,
  active,
  onClick,
}: {
  label: string
  active: boolean
  onClick: () => void
}) {
  return (
    <button
      onClick={onClick}
      className={`px-1.5 sm:px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
        active
          ? 'bg-teal/15 text-teal'
          : 'text-white/70 hover:text-white hover:bg-white/8'
      }`}
      aria-current={active ? 'page' : undefined}
    >
      {label}
    </button>
  )
}
