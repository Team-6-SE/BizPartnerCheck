import { useTranslation } from 'react-i18next'

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { currentLanguage, LANGUAGES, setLanguage } from '@/i18n'
import { cn } from '@/lib/utils'

/** S9.2: German or English. Remembered in this browser; without a choice the browser's language is used. */
export function LanguageSettings() {
  const { t, i18n } = useTranslation()
  const language = currentLanguage(i18n.resolvedLanguage)
  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <h2>{t('settings.language.title')}</h2>
        </CardTitle>
        <CardDescription>{t('settings.language.description')}</CardDescription>
      </CardHeader>
      <CardContent>
        <fieldset>
          <legend className="sr-only">{t('common.language')}</legend>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            {LANGUAGES.map((option) => {
              const selected = language === option
              return (
                <label
                  key={option}
                  lang={option}
                  className={cn(
                    'relative flex cursor-pointer items-center gap-3 rounded-xl border bg-card p-4 transition-[border-color,background-color,transform] duration-150 ease-out active:scale-[0.98]',
                    'has-focus-visible:ring-3 has-focus-visible:ring-ring/40',
                    selected ? 'border-primary bg-primary/5' : 'hover:bg-muted/60',
                  )}
                >
                  <input
                    type="radio"
                    name="language"
                    value={option}
                    checked={selected}
                    onChange={() => void setLanguage(option)}
                    className="sr-only"
                  />
                  <span
                    aria-hidden
                    className={cn(
                      'grid size-10 shrink-0 place-items-center rounded-lg font-mono text-sm font-semibold uppercase',
                      selected ? 'bg-primary text-primary-foreground' : 'bg-muted text-muted-foreground',
                    )}
                  >
                    {option}
                  </span>
                  <span className="font-medium">{t(`common.languages.${option}`)}</span>
                </label>
              )
            })}
          </div>
        </fieldset>
      </CardContent>
    </Card>
  )
}
