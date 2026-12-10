import { NavLink, Route, Routes } from 'react-router-dom';
import HomePage from './pages/HomePage';
import IncidentAnalysisPage from './pages/IncidentAnalysisPage';
import SupplierDirectoryPage from './pages/SupplierDirectoryPage';
import LoginPage from './pages/LoginPage';
import { clearAccessToken, getAccessToken } from './lib/api';
import { useState } from 'react';

const navClass = ({ isActive }: { isActive: boolean }) =>
  `block rounded-md px-3 py-2 text-sm font-medium ${
    isActive ? 'bg-teal-800 text-white' : 'text-teal-100 hover:bg-teal-900'
  }`;

export default function App() {
  const [authenticated, setAuthenticated] = useState(() => Boolean(getAccessToken()));
  if (!authenticated) return <LoginPage onAuthenticated={() => setAuthenticated(true)} />;
  return (
    <div className="flex min-h-screen">
      <aside className="w-60 shrink-0 bg-teal-950 p-4">
        <p className="mb-6 px-3 text-lg font-semibold text-white">Nexova Backoffice</p>
        <button onClick={() => { clearAccessToken(); setAuthenticated(false); }} className="mb-4 px-3 text-sm text-teal-200 underline">Sign out</button>
        <nav aria-label="Main" className="space-y-1">
          <NavLink to="/" end className={navClass}>
            Overview
          </NavLink>
          <p className="px-3 pt-4 pb-1 text-xs font-semibold tracking-wide text-teal-300 uppercase">
            Customer Support
          </p>
          <NavLink to="/support/incident-analysis" className={navClass}>
            Incident analysis
          </NavLink>
          <p className="px-3 pt-4 pb-1 text-xs font-semibold tracking-wide text-teal-300 uppercase">
            Operations
          </p>
          <NavLink to="/operations/suppliers" className={navClass}>
            Supplier directory
          </NavLink>
        </nav>
      </aside>
      <main className="min-w-0 flex-1 p-8">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/support/incident-analysis" element={<IncidentAnalysisPage />} />
          <Route path="/operations/suppliers" element={<SupplierDirectoryPage />} />
          <Route path="*" element={<p>Page not found.</p>} />
        </Routes>
      </main>
    </div>
  );
}
