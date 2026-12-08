import { useEffect, useRef, useState, type ComponentType, type SVGProps } from 'react'
import {
  ArrowRightIcon,
  CircleCheckIcon,
  EyeOffIcon,
  FileClockIcon,
  LockKeyholeIcon,
  SmartphoneIcon,
} from 'lucide-react'
import { Link } from 'react-router'

import { signIn } from '@/auth/oidc'
import { LegalLinks } from '@/components/legal-links'

import { GlassCube, Hero } from './hero'
import { BarsIcon, BookIcon, EuFlagIcon, HardHatIcon, MinistryIcon } from './register-icons'

import './landing.css'
import { useTranslation } from 'react-i18next'
import { LandingLanguage } from './landing-language'

type Icon = ComponentType<SVGProps<SVGSVGElement>>

type RegisterId = 'vies' | 'bmf' | 'hfu' | 'firmenbuch' | 'gisa'

/** The registers BizPartnerCheck asks, in the order of a check (texts: landing.sources). */
const REGISTERS: { id: RegisterId; icon: Icon }[] = [
  { id: 'vies', icon: EuFlagIcon },
  { id: 'bmf', icon: MinistryIcon },
  { id: 'hfu', icon: HardHatIcon },
  { id: 'firmenbuch', icon: BookIcon },
  { id: 'gisa', icon: BarsIcon },
]

/** True once the element has been on screen (for reveals that run only once). */
function useSeenOnce<T extends Element>(): [React.RefObject<T | null>, boolean] {
  const ref = useRef<T>(null)
  const [seen, setSeen] = useState(false)
  useEffect(() => {
    const element = ref.current
    if (!element || seen) return
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          setSeen(true)
          observer.disconnect()
        }
      },
      { rootMargin: '0px 0px -15% 0px' },
    )
    observer.observe(element)
    return () => observer.disconnect()
  }, [seen])
  return [ref, seen]
}

/** The preview "runs" a check: one register answers after the other. */
function CheckPreview() {
  const { t } = useTranslation()
  const [ref, seen] = useSeenOnce<HTMLElement>()
  const [ticked, setTicked] = useState(0)
  // Without motion the answers are simply there.
  const answered = seen && prefersReducedMotion() ? REGISTERS.length : ticked
  useEffect(() => {
    if (!seen || prefersReducedMotion()) return
    const timers = REGISTERS.map((_, index) => window.setTimeout(() => setTicked(index + 1), 500 + index * 420))
    return () => timers.forEach((timer) => window.clearTimeout(timer))
  }, [seen])

  return (
    <figure ref={ref} className="lp-preview" aria-label={t('landing.preview.label')}>
      <div className="lp-preview-head">
        <span className="lp-preview-name">Muster Bau GmbH</span>
        <span className="lp-preview-ids">ATU12345678 / FN 123456a</span>
      </div>
      <ul className="lp-preview-rows">
        {REGISTERS.map((row, index) => (
          <li key={row.id} className="lp-preview-row">
            <span className="lp-preview-source">{t(`landing.registers.${row.id}`)}</span>
            {index < answered ? (
              <span className="lp-result">{t(`landing.preview.results.${row.id}`)}</span>
            ) : (
              <span className="lp-pending">
                <i aria-hidden="true" />
                {t('landing.preview.checking')}
              </span>
            )}
          </li>
        ))}
      </ul>
      <figcaption className="lp-preview-foot">{t('landing.preview.foot')}</figcaption>
    </figure>
  )
}

function clamp(min: number, value: number, max: number): number {
  return Math.min(max, Math.max(min, value))
}

/**
 * Scroll progress through a tall section (0 when its top reaches the top of the window, 1 when
 * its end does), written as --p. The sticky layout is only switched on here, so without
 * JavaScript or with reduced motion the section is a normal, fully visible block.
 */
function useScrollProgress<T extends HTMLElement>() {
  const ref = useRef<T>(null)
  useEffect(() => {
    const element = ref.current
    if (!element || prefersReducedMotion()) return
    let frame = 0
    const update = () => {
      frame = 0
      const rect = element.getBoundingClientRect()
      const range = rect.height - window.innerHeight
      const progress = range > 0 ? clamp(0, -rect.top / range, 1) : 1
      element.style.setProperty('--p', progress.toFixed(4))
    }
    const schedule = () => {
      if (!frame) frame = requestAnimationFrame(update)
    }
    element.dataset.scroll = 'on'
    update()
    window.addEventListener('scroll', schedule, { passive: true })
    window.addEventListener('resize', schedule)
    return () => {
      cancelAnimationFrame(frame)
      window.removeEventListener('scroll', schedule)
      window.removeEventListener('resize', schedule)
      delete element.dataset.scroll
    }
  }, [])
  return ref
}

/**
 * The first section after the hero tells the product in one sentence, driven by the scroll:
 * the sentence lights up word by word, the five registers come in, a click on "Check" sends a
 * signal along them and each one answers.
 */
function Statement() {
  const { t } = useTranslation()
  const ref = useScrollProgress<HTMLElement>()
  const statement = t('landing.statement')
  const words = statement.split(' ')
  return (
    <section
      ref={ref}
      id="about"
      className="lp-statement"
      aria-labelledby="about-title"
      style={{ '--n': words.length } as React.CSSProperties}
    >
      <div className="lp-statement-stage">
        <div className="lp-inner lp-intro">
          <h2 id="about-title" className="lp-display" aria-label={statement}>
            {words.map((word, index) => (
              <span key={index} aria-hidden="true">
                <span className="lp-word" style={{ '--i': index } as React.CSSProperties}>
                  {word}
                </span>{' '}
              </span>
            ))}
          </h2>
          <p className="lp-lead lp-statement-lead">
            {t('landing.statementLeadStart')}
            <strong>{t('landing.statementLeadStrong')}</strong>
            {t('landing.statementLeadEnd')}
          </p>
        </div>

        <div className="lp-inner">
          <div className="lp-run" aria-hidden="true">
            <span className="lp-run-check">
              <CircleCheckIcon />
              {t('landing.check')}
            </span>
            <span className="lp-run-track" />
            <ul className="lp-run-registers">
              {REGISTERS.map((register, index) => (
                <li key={register.id} className="lp-run-register" style={{ '--i': index } as React.CSSProperties}>
                  <register.icon />
                  {t(`landing.registers.${register.id}`)}
                  <i className="lp-run-dot" />
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </section>
  )
}

function SourceList() {
  const { t } = useTranslation()
  const [ref, seen] = useSeenOnce<HTMLUListElement>()
  return (
    <ul ref={ref} className="lp-sources" data-shown={seen}>
      {REGISTERS.map((source, index) => (
        <li key={source.id} className="lp-source" style={{ '--i': index } as React.CSSProperties}>
          <span className="lp-source-icon">
            <source.icon />
          </span>
          <p className="lp-source-name">
            {t(`landing.sources.${source.id}.name`)}
            <span className="lp-source-owner">{t(`landing.sources.${source.id}.owner`)}</span>
          </p>
          <p className="lp-source-question">{t(`landing.sources.${source.id}.question`)}</p>
        </li>
      ))}
    </ul>
  )
}

function prefersReducedMotion(): boolean {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

const TRUST: { id: 'private' | 'mfa' | 'proof' | 'minimal'; icon: Icon }[] = [
  { id: 'private', icon: LockKeyholeIcon },
  { id: 'mfa', icon: SmartphoneIcon },
  { id: 'proof', icon: FileClockIcon },
  { id: 'minimal', icon: EyeOffIcon },
]

export function LandingPage() {
  const { t } = useTranslation()
  const [signInFailed, setSignInFailed] = useState(false)
  const startSignIn = () => {
    setSignInFailed(false)
    signIn('/').catch(() => setSignInFailed(true))
  }

  return (
    <div className="landing">
      <title>{t('landing.pageTitle')}</title>
      <LandingLanguage />
      <Hero />
      {signInFailed && (
        <p role="alert" className="fixed top-20 right-6 z-50 rounded-xl bg-white px-4 py-3 text-sm text-red-700 shadow-lg">
          {t('landing.signInUnreachable')}
        </p>
      )}

      <main>
        <Statement />

        <section className="lp-section" style={{ paddingTop: 0 }} aria-labelledby="sources-title">
          <div className="lp-inner">
            <h2 id="sources-title" className="lp-h2">
              {t('landing.sourcesTitle')}
            </h2>
            <SourceList />
          </div>
        </section>

        <section className="lp-section" aria-labelledby="how-title">
          <div className="lp-inner lp-how">
            <div>
              {/* Not shown: the steps and the example speak for themselves; screen readers keep the heading. */}
              <h2 id="how-title" className="sr-only">
                {t('landing.howTitle')}
              </h2>
              <ol className="lp-steps">
                <li className="lp-step">
                  <span className="lp-step-number">1</span>
                  <div>
                    <h3>{t('landing.steps.register.title')}</h3>
                    <p>{t('landing.steps.register.text')}</p>
                  </div>
                </li>
                <li className="lp-step">
                  <span className="lp-step-number">2</span>
                  <div>
                    <h3>{t('landing.steps.add.title')}</h3>
                    <p>{t('landing.steps.add.text')}</p>
                  </div>
                </li>
                <li className="lp-step">
                  <span className="lp-step-number">3</span>
                  <div>
                    <h3>{t('landing.steps.check.title')}</h3>
                    <p>{t('landing.steps.check.text')}</p>
                  </div>
                </li>
              </ol>
            </div>

            <CheckPreview />
          </div>
        </section>

        <section className="lp-section" style={{ paddingTop: 0 }} aria-labelledby="trust-title">
          <div className="lp-inner">
            <h2 id="trust-title" className="lp-h2">
              {t('landing.trustTitle')}
            </h2>
            <div className="lp-trust">
              {TRUST.map((item) => (
                <div key={item.id} className="lp-trust-item">
                  <item.icon aria-hidden="true" />
                  <div>
                    <h3>{t(`landing.trust.${item.id}.title`)}</h3>
                    <p>{t(`landing.trust.${item.id}.text`)}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="lp-section lp-closing" aria-labelledby="closing-title">
          <div className="lp-inner">
            <div className="lp-mini-cube" aria-hidden="true">
              <div className="lp-cube-anchor">
                <GlassCube />
              </div>
            </div>
            <h2 id="closing-title" className="lp-h2">
              {t('landing.closingTitle')}
            </h2>
            <p className="lp-lead">{t('landing.closingLead')}</p>
            <div className="lp-closing-actions">
              <Link to="/register" viewTransition className="lp-cta">
                {t('landing.register')}
                <ArrowRightIcon aria-hidden="true" />
              </Link>
              <button type="button" className="lp-link-button" style={{ height: 58, padding: '0 28px' }} onClick={startSignIn}>
                {t('landing.signIn')}
              </button>
            </div>
          </div>
        </section>
      </main>

      <footer className="lp-footer">
        <p>{t('landing.footer')}</p>
        <LegalLinks className="lp-legal" />
      </footer>
    </div>
  )
}
