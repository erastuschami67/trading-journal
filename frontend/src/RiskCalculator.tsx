
import { useState } from 'react'
import type { FormEvent } from 'react'

import {
  Calculator,
  Wallet,
  Target,
  ShieldAlert,
  TrendingUp,
  TrendingDown,
  RotateCcw,
} from 'lucide-react'

import { calculatePositionSize } from './api'

import type {
  PositionSizeInput,
  PositionSizeResult,
} from './api'

type Direction = 'buy' | 'sell'

type CalculatorForm = {
  account_balance: string
  risk_percentage: string
  entry: string
  stop_loss: string
  take_profit: string
}

const emptyForm: CalculatorForm = {
  account_balance: '',
  risk_percentage: '',
  entry: '',
  stop_loss: '',
  take_profit: '',
}

const inputClass =
  'w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-slate-100 outline-none focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500 disabled:opacity-50'

function formatMoney(value: number) {
  return value.toLocaleString('en-US', {
    style: 'currency',
    currency: 'USD',
  })
}

function formatNumber(value: number) {

  if (value !== 0 && Math.abs(value) < 0.00000001) {
    return value.toExponential(4)
  }

  return value.toLocaleString('en-US', {
    maximumFractionDigits: 8,
  })
}

function InputField({
  label,
  value,
  placeholder,
  onChange,
  disabled,
}: {
  label: string
  value: string
  placeholder: string
  onChange: (value: string) => void
  disabled: boolean
}) {

  return (

    <label className="block">

      <span className="mb-2 block text-sm font-medium text-slate-300">
        {label}
      </span>

      <input
        type="number"
        step="any"
        min="0"
        required
        value={value}
        placeholder={placeholder}
        disabled={disabled}
        onChange={(event) => onChange(event.target.value)}
        className={inputClass}
      />

    </label>

  )
}

function ResultCard({
  label,
  value,
  color = 'text-slate-100',
}: {
  label: string
  value: string
  color?: string
}) {

  return (

    <div className="rounded-xl border border-slate-800 bg-slate-950 p-5">

      <p className="text-sm text-slate-400">
        {label}
      </p>

      <p className={`mt-3 break-words text-2xl font-bold ${color}`}>
        {value}
      </p>

    </div>

  )
}

export default function RiskCalculator() {

  const [form, setForm] =
    useState<CalculatorForm>(emptyForm)

  const [direction, setDirection] =
    useState<Direction>('buy')

  const [result, setResult] =
    useState<PositionSizeResult | null>(null)

  const [loading, setLoading] =
    useState(false)

  const [error, setError] =
    useState<string | null>(null)

  function updateField(
    field: keyof CalculatorForm,
    value: string
  ) {

    setForm((previous) => ({
      ...previous,
      [field]: value,
    }))

    setError(null)
    setResult(null)

  }

  function changeDirection(value: Direction) {

    setDirection(value)
    setResult(null)
    setError(null)

  }

  function resetCalculator() {

    setForm(emptyForm)
    setDirection('buy')
    setResult(null)
    setError(null)

  }

  function loadExample() {

    setForm({
      account_balance: '1000',
      risk_percentage: '1',
      entry: '2500',
      stop_loss: '2490',
      take_profit: '2530',
    })

    setDirection('buy')
    setResult(null)
    setError(null)

  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {

    event.preventDefault()

    if (loading) return

    setError(null)
    setResult(null)

    const payload: PositionSizeInput = {

      account_balance: Number(form.account_balance),

      risk_percentage: Number(form.risk_percentage),

      entry: Number(form.entry),

      stop_loss: Number(form.stop_loss),

      take_profit: Number(form.take_profit),

      direction,

    }

    const numbers = [
      payload.account_balance,
      payload.risk_percentage,
      payload.entry,
      payload.stop_loss,
      payload.take_profit,
    ]

    if (numbers.some(
      (value) => !Number.isFinite(value) || value <= 0
    )) {

      setError('All numeric fields must be greater than zero.')

      return

    }

    if (payload.risk_percentage > 100) {

      setError('Risk percentage cannot exceed 100.')

      return

    }

    if (
      direction === 'buy' &&
      !(
        payload.stop_loss < payload.entry &&
        payload.entry < payload.take_profit
      )
    ) {

      setError(
        'For a BUY trade, stop loss must be below entry and take profit must be above entry.'
      )

      return

    }

    if (
      direction === 'sell' &&
      !(
        payload.take_profit < payload.entry &&
        payload.entry < payload.stop_loss
      )
    ) {

      setError(
        'For a SELL trade, take profit must be below entry and stop loss must be above entry.'
      )

      return

    }

    setLoading(true)

    try {

      const calculation =
        await calculatePositionSize(payload)

      setResult(calculation)

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : 'Unable to calculate position size.'
      )

    } finally {

      setLoading(false)

    }

  }

  return (

    <div className="space-y-6">

      {/* Page header */}

      <header className="flex flex-wrap items-start justify-between gap-4">

        <div>

          <div className="flex items-center gap-3">

            <Calculator
              size={30}
              className="text-emerald-400"
            />

            <h2 className="text-3xl font-bold">
              Risk Calculator
            </h2>

          </div>

          <p className="mt-2 text-slate-400">
            Calculate position size, planned risk and potential trade returns.
          </p>

        </div>

        <button
          type="button"
          onClick={resetCalculator}
          disabled={loading}
          className="flex items-center gap-2 rounded-lg border border-slate-700 px-4 py-2 text-sm text-slate-300 transition-colors hover:bg-slate-800 disabled:opacity-50"
        >

          <RotateCcw size={16} />

          Reset

        </button>

      </header>

      <div className="grid items-start gap-6 xl:grid-cols-2">

        {/* Calculator input panel */}

        <section className="rounded-xl border border-slate-800 bg-slate-900 p-6">

          <div className="mb-6 flex flex-wrap items-center justify-between gap-3">

            <h3 className="text-xl font-semibold">
              Trade Parameters
            </h3>

            <button
              type="button"
              onClick={loadExample}
              disabled={loading}
              className="text-sm text-emerald-400 hover:text-emerald-300 disabled:opacity-50"
            >
              Load example
            </button>

          </div>

          <form
            onSubmit={handleSubmit}
            noValidate
            className="space-y-6"
          >

            {/* Trade direction */}

            <div>

              <p className="mb-3 text-sm font-medium text-slate-300">
                Trade Direction
              </p>

              <div className="grid grid-cols-2 gap-3">

                <button
                  type="button"
                  disabled={loading}
                  aria-pressed={direction === 'buy'}
                  onClick={() => changeDirection('buy')}
                  className={`flex items-center justify-center gap-2 rounded-lg border p-3 font-semibold transition-colors ${
                    direction === 'buy'
                      ? 'border-emerald-500 bg-emerald-500/10 text-emerald-400'
                      : 'border-slate-700 bg-slate-950 text-slate-400 hover:bg-slate-800'
                  }`}
                >

                  <TrendingUp size={20} />

                  BUY / LONG

                </button>

                <button
                  type="button"
                  disabled={loading}
                  aria-pressed={direction === 'sell'}
                  onClick={() => changeDirection('sell')}
                  className={`flex items-center justify-center gap-2 rounded-lg border p-3 font-semibold transition-colors ${
                    direction === 'sell'
                      ? 'border-red-500 bg-red-500/10 text-red-400'
                      : 'border-slate-700 bg-slate-950 text-slate-400 hover:bg-slate-800'
                  }`}
                >

                  <TrendingDown size={20} />

                  SELL / SHORT

                </button>

              </div>

            </div>

            {/* Account settings */}

            <div className="grid gap-4 sm:grid-cols-2">

              <InputField
                label="Account Balance ($)"
                value={form.account_balance}
                placeholder="1000"
                disabled={loading}
                onChange={(value) =>
                  updateField('account_balance', value)
                }
              />

              <InputField
                label="Risk Percentage (%)"
                value={form.risk_percentage}
                placeholder="1"
                disabled={loading}
                onChange={(value) =>
                  updateField('risk_percentage', value)
                }
              />

            </div>

            {/* Trade prices */}

            <InputField
              label="Entry Price"
              value={form.entry}
              placeholder="2500"
              disabled={loading}
              onChange={(value) =>
                updateField('entry', value)
              }
            />

            <div className="grid gap-4 sm:grid-cols-2">

              <InputField
                label="Stop Loss"
                value={form.stop_loss}
                placeholder="Stop price"
                disabled={loading}
                onChange={(value) =>
                  updateField('stop_loss', value)
                }
              />

              <InputField
                label="Take Profit"
                value={form.take_profit}
                placeholder="Target price"
                disabled={loading}
                onChange={(value) =>
                  updateField('take_profit', value)
                }
              />

            </div>

            {/* Error message */}

            {error && (

              <div
                role="alert"
                className="flex items-start gap-3 rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-400"
              >

                <ShieldAlert
                  size={20}
                  className="shrink-0"
                />

                {error}

              </div>

            )}

            {/* Calculate button */}

            <button
              type="submit"
              disabled={loading}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-emerald-500 px-4 py-3 font-semibold text-slate-950 transition-colors hover:bg-emerald-400 disabled:cursor-not-allowed disabled:opacity-50"
            >

              <Calculator size={20} />

              {loading
                ? 'Calculating...'
                : 'Calculate Position Size'}

            </button>

          </form>

        </section>

        {/* Calculation results */}

        <section className="rounded-xl border border-slate-800 bg-slate-900 p-6">

          <h3 className="mb-6 text-xl font-semibold">
            Calculation Results
          </h3>

          {loading ? (

            <div
              role="status"
              className="flex min-h-80 items-center justify-center text-slate-400"
            >
              Calculating trade parameters...
            </div>

          ) : result === null ? (

            <div className="flex min-h-80 flex-col items-center justify-center text-center">

              <Calculator
                size={48}
                className="mb-4 text-slate-600"
              />

              <h4 className="text-lg font-medium text-slate-300">
                No calculation yet
              </h4>

              <p className="mt-2 max-w-xs text-sm text-slate-500">
                Enter your trade parameters and calculate your position size.
              </p>

            </div>

          ) : (

            <div className="space-y-5" aria-live="polite">

              {/* Position size summary */}

              <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-6">

                <div className="flex items-center justify-between">

                  <p className="text-sm text-slate-400">
                    Calculated Position Size
                  </p>

                  <Target
                    size={22}
                    className="text-emerald-400"
                  />

                </div>

                <p className="mt-3 break-words text-4xl font-bold text-emerald-400">
                  {formatNumber(result.position_size)}
                </p>

                <p className="mt-2 text-sm text-slate-400">
                  Asset units
                </p>

              </div>

              {/* Performance results */}

              <div className="grid gap-3 sm:grid-cols-2">

                <ResultCard
                  label="Risk Amount"
                  value={formatMoney(result.risk_amount)}
                  color="text-red-400"
                />

                <ResultCard
                  label="Risk / Reward"
                  value={`1:${result.risk_reward.toFixed(2)}`}
                  color="text-emerald-400"
                />

                <ResultCard
                  label="Potential Profit"
                  value={`+${formatMoney(result.potential_profit)}`}
                  color="text-emerald-400"
                />

                <ResultCard
                  label="Potential Loss"
                  value={`-${formatMoney(result.potential_loss)}`}
                  color="text-red-400"
                />

                <ResultCard
                  label="Position Notional Value"
                  value={formatMoney(result.position_value)}
                />

                <ResultCard
                  label="Stop Loss Distance"
                  value={formatNumber(result.stop_distance)}
                />

              </div>

              {/* Risk and reward comparison */}

              <div className="rounded-xl border border-slate-800 bg-slate-950 p-5">

                <h4 className="mb-4 font-semibold">
                  Risk vs Reward
                </h4>

                <div className="mb-2 flex justify-between text-sm">

                  <span className="text-red-400">
                    Risk
                  </span>

                  <span className="text-emerald-400">
                    Reward
                  </span>

                </div>

                <div className="flex h-4 overflow-hidden rounded-full">

                  <div
                    className="bg-red-500"
                    style={{
                      width: `${100 / (1 + result.risk_reward)}%`,
                    }}
                  />

                  <div
                    className="bg-emerald-500"
                    style={{
                      width: `${100 - 100 / (1 + result.risk_reward)}%`,
                    }}
                  />

                </div>

                <div className="mt-3 flex justify-between text-sm">

                  <span>
                    {formatMoney(result.potential_loss)}
                  </span>

                  <span>
                    {formatMoney(result.potential_profit)}
                  </span>

                </div>

              </div>

              {/* Notional value warning */}

              {result.position_value > result.account_balance && (

                <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-4 text-sm text-amber-400">

                  The position notional value exceeds the account balance.
                  Margin and borrowing requirements are not calculated.

                </div>

              )}

            </div>

          )}

        </section>

      </div>

      {/* Calculation limitations */}

      <section className="flex items-start gap-4 rounded-xl border border-slate-800 bg-slate-900 p-5">

        <Wallet
          size={24}
          className="shrink-0 text-slate-400"
        />

        <div>

          <h4 className="font-semibold">
            Calculation assumptions
          </h4>

          <p className="mt-2 text-sm leading-relaxed text-slate-400">
            Position sizes are calculated in asset units, not broker-specific
            lots. Prices and account balance must use the same currency,
            assumed to be USD. Results exclude leverage, margin requirements,
            commissions, slippage and contract multipliers. Actual execution
            losses may differ from the calculated stop loss.
          </p>

        </div>

      </section>

    </div>

  )
}
