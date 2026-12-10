import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Briefcase,
  FileSearch,
  FlaskConical,
  LayoutDashboard,
  LineChart,
} from "lucide-react";
import { DisclaimerBanner } from "../common/DisclaimerBanner";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/research", label: "Company Research", icon: FileSearch, end: false },
  { to: "/evidence", label: "Evidence Explorer", icon: Activity, end: false },
  { to: "/forecasts", label: "Forecasts", icon: LineChart, end: false },
  { to: "/portfolio", label: "Paper Portfolio", icon: Briefcase, end: false },
  { to: "/shocks", label: "Market Shock Lab", icon: FlaskConical, end: false },
  { to: "/evaluation", label: "Evaluation", icon: BarChart3, end: false },
] as const;

interface AppShellProps {
  children: ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:rounded-md focus:bg-slate-900 focus:px-3 focus:py-2 focus:text-xs focus:font-semibold focus:text-white"
      >
        Skip to main content
      </a>
      <DisclaimerBanner />

      <div className="mx-auto flex max-w-7xl flex-col md:flex-row">
        <header className="border-b border-slate-200 bg-white md:min-h-[calc(100vh-37px)] md:w-60 md:shrink-0 md:border-r md:border-b-0">
          <div className="border-b border-slate-100 px-5 py-4">
            <p className="text-base font-bold tracking-tight text-slate-950">VERITAS</p>
            <p className="text-xs text-slate-500">Auditable AI Research Desk</p>
          </div>

          <nav aria-label="Primary" className="p-3">
            <ul className="flex gap-1 overflow-x-auto md:flex-col">
              {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
                <li key={to}>
                  <NavLink
                    to={to}
                    end={end}
                    className={({ isActive }) =>
                      [
                        "flex items-center gap-2.5 rounded-md px-3 py-2 text-sm whitespace-nowrap transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900",
                        isActive
                          ? "border-l-4 border-slate-900 bg-slate-100 font-semibold text-slate-950"
                          : "text-slate-600 hover:bg-slate-50 hover:text-slate-900",
                      ].join(" ")
                    }
                  >
                    <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                    <span>{label}</span>
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
        </header>

        <main id="main-content" tabIndex={-1} className="min-w-0 flex-1 p-5 focus:outline-none md:p-7">
          {children}
        </main>
      </div>
    </div>
  );
}
