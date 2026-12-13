import { useEffect, useState } from "react";
import { HistoryIcon, LockIcon, SearchCheckIcon } from "lucide-react";
import { Link, useNavigate, useParams } from "react-router";

import { getCheckRun, startCheckRun, waitForCheckRun, type CheckRun } from '@/api/check-runs'
import { ApiError, getPartner, type Partner } from '@/api/partners'
import { canStartChecks, useRoles } from '@/auth/roles'
import { CheckNotes } from '@/components/check-notes'
import { Disclaimer, NotCheckedSource, OverallBanner, SourceExplanation } from '@/components/overall-result'
import { vatCountry } from '@/lib/countries'
import { disclaimer, levelTitle } from '@/lib/overall-result'
import { PageHeader } from '@/components/page-header'
import { ReportDownload } from '@/components/report-download'
import { RequiredLicences } from '@/components/required-licences'
import { FinancialIndicator } from '@/components/financial-indicator'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { Spinner } from '@/components/ui/spinner'
import { useTranslation } from 'react-i18next'
import { currentLanguage } from '@/i18n'
import { useFormat } from '@/i18n/format'
import { sourceName } from '@/lib/check-results'

/**
 * S5.2 / S6.2: overall result of one check run, with an explained result per source.
 * Also the detail view of the history: it shows the stored run, read-only.
 */
export function CheckResultPage() {
  const { checkId } = useParams<{ checkId: string }>();
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const format = useFormat();
  // Texts from the backend (summary, explanations) come in the language of the request.
  const language = currentLanguage(i18n.resolvedLanguage);
  const mayCheck = canStartChecks(useRoles());
  const [run, setRun] = useState<CheckRun | null>(null);
  const [partner, setPartner] = useState<Partner | null>(null);
  const [error, setError] = useState("");
  const [starting, setStarting] = useState(false);
  const [startError, setStartError] = useState("");

  async function checkAgain(partnerId: string, requiredTrades: string[] = []) {
    if (starting) return;
    setStarting(true);
    setStartError("");
    try {
      // A new run: this one stays as it is in the history.
      // With the same required licences as this run (S4.7).
      const next = await startCheckRun(partnerId, { requiredTrades });
      navigate(`/checks/${next.id}`, { viewTransition: true });
    } catch (err) {
      setStartError(
        t("checks.couldNotStart", {
          reason:
            err instanceof ApiError ? err.message : t("common.somethingWrong"),
        }),
      );
    } finally {
      setStarting(false);
    }
  }

  useEffect(() => {
    if (!checkId) return;
    let cancelled = false;
    async function load(id: string) {
      try {
        const first = await getCheckRun(id);
        if (cancelled) return;
        setRun(first);
        getPartner(first.partner_id)
          .then((found) => !cancelled && setPartner(found))
          .catch(() => undefined); // The result is shown without the partner's name.
        if (first.status === "running") {
          const finished = await waitForCheckRun(first, {
            onProgress: (progress) => !cancelled && setRun(progress),
          });
          if (!cancelled) setRun(finished);
        }
      } catch (err) {
        if (!cancelled)
          setError(
            err instanceof ApiError ? err.message : t("checkPage.loadFailed"),
          );
      }
    }
    load(checkId);
    return () => {
      cancelled = true;
    };
    // Loaded again when the language changes, for the backend's texts.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [checkId, language]);

  const partnerName = partner
    ? partner.company_name ||
      partner.vat_number ||
      `FN ${partner.company_register_number ?? ""}`
    : null;
  // The partner's country from the VAT prefix (S5.4), e.g. "Germany (DE)".
  const country = vatCountry(partner?.vat_number);

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title={t("checkPage.title")}
        description={
          run
            ? t("checkPage.description", {
                partner: `${partnerName ?? t("checkPage.partner")}${country ? ` Â· ${country}` : ""}`,
                date: format.dateTime(run.started_at),
              })
            : t("checkPage.intro")
        }
        actions={
          run && (
            <>
              {/* The proof report exists once the run is finished (its record is written then). */}
              {run.status !== "running" && <ReportDownload runId={run.id} />}
              <Button
                variant="outline"
                nativeButton={false}
                render={
                  <Link
                    to={`/checks?partner_id=${run.partner_id}`}
                    viewTransition
                  />
                }
              >
                <HistoryIcon data-icon="inline-start" />
                {t("checkPage.partnerHistory")}
              </Button>
              <Button
                variant="outline"
                nativeButton={false}
                render={
                  <Link to={`/partners/${run.partner_id}`} viewTransition />
                }
              >
                {t("checkPage.backToPartner")}
              </Button>
              {mayCheck &&
                run.status !== "running" &&
                partner &&
                !partner.is_archived && (
                  <Button
                    disabled={starting}
                    onClick={() =>
                      checkAgain(run.partner_id, run.required_trades)
                    }
                  >
                    {starting ? (
                      <Spinner data-icon="inline-start" />
                    ) : (
                      <SearchCheckIcon data-icon="inline-start" />
                    )}
                    {starting ? t("checks.starting") : t("checks.checkAgain")}
                  </Button>
                )}
            </>
          )
        }
      />

      {error ? (
        <Card>
          <CardContent>
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          </CardContent>
        </Card>
      ) : !run ? (
        <div
          className="flex flex-col gap-4"
          role="status"
          aria-label={t("checkPage.loading")}
        >
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-40 w-full" />
        </div>
      ) : (
        <>
          {startError && (
            <p role="alert" className="text-sm text-destructive">
              {startError}
            </p>
          )}
          {run.status !== "running" && (
            <p className="flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
              <LockIcon className="size-4" aria-hidden="true" />
              {t("checkPage.stored")}
              {run.finished_at && (
                <>
                  {" "}
                  {t("checkPage.finished", {
                    date: format.dateTime(run.finished_at),
                  })}
                </>
              )}
              {run.started_by_name && (
                <> {t("checkPage.checkedBy", { name: run.started_by_name })}</>
              )}
              {run.status === "incomplete" && <> {t("checkPage.incomplete")}</>}
            </p>
          )}
          {/* S9.3: tells screen readers when the result arrives; the waiting message below is replaced, not updated. */}
          <p className="sr-only" role="status" aria-live="polite">
            {run.overall
              ? t("overall.announce", { level: levelTitle(run.overall.level) })
              : ""}
          </p>
          {run.overall ? (
            <OverallBanner overall={run.overall} />
          ) : (
            <p
              role="status"
              className="flex items-center gap-2 rounded-xl border p-5 text-sm text-muted-foreground"
            >
              <Spinner />
              {t("checkPage.stillAsking")}
            </p>
          )}

          <RequiredLicences
            items={run.required_licences ?? []}
            waiting={
              run.status === "running" &&
              run.sources.includes("GISA") &&
              !run.results.some(
                (result) => result.source.toUpperCase() === "GISA",
              )
            }
          />

          <FinancialIndicator indicator={run.financial_indicator} />

          {(run.person_warnings?.length ?? 0) > 0 && (
            <section className="rounded-xl border p-4 space-y-3">
              <h2 className="font-semibold">
                {t("checkPage.personWarnings.title")}
              </h2>
              {run.person_warnings?.map((warning, index) => (
                <div key={index} className="rounded-lg border p-3">
                  <p className="font-medium">{warning.person}</p>
                  <p className="text-sm">
                    {warning.role}{" - "}{warning.source}
                  </p>
                  <p className="text-sm text-amber-800 dark:text-amber-300">
                    {t("checkPage.personWarnings.needsReview")}
                  </p>
                  <p className="text-sm">{warning.reason}</p>
                  {warning.fake_company && (
                    <div className="mt-2 text-sm">
                      <p>{warning.fake_company.name}</p>
                      <p>{warning.fake_company.address}</p>
                      <p>{warning.fake_company.decision_date}</p>
                    </div>
                  )}
                </div>
              ))}
            </section>
          )}

          <section
            aria-labelledby="sources-title"
            className="flex flex-col gap-3"
          >
            <h2
              id="sources-title"
              className="font-heading text-lg font-semibold"
            >
              {t("checkPage.eachCheck")}
            </h2>
            <ul className="grid gap-3 md:grid-cols-2">
              {run.sources.map((source) => {
                const check = run.results.find(
                  (result) =>
                    result.source.toUpperCase() === source.toUpperCase(),
                );
                if (!check && run.status === "running") {
                  return (
                    <li
                      key={source}
                      className="flex items-center gap-2 rounded-xl border p-4 text-sm text-muted-foreground"
                    >
                      <Spinner />
                      {t("checkPage.waitingFor", {
                        source: sourceName(source),
                      })}
                    </li>
                  );
                }
                return (
                  <SourceExplanation
                    key={source}
                    source={source}
                    check={check}
                  />
                );
              })}
              {run.overall?.not_checked.map((source) => (
                <NotCheckedSource key={source} source={source} />
              ))}
            </ul>
          </section>

          {/* Notes and decisions (S6.4): only on a finished run, next to its stored result. */}
          {run.status !== "running" && (
            <CheckNotes runId={run.id} mayWrite={mayCheck} />
          )}

          {/* Also while the sources are still being asked (T5.2.4: visible on every result). */}
          <Disclaimer text={run.overall?.disclaimer ?? disclaimer()} />
        </>
      )}
    </div>
  );
}
