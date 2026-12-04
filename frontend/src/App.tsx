import { useState } from 'react'
import { useLocale } from './i18n'
import { Navbar } from './components/Navbar'
import { LandingPage } from './components/LandingPage'
import { ScamChecker } from './components/ScamChecker'
import { ChargeExplainer } from './components/ChargeExplainer'

type Page = 'home' | 'checker' | 'charges'

export default function App() {
  const { language, t } = useLocale()
  const [page, setPage] = useState<Page>('home')

  return (
    <>
      <Navbar currentPage={page} onNavigate={setPage} />
      <main>
        {page === 'home' ? (
          <LandingPage
            onGetStarted={() => setPage('checker')}
            onChargeExplainer={() => setPage('charges')}
          />
        ) : page === 'checker' ? (
          <ScamChecker />
        ) : (
          <ChargeExplainer />
        )}
      </main>
      {language !== 'en' && <footer className="px-4 py-4 text-center text-sm text-white/70">{t('Machine translation awaiting speaker review.')}</footer>}
    </>
  )
}
