
import { useEffect, useState } from 'react'

import {
  LayoutDashboard,
  TrendingUp,
  BookOpen,
  BarChart3,
  Calculator,
  Wallet,
  Target,
  Activity,
} from 'lucide-react'

import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts'

import {
  getAnalyticsSummary,
  getEquityCurve,
  getTrades,
} from './api'

import type {
  AnalyticsSummary,
  Trade,
} from './api'

import TradeJournal from './TradeJournal'
import Analytics from './Analytics'
import RiskCalculator from './RiskCalculator'

type Page =
  | 'dashboard'
  | 'journal'
  | 'analytics'
  | 'calculator'

function App() {

  // Navigation state

  const [activePage, setActivePage] =
    useState<Page>('dashboard')

  // Dashboard refresh trigger

  const [refreshKey, setRefreshKey] = useState(0)

  // Dashboard data

  const [summary, setSummary] =
    useState<AnalyticsSummary | null>(null)

  const [equityCurve, setEquityCurve] =
    useState<number[]>([])

  const [trades, setTrades] =
    useState<Trade[]>([])

  const [loading, setLoading] = useState(true)

  const [error, setError] =
    useState<string | null>(null)

  // Fetch dashboard data from FastAPI

  useEffect(() => {

    let active = true

    async function loadDashboard() {

      try {

        const [summaryData, equityData, tradesData] =
          await Promise.all([
            getAnalyticsSummary(),
            getEquityCurve(),
            getTrades(),
          ])

        if (!active) return

        setSummary(summaryData)
        setEquityCurve(equityData.equity_curve)
        setTrades(tradesData)
        setError(null)

      } catch (err) {

        if (!active) return

        setError(
          err instanceof Error
            ? err.message
            : 'Failed to connect to the API'
        )

      } finally {

        if (active) setLoading(false)

      }

    }

    void loadDashboard()

    return () => {
      active = false
    }

  }, [refreshKey])

  // Refresh dashboard after trade changes

  function refreshDashboard() {

    setLoading(true)

    setRefreshKey((previous) => previous + 1)

  }

  // Format profit and loss

  function formatProfit(value: number) {

    const sign =
      value < 0 ? '-' : value > 0 ? '+' : ''

    return `${sign}$${Math.abs(value).toFixed(2)}`

  }

  // Format price values

  function formatPrice(value: number) {

    return value.toLocaleString('en-US', {
      maximumFractionDigits: 8,
    })

  }

  // Sidebar navigation

  const navigation = [

    {
      id: 'dashboard' as const,
      label: 'Dashboard',
      icon: LayoutDashboard,
    },

    {
      id: 'journal' as const,
      label: 'Trade Journal',
      icon: BookOpen,
    },

    {
      id: 'analytics' as const,
      label: 'Analytics',
      icon: BarChart3,
    },

    {
      id: 'calculator' as const,
      label: 'Risk Calculator',
      icon: Calculator,
    },

  ]

  // Dashboard performance metrics

  const metrics = [

    {
      label: 'Total Trades',
      icon: BookOpen,
      value: summary?.total_trades.toString() ?? '—',
      color: 'text-slate-100',
    },

    {
      label: 'Net Profit / Loss',
      icon: Wallet,
      value: summary
        ? formatProfit(summary.net_profit)
        : '—',
      color:
        summary && summary.net_profit < 0
          ? 'text-red-400'
          : summary && summary.net_profit > 0
            ? 'text-emerald-400'
            : 'text-slate-100',
    },

    {
      label: 'Win Rate',
      icon: Target,
      value: summary
        ? `${summary.win_rate.toFixed(1)}%`
        : '—',
      color: 'text-slate-100',
    },

    {
      label: 'Profit Factor',
      icon: Activity,
      value: summary
        ? summary.profit_factor?.toFixed(2) ?? 'N/A'
        : '—',
      color: 'text-slate-100',
    },

  ]

  // Prepare equity curve data

  const chartData = equityCurve.map(
    (equity, index) => ({
      trade: index,
      equity,
    })
  )

  // Display five most recent trades

  const recentTrades = [...trades]
    .sort((a, b) => b.id - a.id)
    .slice(0, 5)

  return (

    <div className="min-h-screen bg-slate-950 text-slate-100 flex">

      {/* Sidebar */}

      <aside className="w-64 shrink-0 min-h-screen border-r border-slate-800 bg-slate-900 p-6">

        {/* Application branding */}

        <div className="flex items-center gap-3 mb-12">

          <TrendingUp
            className="text-emerald-400"
            size={28}
          />

          <h1 className="text-xl font-bold">
            Trading Journal
          </h1>

        </div>

        {/* Navigation */}

        <nav className="space-y-3">

          {navigation.map(({ id, label, icon: Icon }) => (

            <button
              key={id}
              type="button"
              onClick={() => setActivePage(id)}
              aria-current={
                activePage === id ? 'page' : undefined
              }
              className={`w-full flex items-center gap-3 rounded-lg p-3 text-left transition-colors ${
                activePage === id
                  ? 'bg-emerald-500/10 text-emerald-400'
                  : 'text-slate-400 hover:bg-slate-800 hover:text-slate-100'
              }`}
            >

              <Icon size={20} />

              {label}

            </button>

          ))}

        </nav>

      </aside>

      {/* Main content */}

      <main className="flex-1 min-w-0 p-8">

        {/* Trade Journal page */}

        {activePage === 'journal' && (

          <TradeJournal
            onTradesChanged={refreshDashboard}
          />

        )}

        {/* Advanced Analytics page */}

        {activePage === 'analytics' && (

          <Analytics />

        )}

        {/* Risk Calculator page */}

        {activePage === 'calculator' && (

          <RiskCalculator />

        )}

        {/* Dashboard page */}

        {activePage === 'dashboard' && (

          <>

            {/* Dashboard header */}

            <header className="mb-8">

              <h2 className="text-3xl font-bold">
                Performance Dashboard
              </h2>

              <p className="text-slate-400 mt-2">
                Track, analyze and improve your trading performance.
              </p>

              {/* API connection status */}

              <div className="flex items-center gap-2 mt-4 text-sm">

                <span
                  className={`h-2 w-2 rounded-full ${
                    loading
                      ? 'bg-yellow-400'
                      : error
                        ? 'bg-red-400'
                        : 'bg-emerald-400'
                  }`}
                />

                <span className="text-slate-400">

                  {loading
                    ? 'Connecting to API...'
                    : error
                      ? 'API request failed'
                      : 'API connected'}

                </span>

              </div>

            </header>

            {/* Error message */}

            {error && (

              <div className="mb-6 rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-red-400">

                {error}

                <button
                  type="button"
                  onClick={refreshDashboard}
                  disabled={loading}
                  className="ml-4 underline disabled:opacity-50"
                >
                  Retry
                </button>

              </div>

            )}

            {/* Performance metrics */}

            <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-6">

              {metrics.map(({ label, icon: Icon, value, color }) => (

                <div
                  key={label}
                  className="bg-slate-900 border border-slate-800 rounded-xl p-6"
                >

                  <div className="flex justify-between items-center">

                    <p className="text-slate-400 text-sm">
                      {label}
                    </p>

                    <Icon
                      size={20}
                      className="text-emerald-400"
                    />

                  </div>

                  <p className={`text-3xl font-bold mt-4 ${color}`}>

                    {loading
                      ? '...'
                      : error
                        ? '—'
                        : value}

                  </p>

                  <p className="text-xs text-slate-500 mt-2">

                    {loading
                      ? 'Loading data...'
                      : error
                        ? 'Data unavailable'
                        : 'From trading journal'}

                  </p>

                </div>

              ))}

            </div>

            {/* Equity curve */}

            <section className="mt-8 bg-slate-900 border border-slate-800 rounded-xl p-6">

              <h3 className="text-xl font-semibold">
                Equity Curve
              </h3>

              <p className="text-slate-400 text-sm mt-2">
                Cumulative trading performance
              </p>

              <div className="h-80 mt-6">

                {loading ? (

                  <div className="h-full flex items-center justify-center text-slate-500">
                    Loading performance data...
                  </div>

                ) : error ? (

                  <div className="h-full flex items-center justify-center text-red-400">
                    Unable to load equity curve.
                  </div>

                ) : chartData.length <= 1 ? (

                  <div className="h-full flex items-center justify-center text-slate-500">
                    No trading data available.
                  </div>

                ) : (

                  <ResponsiveContainer width="100%" height="100%">

                    <AreaChart data={chartData}>

                      <defs>

                        <linearGradient
                          id="equityGradient"
                          x1="0"
                          y1="0"
                          x2="0"
                          y2="1"
                        >

                          <stop
                            offset="5%"
                            stopColor="#10b981"
                            stopOpacity={0.3}
                          />

                          <stop
                            offset="95%"
                            stopColor="#10b981"
                            stopOpacity={0}
                          />

                        </linearGradient>

                      </defs>

                      <CartesianGrid
                        strokeDasharray="3 3"
                        stroke="#334155"
                        vertical={false}
                      />

                      <XAxis
                        dataKey="trade"
                        stroke="#94a3b8"
                        tickFormatter={(value) =>
                          value === 0
                            ? 'Start'
                            : `Trade ${value}`
                        }
                      />

                      <YAxis
                        stroke="#94a3b8"
                        tickFormatter={(value) => `$${value}`}
                      />

                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#0f172a',
                          border: '1px solid #334155',
                          borderRadius: '8px',
                          color: '#f1f5f9',
                        }}
                      />

                      <Area
                        type="linear"
                        dataKey="equity"
                        name="Cumulative P/L"
                        stroke="#10b981"
                        strokeWidth={3}
                        fill="url(#equityGradient)"
                        dot={{
                          r: 4,
                          fill: '#10b981',
                        }}
                        activeDot={{ r: 6 }}
                      />

                    </AreaChart>

                  </ResponsiveContainer>

                )}

              </div>

            </section>

            {/* Recent trades */}

            <section className="mt-8 bg-slate-900 border border-slate-800 rounded-xl p-6">

              <div className="flex items-center justify-between mb-6">

                <div>

                  <h3 className="text-xl font-semibold">
                    Recent Trades
                  </h3>

                  <p className="text-slate-400 text-sm mt-2">
                    Your latest recorded trading activity
                  </p>

                </div>

                <button
                  type="button"
                  onClick={() => setActivePage('journal')}
                  className="text-sm text-emerald-400 hover:text-emerald-300 transition-colors"
                >
                  View All Trades
                </button>

              </div>

              {loading ? (

                <div className="py-12 text-center text-slate-500">
                  Loading trades...
                </div>

              ) : error ? (

                <div className="py-12 text-center text-red-400">
                  Unable to load trade history.
                </div>

              ) : recentTrades.length === 0 ? (

                <div className="py-12 text-center text-slate-500">

                  <p>No trades recorded yet.</p>

                  <button
                    type="button"
                    onClick={() => setActivePage('journal')}
                    className="mt-4 text-emerald-400 hover:text-emerald-300"
                  >
                    Open Trade Journal
                  </button>

                </div>

              ) : (

                <div className="overflow-x-auto">

                  <table className="w-full text-sm text-left whitespace-nowrap">

                    <thead className="text-slate-400 border-b border-slate-800">

                      <tr>

                        {[
                          'Symbol',
                          'Direction',
                          'Entry',
                          'Exit',
                          'Quantity',
                          'Risk / Reward',
                          'Profit / Loss',
                          'Result',
                        ].map((heading) => (

                          <th
                            key={heading}
                            className="px-4 py-4 font-medium"
                          >
                            {heading}
                          </th>

                        ))}

                      </tr>

                    </thead>

                    <tbody>

                      {recentTrades.map((trade) => (

                        <tr
                          key={trade.id}
                          className="border-b border-slate-800 last:border-0 hover:bg-slate-800/40 transition-colors"
                        >

                          <td className="px-4 py-4 font-semibold">
                            {trade.symbol}
                          </td>

                          <td className="px-4 py-4">

                            <span
                              className={`rounded-md px-2.5 py-1 text-xs font-semibold ${
                                trade.direction === 'buy'
                                  ? 'bg-emerald-500/10 text-emerald-400'
                                  : 'bg-red-500/10 text-red-400'
                              }`}
                            >
                              {trade.direction.toUpperCase()}
                            </span>

                          </td>

                          <td className="px-4 py-4 text-slate-300">
                            {formatPrice(trade.entry)}
                          </td>

                          <td className="px-4 py-4 text-slate-300">
                            {formatPrice(trade.exit_price)}
                          </td>

                          <td className="px-4 py-4 text-slate-300">
                            {trade.quantity}
                          </td>

                          <td className="px-4 py-4 text-slate-300">
                            1:{trade.risk_reward.toFixed(2)}
                          </td>

                          <td
                            className={`px-4 py-4 font-semibold ${
                              trade.profit_loss > 0
                                ? 'text-emerald-400'
                                : trade.profit_loss < 0
                                  ? 'text-red-400'
                                  : 'text-slate-400'
                            }`}
                          >
                            {formatProfit(trade.profit_loss)}
                          </td>

                          <td className="px-4 py-4">

                            <span
                              className={`rounded-md px-2.5 py-1 text-xs font-semibold ${
                                trade.profit_loss > 0
                                  ? 'bg-emerald-500/10 text-emerald-400'
                                  : trade.profit_loss < 0
                                    ? 'bg-red-500/10 text-red-400'
                                    : 'bg-slate-800 text-slate-400'
                              }`}
                            >

                              {trade.profit_loss > 0
                                ? 'WIN'
                                : trade.profit_loss < 0
                                  ? 'LOSS'
                                  : 'BREAKEVEN'}

                            </span>

                          </td>

                        </tr>

                      ))}

                    </tbody>

                  </table>

                </div>

              )}

            </section>

          </>

        )}

      </main>

    </div>

  )
}

export default App
