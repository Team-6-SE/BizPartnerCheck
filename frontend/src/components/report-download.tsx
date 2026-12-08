import { useId, useState } from 'react'
import { DownloadIcon } from 'lucide-react'

import { downloadCheckReport, type ReportLanguage } from '@/api/check-runs'
import { ApiError } from '@/api/client'
import { Button } from '@/components/ui/button'
import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select'
import { Spinner } from '@/components/ui/spinner'
import { currentLanguage } from '@/i18n'
import { useTranslation } from 'react-i18next'

/** S6.3: download the PDF proof report of a finished run, in German or English. */
export function ReportDownload({ runId }: { runId: string }) {
  const id = useId()
  const { t } = useTranslation()
  // The PDF starts in the language of the interface (S9.2).
  const [language, setLanguage] = useState<ReportLanguage>(currentLanguage)
  const [downloading, setDownloading] = useState(false)
  const [error, setError] = useState('')

  async function handleDownload() {
    if (downloading) return
    setDownloading(true)
    setError('')
    try {
      const { blob, filename } = await downloadCheckReport(runId, language)
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = filename
      link.click()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t('report.failed'))
    } finally {
      setDownloading(false)
    }
  }

  return (
    <div className="flex flex-col items-end gap-1">
      <div className="flex items-center gap-2">
        <label htmlFor={`${id}-language`} className="sr-only">
          {t('report.language')}
        </label>
        <NativeSelect
          id={`${id}-language`}
          value={language}
          onChange={(event) => setLanguage(event.target.value as ReportLanguage)}
          disabled={downloading}
        >
          <NativeSelectOption value="en">{t('common.languages.en')}</NativeSelectOption>
          <NativeSelectOption value="de">{t('common.languages.de')}</NativeSelectOption>
        </NativeSelect>
        <Button variant="outline" onClick={() => void handleDownload()} disabled={downloading}>
          {downloading ? <Spinner data-icon="inline-start" /> : <DownloadIcon data-icon="inline-start" />}
          {downloading ? t('report.preparing') : t('report.download')}
        </Button>
      </div>
      {error && (
        <p role="alert" className="max-w-80 text-right text-xs text-destructive">
          {error}
        </p>
      )}
    </div>
  )
}
