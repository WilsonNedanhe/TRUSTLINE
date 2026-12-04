import { useLocale } from '../i18n'
import { Shield, AlertTriangle, CheckCircle, Zap, ArrowRight, Lock } from 'lucide-react'

interface LandingPageProps {
  onGetStarted: () => void
  onChargeExplainer: () => void
}

export function LandingPage({ onGetStarted, onChargeExplainer }: LandingPageProps) {
  const { t } = useLocale()
  return (
    <div className="min-h-screen">
      {/* Hero */}
      <section className="pt-32 pb-24 px-4">
        <div className="max-w-4xl mx-auto text-center space-y-8">
          <div className="inline-flex items-center gap-2 bg-teal/10 border border-teal/20 rounded-full px-4 py-2">
            <Shield className="w-4 h-4 text-teal" aria-hidden="true" />
            <span className="text-teal text-sm font-medium">{t("Powered by CAIMEx · Built for Zimbabwe")} </span>
          </div>

          <h1 className="text-4xl sm:text-5xl md:text-6xl font-bold leading-[1.15] tracking-tight">{t("Think before you trust.")} <span className="block mt-3 text-teal">{t("Protect what matters.")}</span>
          </h1>

          <p className="text-white/65 text-lg sm:text-xl max-w-2xl mx-auto leading-relaxed">{t("AI-powered fraud detection for Zimbabwe's mobile money users. Check suspicious messages instantly.")} </p>

          <button
            onClick={onGetStarted}
            className="inline-flex items-center gap-2 bg-teal text-navy font-bold px-8 py-4 rounded-xl text-lg hover:bg-teal/90 transition-colors shadow-lg shadow-teal/20 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal"
          >{t("Check a Message Now")} <ArrowRight className="w-5 h-5" aria-hidden="true" />
          </button>
        </div>
      </section>

      {/* Features */}
      <section className="py-24 px-4 bg-white/3">
        <div className="max-w-6xl mx-auto space-y-16">
          {/* Two product modules */}
          <div>
            <h2 className="text-3xl sm:text-4xl font-bold text-center mb-4">{t("Two products. One mission.")} </h2>
            <p className="text-white/60 text-center mb-12 max-w-2xl mx-auto">{t("TrustLine helps you stay safe and informed in Zimbabwe's mobile money ecosystem.")} </p>
            <div className="grid md:grid-cols-2 gap-6 max-w-4xl mx-auto">
              <ProductCard
                badge={t("Available Now")}
                badgeColor="bg-teal/10 text-teal border-teal/20"
                icon={<Shield className="w-8 h-8 text-teal" />}
                title={t("Scam Checker")}
                description={t("Paste a suspicious message and get an instant AI verdict. Know if it's safe before you act.")}
                cta={t("Check a Message")}
                onClick={onGetStarted}
              />
              <ProductCard
                badge={t("Available Now")}
                badgeColor="bg-teal/10 text-teal border-teal/20"
                icon={<Zap className="w-8 h-8 text-teal" />}
                title={t("Charge Explainer")}
                description={t("Understand every deduction on your mobile-money account. Exact-decimal verification against published tariffs.")}
                cta={t("Explain a Charge")}
                onClick={onChargeExplainer}
              />
            </div>
          </div>

          {/* Features grid */}
          <div>
            <h3 className="text-2xl sm:text-3xl font-bold text-center mb-10">{t("How the Scam Checker protects you")} </h3>
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
              <FeatureCard
                icon={<Zap className="w-6 h-6 text-teal" />}
                title={t("Instant AI Analysis")}
                description={t("Advanced AI examines the message for fraud patterns, urgent language, and suspicious requests in seconds.")}
              />
              <FeatureCard
                icon={<AlertTriangle className="w-6 h-6 text-amber" />}
                title={t("Clear Risk Verdict")}
                description={t("Every message receives a verdict (SCAM, LIKELY SCAM, UNCERTAIN, or LIKELY GENUINE) with explanation.")}
              />
              <FeatureCard
                icon={<Lock className="w-6 h-6 text-teal" />}
                title={t("Best-Effort Redaction")}
                description={t("Phone numbers and sensitive details are automatically redacted before analysis where patterns are recognized.")}
              />
              <FeatureCard
                icon={<CheckCircle className="w-6 h-6 text-teal" />}
                title={t("Practical Guidance")}
                description={t("Receive clear steps: who to contact (verified numbers only), evidence preservation, and safety advice.")}
              />
              <FeatureCard
                icon={<Shield className="w-6 h-6 text-teal" />}
                title={t("Prompt-Injection Protection")}
                description={t("Detects when scammers embed hidden instructions. Cannot guarantee all malicious attempts are neutralized.")}
              />
              <FeatureCard
                icon={<Zap className="w-6 h-6 text-amber" />}
                title={t("Shona & Ndebele Support")}
                description={t("Receive your safety verdict in English, Shona, or Ndebele — your choice.")}
              />
            </div>
          </div>
        </div>
      </section>

      {/* Verdicts */}
      <section className="py-24 px-4">
        <div className="max-w-4xl mx-auto">
          <h2 className="text-2xl sm:text-3xl font-bold text-center mb-4">{t("Four clear verdicts")} </h2>
          <p className="text-white/60 text-center mb-12 max-w-xl mx-auto">{t("No jargon — a verdict you can act on, with the nuance to match reality.")} </p>
          <div className="grid sm:grid-cols-2 gap-4">
            <VerdictExample
              label={t("SCAM")}
              color="bg-danger/10 border-danger/30 text-danger"
              dot="bg-danger"
              description={t("Clear evidence of a fraud attempt. Do not comply. Preserve the message as evidence.")}
            />
            <VerdictExample
              label={t("LIKELY SCAM")}
              color="bg-amber/10 border-amber/30 text-amber"
              dot="bg-amber"
              description={t("Strong warning signs. Treat with extreme caution and verify independently.")}
            />
            <VerdictExample
              label={t("UNCERTAIN")}
              color="bg-white/5 border-white/20 text-white/70"
              dot="bg-white/40"
              description={t("Insufficient information to decide. Verify directly with your provider before acting.")}
            />
            <VerdictExample
              label={t("LIKELY GENUINE")}
              color="bg-teal/10 border-teal/30 text-teal"
              dot="bg-teal"
              description={t("Appears legitimate based on the message text. AI analysis cannot guarantee authenticity.")}
            />
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-24 px-4 bg-white/3">
        <div className="max-w-2xl mx-auto text-center space-y-6">
          <h2 className="text-3xl sm:text-4xl font-bold">{t("Received a suspicious message?")} </h2>
          <p className="text-white/65 text-lg">{t("Don't guess. Check it now — it takes seconds.")} </p>
          <button
            onClick={onGetStarted}
            className="inline-flex items-center gap-2 bg-teal text-navy font-bold px-8 py-4 rounded-xl text-lg hover:bg-teal/90 transition-colors shadow-lg shadow-teal/20"
          >{t("Check a Message")} <ArrowRight className="w-5 h-5" aria-hidden="true" />
          </button>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-12 px-4 border-t border-white/10">
        <div className="max-w-6xl mx-auto space-y-4">
          <div className="flex flex-col sm:flex-row justify-between items-center gap-4 text-white/40 text-sm">
            <div className="flex items-center gap-2">
              <Shield className="w-4 h-4" aria-hidden="true" />
              <span>{t("TrustLine ©")} {new Date().getFullYear()}</span>
            </div>
            <span className="text-center sm:text-right">{t("AI-powered safety aid. Not professional advice or a guarantee.")} </span>
          </div>
          <p className="text-white/30 text-xs text-center max-w-3xl mx-auto leading-relaxed">{t("TrustLine analyzes message text for fraud patterns but cannot verify sender identity, guarantee detection of all scams, or ensure complete redaction of sensitive information. Always verify independently with your mobile-money provider.")} </p>
        </div>
      </footer>
    </div>
  )
}

function FeatureCard({
  icon,
  title,
  description,
}: {
  icon: React.ReactNode
  title: string
  description: string
}) {
  return (
    <div className="bg-white/5 border border-white/10 rounded-xl p-6 hover:border-teal/30 transition-colors">
      <div className="mb-4">{icon}</div>
      <h3 className="font-semibold text-white mb-2">{title}</h3>
      <p className="text-white/60 text-sm leading-relaxed">{description}</p>
    </div>
  )
}

function ProductCard({
  badge,
  badgeColor,
  icon,
  title,
  description,
  cta,
  onClick,
}: {
  badge: string
  badgeColor: string
  icon: React.ReactNode
  title: string
  description: string
  cta: string | null
  onClick: (() => void) | null
}) {
  return (
    <div className="bg-white/5 border border-white/12 rounded-2xl p-8 space-y-6 hover:border-teal/30 transition-colors">
      <div className="flex items-start justify-between">
        <div className="w-14 h-14 rounded-xl bg-white/8 flex items-center justify-center">
          {icon}
        </div>
        <span className={`text-xs font-semibold tracking-wide px-3 py-1.5 rounded-full border ${badgeColor}`}>
          {badge}
        </span>
      </div>
      <div>
        <h3 className="text-xl font-bold text-white mb-3">{title}</h3>
        <p className="text-white/60 leading-relaxed">{description}</p>
      </div>
      {cta && onClick && (
        <button
          onClick={onClick}
          className="w-full bg-teal text-navy font-bold px-6 py-3 rounded-xl hover:bg-teal/90 transition-colors"
        >
          {cta}
        </button>
      )}
    </div>
  )
}

function VerdictExample({
  label,
  color,
  dot,
  description,
}: {
  label: string
  color: string
  dot: string
  description: string
}) {
  return (
    <div className={`border rounded-xl p-5 ${color}`}>
      <div className="flex items-center gap-3 mb-2">
        <span className={`w-3 h-3 rounded-full ${dot}`} aria-hidden="true" />
        <span className="font-bold text-sm tracking-wide">{label}</span>
      </div>
      <p className="text-sm opacity-80">{description}</p>
    </div>
  )
}
