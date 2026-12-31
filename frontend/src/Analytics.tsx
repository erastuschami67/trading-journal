
import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'

import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  Cell,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from 'recharts'

import {
  getAnalyticsSummary,
  getAdvancedAnalytics,
  getTrades,
} from './api'

import type { AnalyticsSummary, Trade } from './api'

type Snapshot = {
  summary: AnalyticsSummary
  advanced: Awaited<ReturnType<typeof getAdvancedAnalytics>>
  trades: Trade[]
}

type Performance = {
  name: string
  count: number
  wins: number
  net: number
}

const money = (value: number) =>
  `${value < 0 ? '-' : value > 0 ? '+' : ''}$${Math.abs(value).toFixed(2)}`

const moneyColor = (value: number) =>
  value > 0
    ? 'text-emerald-400'
    : value < 0
      ? 'text-red-400'
      : 'text-slate-300'

const tooltipStyle = {
  backgroundColor: '#0f172a',
  border: '1px solid #334155',
  borderRadius: '8px',
  color: '#f1f5f9',
}

const tickStyle = {
  fill: '#94a3b8',
  fontSize: 12,
}

function aggregate(
  trades: Trade[],
  group: (trade: Trade) => string
): Performance[] {
  const groups = new Map<string, Performance>()

  for (const trade of trades) {
    const name = group(trade)

    const result = groups.get(name) ?? {
      name,
      count: 0,
      wins: 0,
      net: 0,
    }

    result.count += 1
    result.wins += trade.profit_loss > 0 ? 1 : 0
    result.net += trade.profit_loss

    groups.set(name, result)
  }

  return [...groups.values()].sort(
    (a, b) => b.net - a.net || a.name.localeCompare(b.name)
  )
}

function Panel({
  title,
  children,
}: {
  title: string
  children: ReactNode
}) {
  return (
    <section className="min-w-0 rounded-xl border border-slate-800 bg-slate-900 p-5">
      <h3 className="mb-5 text-lg font-semibold">
        {title}
      </h3>

      {children}
    </section>
  )
}

function Metric({
  label,
  value,
  color = 'text-slate-100',
}: {
  label: string
  value: string
  color?: string
}) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">

      <p className="text-sm text-slate-400">
        {label}
      </p>

      <p className={`mt-2 text-2xl font-bold ${color}`}>
        {value}
      </p>

    </div>
  )
}

function PerformanceTable({
  rows,
}: {
  rows: Performance[]
}) {
  return (
    <div className="overflow-x-auto">

      <table className="w-full text-sm whitespace-nowrap">

        <thead className="text-left text-slate-400">

          <tr>
            <th className="py-3 pr-3 font-medium">Group</th>
            <th className="py-3 pr-3 font-medium">Trades</th>
            <th className="py-3 pr-3 font-medium">Win rate</th>
            <th className="py-3 text-right font-medium">Net P/L</th>
          </tr>

        </thead>

        <tbody>

          {rows.map((row) => (

            <tr
              key={row.name}
              className="border-t border-slate-800"
            >

              <td className="py-3 pr-3 font-medium">
                {row.name}
              </td>

              <td className="py-3 pr-3 text-slate-300">
                {row.count}
              </td>

              <td className="py-3 pr-3 text-slate-300">
                {(100 * row.wins / row.count).toFixed(1)}%
              </td>

              <td
                className={`py-3 text-right font-semibold ${moneyColor(row.net)}`}
              >
                {money(row.net)}
              </td>

            </tr>

          ))}

        </tbody>

      </table>

    </div>
  )
}

function buildDrawdown(equityCurve: number[]) {

  let peak = 0

  const points: {
    trade: number
    drawdown: number
  }[] = []

  for (const [index, equity] of equityCurve.entries()) {

    peak = Math.max(peak, equity)

    points.push({
      trade: index,
      drawdown: peak - equity,
    })

  }

  return points

}


export default function Analytics() {

  const [data, setData] = useState<Snapshot | null>(null)

  const [error, setError] = useState<string | null>(null)

  const [loading, setLoading] = useState(true)

  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {

    let active = true

    async function load() {

      try {

        const [summary, advanced, trades] =
          await Promise.all([
            getAnalyticsSummary(),
            getAdvancedAnalytics(),
            getTrades(),
          ])

        if (active) {
          setData({ summary, advanced, trades })
          setError(null)
        }

      } catch (err) {

        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : 'Could not load analytics.'
          )
        }

      } finally {

        if (active) setLoading(false)

      }
    }

    void load()

    return () => {
      active = false
    }

  }, [refreshKey])

  function refresh() {
    setLoading(true)
    setError(null)
    setRefreshKey((key) => key + 1)
  }

  const summary = data?.summary

  const advanced = data?.advanced

  const trades = data?.trades ?? []

  const orderedTrades = [...trades].sort(
    (a, b) => a.id - b.id
  )

  const bySymbol = aggregate(
    trades,
    (trade) => trade.symbol.toUpperCase()
  )

  const bySide = aggregate(
    trades,
    (trade) => trade.direction.toUpperCase()
  )

  const drawdown = buildDrawdown(
    advanced?.equity_curve ?? []
  )

  const tradeProfit = orderedTrades.map((trade) => ({
    name: `#${trade.id}`,
    profit: trade.profit_loss,
  }))

  const planned = trades.filter(
    (trade) =>
      Number.isFinite(trade.risk_reward) &&
      trade.risk_reward >= 0
  )

  const averagePlanned = planned.length
    ? planned.reduce(
        (sum, trade) => sum + trade.risk_reward,
        0
      ) / planned.length
    : null

  const outcomes = summary
    ? [
        {
          name: 'Wins',
          count: summary.winning_trades,
          color: 'bg-emerald-500',
        },
        {
          name: 'Losses',
          count: summary.losing_trades,
          color: 'bg-red-500',
        },
        {
          name: 'Breakeven',
          count: summary.breakeven_trades,
          color: 'bg-slate-500',
        },
      ]
    : []

  return (

    <div className="space-y-6">

      <header className="flex flex-wrap items-start justify-between gap-4">

        <div>

          <h2 className="text-3xl font-bold">
            Trading Analytics
          </h2>

          <p className="mt-2 text-slate-400">
            Analyze your trade results, risk and performance.
          </p>

        </div>

        <button
          type="button"
          onClick={refresh}
          disabled={loading}
          className="rounded-lg border border-slate-700 px-4 py-2 text-sm hover:bg-slate-800 disabled:opacity-50"
        >
          {loading ? 'Loading...' : 'Refresh analytics'}
        </button>

      </header>

      {loading && (
        <p role="status" className="text-slate-400">
          Loading trading analytics...
        </p>
      )}

      {!loading && error && (

        <div
          role="alert"
          className="rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-red-400"
        >

          {error}

          <button
            type="button"
            onClick={refresh}
            className="ml-2 underline"
          >
            Retry
          </button>

        </div>

      )}

      {!loading && !error && summary && advanced && (

        <>

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">

            <Metric
              label="Net P/L"
              value={money(summary.net_profit)}
              color={moneyColor(summary.net_profit)}
            />

            <Metric
              label="Win rate"
              value={`${summary.win_rate.toFixed(1)}%`}
            />

            <Metric
              label="Profit factor"
              value={summary.profit_factor?.toFixed(2) ?? 'N/A'}
            />

            <Metric
              label="Total trades"
              value={String(summary.total_trades)}
            />

            <Metric
              label="Maximum drawdown"
              value={`$${Math.abs(advanced.max_drawdown).toFixed(2)}`}
              color="text-red-400"
            />

            <Metric
              label="Longest winning streak"
              value={String(advanced.longest_winning_streak)}
              color="text-emerald-400"
            />

            <Metric
              label="Longest losing streak"
              value={String(advanced.longest_losing_streak)}
              color="text-red-400"
            />

            <Metric
              label="Average planned risk/reward"
              value={
                averagePlanned === null
                  ? 'N/A'
                  : `1:${averagePlanned.toFixed(2)}`
              }
            />

            <Metric
              label="Gross profit"
              value={money(summary.gross_profit)}
              color="text-emerald-400"
            />

            <Metric
              label="Gross loss"
              value={money(-Math.abs(summary.gross_loss))}
              color="text-red-400"
            />

            <Metric
              label="Average win"
              value={money(summary.average_win)}
              color="text-emerald-400"
            />

            <Metric
              label="Expectancy per trade"
              value={money(summary.expectancy)}
              color={moneyColor(summary.expectancy)}
            />

          </div>

          {summary.total_trades === 0 ? (

            <Panel title="No trades recorded">

              <p className="text-slate-400">
                Add a completed trade in Trade Journal to see your performance here.
              </p>

            </Panel>

          ) : (

            <>

              <div className="grid gap-4 lg:grid-cols-2">

                <Panel title="Drawdown">

                  <div className="h-64">

                    <ResponsiveContainer width="100%" height="100%">

                      <AreaChart
                        data={drawdown}
                        margin={{
                          top: 8,
                          right: 12,
                          left: 0,
                          bottom: 8,
                        }}
                      >

                        <CartesianGrid
                          stroke="#1e293b"
                          strokeDasharray="3 3"
                        />

                        <XAxis
                          dataKey="trade"
                          tick={tickStyle}
                        />

                        <YAxis tick={tickStyle} />

                        <Tooltip contentStyle={tooltipStyle} />

                        <Area
                          type="linear"
                          dataKey="drawdown"
                          name="Drawdown ($)"
                          stroke="#f87171"
                          fill="#ef4444"
                          fillOpacity={0.2}
                        />

                      </AreaChart>

                    </ResponsiveContainer>

                  </div>

                  <p className="mt-3 text-xs text-slate-400">
                    Decline from the previous peak of cumulative trade P/L;
                    not percentage account drawdown.
                  </p>

                </Panel>

                <Panel title="Win / loss distribution">

                  <div className="mb-6 flex h-5 overflow-hidden rounded-full bg-slate-800">

                    {outcomes.map((outcome) => (

                      <div
                        key={outcome.name}
                        title={`${outcome.name}: ${outcome.count}`}
                        className={outcome.color}
                        style={{
                          width: `${100 * outcome.count / summary.total_trades}%`,
                        }}
                      />

                    ))}

                  </div>

                  <div className="space-y-4">

                    {outcomes.map((outcome) => (

                      <div
                        key={outcome.name}
                        className="flex items-center justify-between text-sm"
                      >

                        <span className="flex items-center gap-2">

                          <span
                            className={`h-3 w-3 rounded-full ${outcome.color}`}
                          />

                          {outcome.name}

                        </span>

                        <span className="font-semibold">

                          {outcome.count} (
                          {(100 * outcome.count / summary.total_trades).toFixed(1)}%)

                        </span>

                      </div>

                    ))}

                  </div>

                </Panel>

              </div>

              <div className="grid gap-4 lg:grid-cols-2">

                <Panel title="Performance by symbol">
                  <PerformanceTable rows={bySymbol} />
                </Panel>

                <Panel title="Performance by direction">
                  <PerformanceTable rows={bySide} />
                </Panel>

              </div>

              <Panel title="Individual trade profitability">

                <div className="h-72">

                  <ResponsiveContainer width="100%" height="100%">

                    <BarChart
                      data={tradeProfit}
                      margin={{
                        top: 8,
                        right: 12,
                        left: 0,
                        bottom: 8,
                      }}
                    >

                      <CartesianGrid
                        stroke="#1e293b"
                        strokeDasharray="3 3"
                      />

                      <XAxis
                        dataKey="name"
                        tick={tickStyle}
                      />

                      <YAxis tick={tickStyle} />

                      <Tooltip contentStyle={tooltipStyle} />

                      <ReferenceLine
                        y={0}
                        stroke="#64748b"
                      />

                      <Bar
                        dataKey="profit"
                        name="Profit / loss ($)"
                      >

                        {tradeProfit.map((trade) => (

                          <Cell
                            key={trade.name}
                            fill={
                              trade.profit > 0
                                ? '#34d399'
                                : trade.profit < 0
                                  ? '#f87171'
                                  : '#64748b'
                            }
                          />

                        ))}

                      </Bar>

                    </BarChart>

                  </ResponsiveContainer>

                </div>

              </Panel>

            </>

          )}

          <p className="text-xs text-slate-500">
            Amounts use the journal's recorded P/L in a common currency,
            displayed as USD. Planned risk/reward is calculated from recorded
            trade plans, not realized returns.
          </p>

        </>

      )}

    </div>

  )
}
