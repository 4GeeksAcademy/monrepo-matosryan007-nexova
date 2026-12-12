"use client";

import { useRef, useState } from 'react';
import BarList from '@/components/backoffice/BarList';
import { ApiError, analyzeIncidents, exportIncidentsCsv } from '@/lib/backoffice/api';
import { describeError, isAbort } from '@/lib/errors';
import {
  ALWAYS_SHOWN_RULES,
  CATEGORY_LABELS,
  RULE_LABELS,
  SCORE_LABELS,
  STATUS_LABELS,
  type AnalysisResult,
  type CategoryCode,
  type RuleCode,
  type StatusCode,
} from '@/lib/backoffice/types';

type State =
  | { phase: 'idle' }
  | { phase: 'loading'; fileName: string }
  | { phase: 'error'; message: string; retryFile?: File }
  | { phase: 'done'; result: AnalysisResult };

function Tile({ label, value, note, tone }: { label: string; value: string; note?: string; tone?: 'warn' }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-5">
      <p className="text-sm text-slate-500">{label}</p>
      <p className={`mt-1 text-3xl font-semibold tabular-nums ${tone === 'warn' ? 'text-amber-700' : 'text-slate-900'}`}>
        {value}
      </p>
      {note && <p className="mt-1 text-xs text-slate-500">{note}</p>}
    </div>
  );
}

export default function IncidentAnalysisPage() {
  const [state, setState] = useState<State>({ phase: 'idle' });
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const abortRef = useRef<AbortController | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  async function handleFile(file: File | undefined) {
    if (!file) return;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setExportError(null);
    setState({ phase: 'loading', fileName: file.name });
    try {
      const result = await analyzeIncidents(file, controller.signal);
      setState({ phase: 'done', result });
    } catch (err) {
      if (isAbort(err)) return;
      // Only a server or network failure is worth re-sending the same file; a rejected file needs a different one.
      setState({
        phase: 'error',
        message: describeError(err, 'We could not analyse the file. Please try again.'),
        retryFile: err instanceof ApiError && err.retryable ? file : undefined,
      });
    } finally {
      if (inputRef.current) inputRef.current.value = '';
    }
  }

  function cancel() {
    abortRef.current?.abort();
    setState({ phase: 'idle' });
  }

  async function download(result: AnalysisResult) {
    setExporting(true);
    setExportError(null);
    try {
      const blob = await exportIncidentsCsv(result);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'incident_analysis_results.csv';
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setExportError(describeError(err, 'We could not prepare the CSV. Please try again.'));
    } finally {
      setExporting(false);
    }
  }

  return (
    <div className="max-w-5xl">
      <h1 className="text-2xl font-semibold text-slate-900">Incident analysis</h1>
      <p className="mt-2 max-w-2xl">
        Upload the helpdesk export (CSV). The file is processed in memory and is not stored. Only counts are
        shown or exported, never customer emails.
      </p>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          void handleFile(e.dataTransfer.files[0]);
        }}
        className={`mt-6 rounded-lg border-2 border-dashed p-8 text-center ${
          dragging ? 'border-teal-600 bg-teal-50' : 'border-slate-300 bg-white'
        }`}
      >
        <p className="text-sm">Drag a CSV file here, or</p>
        <label className="mt-3 inline-block cursor-pointer rounded-md bg-teal-800 px-4 py-2 text-sm font-medium text-white focus-within:ring-2 focus-within:ring-teal-600 focus-within:ring-offset-2 hover:bg-teal-900">
          Choose file
          <input
            ref={inputRef}
            type="file"
            accept=".csv,text/csv"
            className="sr-only"
            onChange={(e) => void handleFile(e.target.files?.[0])}
          />
        </label>
      </div>

      <div aria-live="polite">
        {state.phase === 'loading' && (
          <p className="mt-4 flex items-center gap-3 text-sm">
            Analysing {state.fileName}…
            <button type="button" onClick={cancel} className="rounded border border-slate-300 px-2 py-1 text-xs hover:bg-slate-100">
              Cancel
            </button>
          </p>
        )}
        {state.phase === 'error' && (
          <p role="alert" className="mt-4 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800">
            {state.message}{' '}
            {state.retryFile
              ? <button type="button" className="underline" onClick={() => void handleFile(state.retryFile)}>Try again</button>
              : 'Choose or drop another CSV file to try again.'}
          </p>
        )}
      </div>

      {state.phase === 'done' && <Results result={state.result} onDownload={download} exporting={exporting} exportError={exportError} />}
    </div>
  );
}

function Results({
  result,
  onDownload,
  exporting,
  exportError,
}: {
  result: AnalysisResult;
  onDownload: (r: AnalysisResult) => void;
  exporting: boolean;
  exportError: string | null;
}) {
  const valid = result.valid_records;
  const invalidRules = (Object.keys(result.invalid_by_rule) as RuleCode[]).filter(
    (r) => ALWAYS_SHOWN_RULES.includes(r) || result.invalid_by_rule[r] > 0,
  );
  const scoreKeys = Object.keys(result.score_counts).sort();

  return (
    <div className="mt-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-lg font-semibold text-slate-900">Results for {result.source_file}</h2>
        <button
          type="button"
          onClick={() => onDownload(result)}
          disabled={exporting}
          className="rounded-md border border-teal-800 px-4 py-2 text-sm font-medium text-teal-900 hover:bg-teal-50 disabled:opacity-60"
        >
          {exporting ? 'Preparing…' : 'Download CSV'}
        </button>
      </div>
      {exportError && (
        <p role="alert" className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800">
          {exportError}
        </p>
      )}

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Tile label="Total records" value={String(result.total_records)} />
        <Tile label="Valid records" value={String(valid)} />
        <Tile
          label="Invalid or incomplete"
          value={String(result.invalid_records)}
          tone={result.invalid_records > 0 ? 'warn' : undefined}
          note="Excluded from the figures below"
        />
        <Tile
          label="Average satisfaction"
          value={result.average_score === null ? 'n/a' : `${result.average_score.toFixed(2)} / 5`}
          note={`${result.scored_closed} of ${result.closed_valid} closed tickets scored`}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <BarList
          title="By category (valid records)"
          total={valid}
          items={(Object.keys(result.by_category) as CategoryCode[]).map((c) => ({
            label: CATEGORY_LABELS[c],
            count: result.by_category[c],
          }))}
        />
        <BarList
          title="By status (valid records)"
          total={valid}
          items={(Object.keys(result.by_status) as StatusCode[]).map((s) => ({
            label: STATUS_LABELS[s],
            count: result.by_status[s],
          }))}
        />
        <BarList
          title="Satisfaction scores (closed tickets)"
          total={result.scored_closed}
          showPercent={false}
          items={scoreKeys.map((k) => ({ label: `Score ${k} (${SCORE_LABELS[k]})`, count: result.score_counts[k] }))}
        />
        <BarList
          title="Data quality: why records were excluded"
          total={result.total_records}
          showPercent={false}
          items={invalidRules.map((r) => ({ label: RULE_LABELS[r], count: result.invalid_by_rule[r] }))}
        />
      </div>
      <p className="text-xs text-slate-500">
        A record that breaks several rules is counted once as invalid and once under each rule it breaks.
      </p>
    </div>
  );
}
