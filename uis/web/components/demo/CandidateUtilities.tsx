"use client";

import { useState, type FormEvent } from 'react';
import { filterCandidatesByAvailability, filterCandidatesBySeniority, filterCandidatesBySkills, sortCandidatesByExperience, sortCandidatesBySalary } from '@m2/utils/collections';
import { findCandidateByEmail, findCandidateById } from '@m2/utils/search';
import { calculateAverageSalary, calculateVacancyFillRate, countCandidatesByStatus, findTopSkills, rankCandidatesForVacancy } from '@m2/utils/transformations';
import type { AvailabilityStatus, Candidate, SeniorityLevel } from '@m2/types/models';
import { candidates, sampleProcesses, sampleVacancy } from '@/lib/demo/sampleData';

type View =
  | { kind: 'candidates'; results: Candidate[]; scores?: Map<string, number> }
  | { kind: 'report'; report: object };

const card = 'rounded-xl border border-slate-200 bg-white p-4 shadow-sm';
const controlClass = 'min-h-[42px] rounded-md border border-slate-300 px-3 py-2';
const labelClass = 'grid gap-1.5 text-sm font-semibold text-slate-600';
const primary = 'min-h-[42px] rounded-md border border-blue-700 bg-blue-700 px-3 py-2 font-semibold text-white hover:bg-blue-800';
const secondary = 'min-h-[42px] rounded-md border border-slate-300 bg-white px-3 py-2 font-semibold text-slate-700';

export default function CandidateUtilities() {
  const [view, setView] = useState<View>({ kind: 'candidates', results: candidates });
  const [searchField, setSearchField] = useState<'id' | 'email'>('id');
  const [searchQuery, setSearchQuery] = useState('');
  const [skills, setSkills] = useState('');
  const [seniority, setSeniority] = useState('');
  const [availability, setAvailability] = useState('');
  const [sortField, setSortField] = useState<'salary' | 'experience'>('salary');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('asc');

  const show = (results: Candidate[], scores?: Map<string, number>) => setView({ kind: 'candidates', results, scores });

  function search(event: FormEvent) {
    event.preventDefault();
    const query = searchQuery.trim();
    const match = searchField === 'email' ? findCandidateByEmail(candidates, query) : findCandidateById(candidates, query);
    show(match ? [match] : []);
  }
  function filter(event: FormEvent) {
    event.preventDefault();
    const wanted = skills.split(',').map((skill) => skill.trim()).filter(Boolean);
    let results = filterCandidatesBySkills(candidates, wanted);
    if (seniority) results = filterCandidatesBySeniority(results, seniority as SeniorityLevel);
    if (availability) results = filterCandidatesByAvailability(results, [availability as AvailabilityStatus]);
    show(results);
  }
  function sort(event: FormEvent) {
    event.preventDefault();
    show(sortField === 'experience' ? sortCandidatesByExperience(candidates, sortOrder) : sortCandidatesBySalary(candidates, sortOrder));
  }
  function rank() {
    const ranked = rankCandidatesForVacancy(candidates, sampleVacancy);
    show(ranked.map(({ candidate }) => candidate), new Map(ranked.map(({ candidate, score }) => [candidate.id, score])));
  }
  function report() {
    setView({
      kind: 'report',
      report: {
        candidateCount: candidates.length,
        candidatesByStatus: countCandidatesByStatus(candidates),
        averageExpectedSalary: calculateAverageSalary(candidates),
        topSkills: findTopSkills(candidates, 5),
        vacancyFillRate: `${calculateVacancyFillRate(sampleProcesses)}%`,
      },
    });
  }

  const message = view.kind === 'report'
    ? 'Selection report for the sample dataset.'
    : `${view.results.length} candidate${view.results.length === 1 ? '' : 's'} found.`;
  const scores = view.kind === 'candidates' ? view.scores : undefined;
  const columns = ['Candidate', 'Experience', 'Seniority', 'Skills', 'English', 'Expected salary', 'Availability', 'Status', ...(scores ? ['Match score'] : [])];

  return (
    <div>
      <header className="bg-gradient-to-br from-blue-950 to-blue-700 px-5 py-8 text-white">
        <div className="mx-auto max-w-[1120px]">
          <h1 className="mb-1.5 text-3xl font-bold">Nexova Candidate Utilities</h1>
          <p className="max-w-[700px] leading-relaxed text-blue-100">Try the TypeScript collection, search, scoring, and reporting functions against a small sample candidate dataset.</p>
        </div>
      </header>
      <main className="mx-auto my-6 w-[min(1120px,calc(100%-2rem))] pb-12">
        <div className="grid gap-4 [grid-template-columns:repeat(auto-fit,minmax(230px,1fr))]">
          <section className={card}>
            <h2 className="mb-3 font-semibold text-slate-900">Search candidates</h2>
            <form onSubmit={search} className="grid gap-2.5">
              <label className={labelClass}>Search by
                <select className={controlClass} value={searchField} onChange={(e) => setSearchField(e.target.value as 'id' | 'email')}>
                  <option value="id">Candidate ID</option>
                  <option value="email">Email</option>
                </select>
              </label>
              <label className={labelClass}>Search value
                <input className={controlClass} type="search" placeholder="C-2024-0451" required value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} />
              </label>
              <button type="submit" className={primary}>Search</button>
            </form>
          </section>
          <section className={card}>
            <h2 className="mb-3 font-semibold text-slate-900">Filter candidates</h2>
            <form onSubmit={filter} className="grid gap-2.5">
              <label className={labelClass}>Required skills (comma separated)
                <input className={controlClass} type="text" placeholder="TypeScript, React" value={skills} onChange={(e) => setSkills(e.target.value)} />
              </label>
              <label className={labelClass}>Seniority
                <select className={controlClass} value={seniority} onChange={(e) => setSeniority(e.target.value)}>
                  <option value="">All levels</option>
                  {['Junior', 'Semi-Senior', 'Senior', 'Lead', 'Executive'].map((level) => <option key={level}>{level}</option>)}
                </select>
              </label>
              <label className={labelClass}>Availability
                <select className={controlClass} value={availability} onChange={(e) => setAvailability(e.target.value)}>
                  <option value="">All statuses</option>
                  {['Immediate', '2 weeks', '1 month', 'Not available'].map((status) => <option key={status}>{status}</option>)}
                </select>
              </label>
              <button type="submit" className={primary}>Apply filters</button>
            </form>
          </section>
          <section className={card}>
            <h2 className="mb-3 font-semibold text-slate-900">Sort candidates</h2>
            <form onSubmit={sort} className="grid gap-2.5">
              <label className={labelClass}>Sort by
                <select className={controlClass} value={sortField} onChange={(e) => setSortField(e.target.value as 'salary' | 'experience')}>
                  <option value="salary">Expected salary</option>
                  <option value="experience">Years of experience</option>
                </select>
              </label>
              <label className={labelClass}>Order
                <select className={controlClass} value={sortOrder} onChange={(e) => setSortOrder(e.target.value as 'asc' | 'desc')}>
                  <option value="asc">Ascending</option>
                  <option value="desc">Descending</option>
                </select>
              </label>
              <button type="submit" className={primary}>Sort candidates</button>
            </form>
          </section>
          <section className={card}>
            <h2 className="mb-3 font-semibold text-slate-900">Score and reports</h2>
            <div className="grid gap-2.5">
              <button type="button" className={primary} onClick={rank}>Rank for sample vacancy</button>
              <button type="button" className={primary} onClick={report}>Generate selection report</button>
              <button type="button" className={secondary} onClick={() => show(candidates)}>Show all candidates</button>
            </div>
          </section>
        </div>
        <section className={`${card} mt-4`} aria-live="polite">
          <h2 className="mb-3 font-semibold text-slate-900">Results</h2>
          <p className="text-slate-600">{message}</p>
          {view.kind === 'report' ? (
            <pre className="mt-3 overflow-auto rounded-lg bg-slate-50 p-4 leading-6">{JSON.stringify(view.report, null, 2)}</pre>
          ) : view.results.length > 0 && (
            <div className="mt-3 overflow-x-auto">
              <table className="w-full border-collapse text-left text-sm">
                <thead><tr>{columns.map((column) => <th key={column} scope="col" className="whitespace-nowrap border-b border-slate-200 bg-slate-50 p-3 text-slate-600">{column}</th>)}</tr></thead>
                <tbody>
                  {view.results.map((c) => (
                    <tr key={c.id}>
                      {[
                        `${c.fullName} (${c.id})`, `${c.yearsOfExperience} years`, c.seniority, c.skills.join(', '), c.englishLevel,
                        `$${c.expectedSalary.toLocaleString()}`, c.availability, c.status,
                        ...(scores ? [`${scores.get(c.id) ?? 0}/100`] : []),
                      ].map((value, i) => <td key={i} className="border-b border-slate-200 p-3 align-top">{value}</td>)}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
