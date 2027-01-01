import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";

import {
  Plus,
  Search,
  Pencil,
  Eye,
  Trash2,
  X,
  RefreshCw,
  BookOpen,
  TrendingUp,
  Target,
  Wallet,
  AlertCircle,
  Download,
  CheckCircle2,
} from "lucide-react";

import {
  getTrades,
  createTrade,
  updateTrade,
  deleteTrade,
  downloadTradesCSV,
} from "./api";

import type { Trade, TradeInput } from "./api";

interface TradeJournalProps {
  onTradesChanged?: () => void;
}

type TradeForm = {
  symbol: string;
  direction: "buy" | "sell";
  entry: string;
  stop_loss: string;
  take_profit: string;
  quantity: string;
  exit_price: string;
  strategy: string;
  timeframe: string;
  trading_session: string;
  setup_tags: string[];
  plan_followed: "" | "yes" | "no" | "partial";
  notes: string;
};

type ExportMode = "all" | "filtered";

const JOURNAL_FILTER_FIELDS = [
  { key: "strategy", label: "Strategy" },
  { key: "timeframe", label: "Timeframe" },
  { key: "trading_session", label: "Trading Session" },
] as const;

type JournalFilterField =
  typeof JOURNAL_FILTER_FIELDS[number]["key"];

type JournalFilters = Record<JournalFilterField, string>;

const EMPTY_JOURNAL_FILTERS: JournalFilters = {
  strategy: "",
  timeframe: "",
  trading_session: "",
};

function journalFilterKey(value: string | null | undefined): string {

  const normalized = value?.trim().toLowerCase();

  return normalized
    ? `value:${normalized}`
    : "unrecorded";
}

function getJournalFilterOptions(
  trades: Trade[],
  field: JournalFilterField,
  selected: string,
) {

  const options = new Map<string, string>();

  for (const trade of trades) {

    const value = trade[field]?.trim();

    if (value) {

      const key = journalFilterKey(value);

      if (!options.has(key)) {
        options.set(key, value);
      }
    }
  }

  if (selected.startsWith("value:") && !options.has(selected)) {
    options.set(selected, selected.slice(6));
  }

  return [...options.entries()].sort(
    (a, b) => a[1].localeCompare(b[1], undefined, {
      numeric: true,
      sensitivity: "base",
    })
  );
}

const EMPTY_FORM: TradeForm = {
  symbol: "",
  direction: "buy",
  entry: "",
  stop_loss: "",
  take_profit: "",
  quantity: "",
  exit_price: "",
  strategy: "",
  timeframe: "",
  trading_session: "",
  setup_tags: [],
  plan_followed: "",
  notes: "",
};

const JOURNAL_TEXT_FIELDS = [
  {
    key: "strategy",
    label: "Strategy",
    placeholder: "e.g. Smart Money Concepts",
    maxLength: 120,
  },
  {
    key: "timeframe",
    label: "Timeframe",
    placeholder: "e.g. M15",
    maxLength: 32,
  },
  {
    key: "trading_session",
    label: "Trading Session",
    placeholder: "e.g. London",
    maxLength: 40,
  },
] as const;

const NUMERIC_FIELDS = [
  { key: "entry", label: "Entry Price" },
  { key: "stop_loss", label: "Stop Loss" },
  { key: "take_profit", label: "Take Profit" },
  { key: "quantity", label: "Quantity" },
  { key: "exit_price", label: "Exit Price" },
] as const;

const inputClass =
  "w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-slate-100 outline-none focus:border-emerald-500";

const panelClass =
  "rounded-xl border border-slate-800 bg-slate-900";

const exportButtonClass =
  "inline-flex items-center justify-center gap-2 rounded-lg border border-slate-700 px-4 py-2.5 text-sm font-medium text-slate-300 transition hover:border-emerald-500 hover:bg-emerald-500/10 hover:text-emerald-400 disabled:cursor-not-allowed disabled:opacity-40";

function formatMoney(value: number): string {
  const amount = Math.abs(value).toLocaleString(
    "en-US",
    {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }
  );

  return `${value < 0 ? "-" : value > 0 ? "+" : ""}$${amount}`;
}

function formatNumber(value: number): string {
  return value.toLocaleString("en-US", {
    maximumFractionDigits: 8,
  });
}

function getResult(
  profit: number
): "WIN" | "LOSS" | "BREAKEVEN" {
  if (profit > 0) return "WIN";
  if (profit < 0) return "LOSS";
  return "BREAKEVEN";
}

function getErrorMessage(error: unknown): string {
  return error instanceof Error
    ? error.message
    : "An unexpected error occurred.";
}

interface JournalDetailsDialogProps {
  trade: Trade;
  onClose: () => void;
}

function JournalDetailsDialog({
  trade,
  onClose,
}: JournalDetailsDialogProps) {

  const dialogRef = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = dialogRef.current;

    if (dialog && !dialog.open) {
      dialog.showModal();
    }
  }, []);

  const adherence = trade.plan_followed;

  const adherenceLabel =
    adherence === "yes"
      ? "Yes"
      : adherence === "no"
        ? "No"
        : adherence === "partial"
          ? "Partially"
          : "Not recorded";

  const adherenceColor =
    adherence === "yes"
      ? "text-emerald-400"
      : adherence === "no"
        ? "text-red-400"
        : adherence === "partial"
          ? "text-amber-400"
          : "text-slate-400";

  const fields = [
    {
      label: "Strategy",
      value: trade.strategy,
    },
    {
      label: "Timeframe",
      value: trade.timeframe,
    },
    {
      label: "Trading Session",
      value: trade.trading_session,
    },
  ];

  const tags = trade.setup_tags ?? [];

  return (

    <dialog
      ref={dialogRef}
      onClose={onClose}
      aria-labelledby="journal-details-title"
      className="fixed inset-0 m-auto max-h-[90vh] w-[92vw] max-w-2xl overflow-y-auto rounded-2xl border border-slate-700 bg-slate-900 p-6 text-slate-100 shadow-2xl backdrop:bg-black/70 backdrop:backdrop-blur-sm"
    >

      <header className="mb-6 flex items-start justify-between gap-4">

        <div>

          <h2
            id="journal-details-title"
            className="text-2xl font-bold"
          >
            {trade.symbol} - Journal Details
          </h2>

          <p className="mt-2 text-sm text-slate-400">
            {trade.direction.toUpperCase()} / {getResult(trade.profit_loss)}
          </p>

        </div>

        <button
          type="button"
          autoFocus
          aria-label="Close journal details"
          onClick={() => dialogRef.current?.close()}
          className="rounded-lg p-2 text-slate-400 hover:bg-slate-800 hover:text-white"
        >
          <X size={22} />
        </button>

      </header>

      <dl className="grid grid-cols-1 gap-4 sm:grid-cols-2">

        {fields.map((field) => (

          <div
            key={field.label}
            className="min-w-0 rounded-xl border border-slate-800 bg-slate-950 p-4"
          >

            <dt className="text-sm text-slate-400">
              {field.label}
            </dt>

            <dd className="mt-2 break-words font-medium">
              {field.value || "Not recorded"}
            </dd>

          </div>

        ))}

        <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">

          <dt className="text-sm text-slate-400">
            Plan Followed
          </dt>

          <dd className={`mt-2 font-semibold ${adherenceColor}`}>
            {adherenceLabel}
          </dd>

        </div>

      </dl>

      <section className="mt-6">

        <h3 className="font-semibold">
          Setup Tags
        </h3>

        <div className="mt-3 flex flex-wrap gap-2">

          {tags.length > 0 ? (

            tags.map((tag, index) => (

              <span
                key={`${index}-${tag}`}
                className="max-w-full break-words rounded-md border border-emerald-500/20 bg-emerald-500/10 px-3 py-1.5 text-sm text-emerald-400"
              >
                {tag}
              </span>

            ))

          ) : (

            <p className="text-sm text-slate-500">
              No setup tags recorded.
            </p>

          )}

        </div>

      </section>

      <section className="mt-6">

        <h3 className="font-semibold">
          Trade Notes
        </h3>

        <div className="mt-3 whitespace-pre-wrap rounded-xl border border-slate-800 bg-slate-950 p-4 text-sm leading-relaxed text-slate-300 [overflow-wrap:anywhere]">
          {trade.notes || "No notes recorded."}
        </div>

      </section>

      <div className="mt-6 flex justify-end border-t border-slate-800 pt-5">

        <button
          type="button"
          onClick={() => dialogRef.current?.close()}
          className="rounded-lg border border-slate-700 px-5 py-2.5 font-medium text-slate-300 hover:bg-slate-800"
        >
          Close
        </button>

      </div>

    </dialog>

  );
}

export default function TradeJournal({
  onTradesChanged,
}: TradeJournalProps) {

  const [trades, setTrades] = useState<Trade[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [success, setSuccess] = useState("");

  // Export state

  const [exporting, setExporting] =
    useState<ExportMode | null>(null);

  const [exportError, setExportError] =
    useState("");

  const [exportSuccess, setExportSuccess] =
    useState("");

  // Search and filter state

  const [search, setSearch] = useState("");

  const [directionFilter, setDirectionFilter] =
    useState("all");

  const [resultFilter, setResultFilter] =
    useState("all");

  const [journalFilters, setJournalFilters] =
    useState<JournalFilters>(EMPTY_JOURNAL_FILTERS);

  const [planFilter, setPlanFilter] =
    useState("all");

  function clearFilters() {

    setSearch("");
    setDirectionFilter("all");
    setResultFilter("all");
    setJournalFilters(EMPTY_JOURNAL_FILTERS);
    setPlanFilter("all");
  }

  const hasActiveFilters =
    search.trim() !== "" ||
    directionFilter !== "all" ||
    resultFilter !== "all" ||
    planFilter !== "all" ||
    Object.values(journalFilters).some(Boolean);

  // Trade form state

  const [showForm, setShowForm] =
    useState(false);

  const [editingId, setEditingId] =
    useState<number | null>(null);

  const [detailsId, setDetailsId] =
    useState<number | null>(null);

  const [deleteTarget, setDeleteTarget] =
    useState<Trade | null>(null);

  const [form, setForm] =
    useState<TradeForm>(EMPTY_FORM);

  // Load trade records from the backend

  async function loadTrades() {
    setLoading(true);
    setError("");

    try {
      const data = await getTrades();

      setTrades(
        [...data].sort((a, b) => b.id - a.id)
      );
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    let active = true;

    getTrades()
      .then((data) => {
        if (active) {
          setTrades(
            [...data].sort((a, b) => b.id - a.id)
          );
        }
      })
      .catch((err: unknown) => {
        if (active) {
          setError(getErrorMessage(err));
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, []);

  // Performance metrics

  const totalTrades = trades.length;

  const winningTrades = trades.filter(
    (trade) => trade.profit_loss > 0
  ).length;

  const netProfit = trades.reduce(
    (total, trade) => total + trade.profit_loss,
    0
  );

  const winRate =
    totalTrades > 0
      ? (winningTrades / totalTrades) * 100
      : 0;

  // Search and filter trade records

  const filteredTrades = trades.filter((trade) => {
    const searchTerm = search.trim().toUpperCase();

    const matchesSearch = [
      trade.symbol,
      ...(trade.setup_tags ?? []),
    ].some((value) =>
      value.toUpperCase().includes(searchTerm)
    );

    const matchesDirection =
      directionFilter === "all" ||
      trade.direction === directionFilter;

    const matchesResult =
      resultFilter === "all" ||
      getResult(trade.profit_loss) === resultFilter;

    const matchesJournalFields =
      JOURNAL_FILTER_FIELDS.every(({ key }) =>
        !journalFilters[key] ||
        journalFilterKey(trade[key]) === journalFilters[key]
      );

    const matchesPlan =
      planFilter === "all" ||
      (trade.plan_followed ?? "not-recorded") === planFilter;

    return (
      matchesSearch &&
      matchesDirection &&
      matchesResult &&
      matchesJournalFields &&
      matchesPlan
    );
  });

  const exportBusy =
    loading || saving || exporting !== null;

  // Export all or filtered trades

  async function handleExport(
    mode: ExportMode
  ) {
    if (exportBusy) return;

    if (mode === "all" && totalTrades === 0) {
      return;
    }

    if (
      mode === "filtered" &&
      filteredTrades.length === 0
    ) {
      return;
    }

    setExporting(mode);
    setExportError("");
    setExportSuccess("");

    try {
      if (mode === "all") {

        await downloadTradesCSV();

        setExportSuccess(
          "Trade history CSV download started."
        );

      } else {

        const tradeIds = filteredTrades.map(
          (trade) => trade.id
        );

        await downloadTradesCSV(tradeIds);

        setExportSuccess(
          `CSV download started for ${tradeIds.length} filtered trade${tradeIds.length === 1 ? "" : "s"}.`
        );
      }

    } catch (err) {

      setExportError(getErrorMessage(err));

    } finally {

      setExporting(null);

    }
  }

  // Open the Add Trade form

  function openAddForm() {
    setForm({ ...EMPTY_FORM });
    setEditingId(null);
    setFormError("");
    setSuccess("");
    setShowForm(true);
  }

  // Open the Edit Trade form

  function openEditForm(trade: Trade) {
    setEditingId(trade.id);

    setForm({
      symbol: trade.symbol,
      direction: trade.direction,
      entry: String(trade.entry),
      stop_loss: String(trade.stop_loss),
      take_profit: String(trade.take_profit),
      quantity: String(trade.quantity),
      exit_price: String(trade.exit_price),
      strategy: trade.strategy ?? "",
      timeframe: trade.timeframe ?? "",
      trading_session: trade.trading_session ?? "",
      setup_tags: [...(trade.setup_tags ?? [])],
      plan_followed: trade.plan_followed ?? "",
      notes: trade.notes ?? "",
    });

    setFormError("");
    setSuccess("");
    setShowForm(true);
  }

  function closeForm() {
    if (saving) return;

    setShowForm(false);
    setEditingId(null);
    setForm({ ...EMPTY_FORM });
    setFormError("");
  }

  function updateField(
    field: Exclude<keyof TradeForm, "setup_tags">,
    value: string
  ) {
    setForm((previous) => ({
      ...previous,
      [field]: value,
    }));
  }

  // Validate and prepare the API payload

  function validateForm(): TradeInput {

    const payload: TradeInput = {
      symbol: form.symbol.trim().toUpperCase(),
      direction: form.direction,
      entry: Number(form.entry),
      stop_loss: Number(form.stop_loss),
      take_profit: Number(form.take_profit),
      quantity: Number(form.quantity),
      exit_price: Number(form.exit_price),
      strategy: form.strategy.trim() || null,
      timeframe: form.timeframe.trim() || null,
      trading_session: form.trading_session.trim() || null,
      setup_tags: form.setup_tags.map((tag) => tag.trim()).filter(Boolean),
      plan_followed: form.plan_followed || null,
      notes: form.notes.trim() || null,
    };

    if (!payload.symbol) {
      throw new Error("Symbol is required.");
    }

    const values = [
      payload.entry,
      payload.stop_loss,
      payload.take_profit,
      payload.quantity,
      payload.exit_price,
    ];

    if (
      values.some(
        (value) =>
          !Number.isFinite(value) || value <= 0
      )
    ) {
      throw new Error(
        "All numeric fields must be greater than zero."
      );
    }

    if (
      payload.direction === "buy" &&
      !(
        payload.stop_loss < payload.entry &&
        payload.entry < payload.take_profit
      )
    ) {
      throw new Error(
        "For BUY trades, stop loss must be below entry and take profit must be above entry."
      );
    }

    if (
      payload.direction === "sell" &&
      !(
        payload.take_profit < payload.entry &&
        payload.entry < payload.stop_loss
      )
    ) {
      throw new Error(
        "For SELL trades, take profit must be below entry and stop loss must be above entry."
      );
    }

    return payload;
  }

  // Save a new trade or update an existing trade

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    if (saving) return;

    setFormError("");
    setSuccess("");

    try {
      const payload = validateForm();

      setSaving(true);

      if (editingId !== null) {

        await updateTrade(editingId, payload);

        setSuccess("Trade updated successfully.");

      } else {

        await createTrade(payload);

        setSuccess("Trade added successfully.");

      }

      setShowForm(false);
      setEditingId(null);
      setForm({ ...EMPTY_FORM });

      await loadTrades();

      onTradesChanged?.();

    } catch (err) {

      setFormError(getErrorMessage(err));

    } finally {

      setSaving(false);

    }
  }

  // Delete a trade after confirmation

  async function handleDelete() {
    if (!deleteTarget || saving) return;

    setSaving(true);
    setError("");
    setSuccess("");

    try {

      await deleteTrade(deleteTarget.id);

      setDeleteTarget(null);

      setSuccess("Trade deleted successfully.");

      await loadTrades();

      onTradesChanged?.();

    } catch (err) {

      setError(getErrorMessage(err));

      setDeleteTarget(null);

    } finally {

      setSaving(false);

    }
  }

  // Estimated risk/reward

  const entry = Number(form.entry);
  const stopLoss = Number(form.stop_loss);
  const takeProfit = Number(form.take_profit);

  const risk = Math.abs(entry - stopLoss);
  const reward = Math.abs(takeProfit - entry);

  const validLevels =
    entry > 0 &&
    stopLoss > 0 &&
    takeProfit > 0 &&
    (form.direction === "buy"
      ? stopLoss < entry && entry < takeProfit
      : takeProfit < entry && entry < stopLoss);

  const estimatedRR =
    validLevels && risk > 0
      ? reward / risk
      : 0;

  const detailsTrade = trades.find(
    (trade) => trade.id === detailsId
  );

  const metrics = [
    {
      label: "Total Trades",
      value: String(totalTrades),
      icon: BookOpen,
      color: "text-slate-100",
    },
    {
      label: "Winning Trades",
      value: String(winningTrades),
      icon: TrendingUp,
      color: "text-emerald-400",
    },
    {
      label: "Win Rate",
      value: `${winRate.toFixed(1)}%`,
      icon: Target,
      color: "text-slate-100",
    },
    {
      label: "Net Profit / Loss",
      value: formatMoney(netProfit),
      icon: Wallet,
      color:
        netProfit >= 0
          ? "text-emerald-400"
          : "text-red-400",
    },
  ];

  return (
    <div className="space-y-6 text-slate-100">

      {/* Page header */}

      <div className="flex flex-wrap items-center justify-between gap-4">

        <div>
          <h1 className="text-3xl font-bold">
            Trade Journal
          </h1>

          <p className="mt-2 text-slate-400">
            Record, manage and review your trading activity.
          </p>
        </div>

        <button
          type="button"
          onClick={openAddForm}
          disabled={saving || exporting !== null}
          className="flex items-center gap-2 rounded-lg bg-emerald-600 px-5 py-3 font-semibold text-white transition hover:bg-emerald-500 disabled:opacity-50"
        >
          <Plus size={20} />
          Add Trade
        </button>

      </div>

      {/* Feedback messages */}

      {error && (
        <div
          role="alert"
          className="flex items-center gap-3 rounded-lg border border-red-900 bg-red-950/40 p-4 text-red-400"
        >
          <AlertCircle size={20} />

          <span>{error}</span>
        </div>
      )}

      {success && (
        <div
          role="status"
          className="flex items-center justify-between rounded-lg border border-emerald-900 bg-emerald-950/40 p-4 text-emerald-400"
        >
          <span>{success}</span>

          <button
            type="button"
            aria-label="Dismiss message"
            onClick={() => setSuccess("")}
          >
            <X size={18} />
          </button>
        </div>
      )}

      {/* Performance cards */}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

        {metrics.map((metric) => {
          const Icon = metric.icon;

          return (
            <div
              key={metric.label}
              className={`${panelClass} p-5`}
            >
              <div className="flex items-center justify-between">

                <p className="text-sm text-slate-400">
                  {metric.label}
                </p>

                <Icon
                  size={22}
                  className="text-emerald-400"
                />

              </div>

              <p
                className={`mt-4 text-2xl font-bold ${metric.color}`}
              >
                {loading || error
                  ? "—"
                  : metric.value}
              </p>

            </div>
          );
        })}

      </div>

      {/* Search and filters */}

      <div className={`${panelClass} p-4`}>

        <div className="flex flex-wrap items-center gap-3">

          <div className="relative min-w-48 flex-1">

            <Search
              size={18}
              className="absolute left-3 top-3.5 text-slate-500"
            />

            <input
              type="text"
              aria-label="Search trades by symbol or setup tag"
              placeholder="Search symbol or setup tag..."
              value={search}
              onChange={(event) =>
                setSearch(event.target.value)
              }
              className={`${inputClass} pl-10`}
            />

          </div>

          <select
            aria-label="Filter by direction"
            value={directionFilter}
            onChange={(event) =>
              setDirectionFilter(event.target.value)
            }
            className="rounded-lg border border-slate-700 bg-slate-950 px-4 py-3"
          >
            <option value="all">
              All Directions
            </option>

            <option value="buy">Buy</option>

            <option value="sell">Sell</option>
          </select>

          <select
            aria-label="Filter by result"
            value={resultFilter}
            onChange={(event) =>
              setResultFilter(event.target.value)
            }
            className="rounded-lg border border-slate-700 bg-slate-950 px-4 py-3"
          >
            <option value="all">
              All Results
            </option>

            <option value="WIN">Win</option>

            <option value="LOSS">Loss</option>

            <option value="BREAKEVEN">
              Breakeven
            </option>
          </select>

          <button
            type="button"
            title="Refresh trades"
            aria-label="Refresh trades"
            disabled={exportBusy}
            onClick={() => void loadTrades()}
            className="rounded-lg border border-slate-700 p-3 text-slate-400 hover:bg-slate-800 disabled:opacity-50"
          >
            <RefreshCw
              size={20}
              className={loading ? "animate-spin" : ""}
            />
          </button>

        </div>

        <div className="mt-4 border-t border-slate-800 pt-4">

          <div className="mb-3 flex items-center justify-between gap-3">

            <h3 className="text-sm font-medium text-slate-300">
              Journal Filters
            </h3>

            <button
              type="button"
              disabled={!hasActiveFilters}
              onClick={clearFilters}
              className="text-sm text-emerald-400 hover:text-emerald-300 disabled:opacity-40"
            >
              Clear filters
            </button>

          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">

            {JOURNAL_FILTER_FIELDS.map((field) => (

              <label
                key={field.key}
                className="min-w-0 space-y-2"
              >

                <span className="text-xs text-slate-400">
                  {field.label}
                </span>

                <select
                  aria-label={`Filter by ${field.label}`}
                  value={journalFilters[field.key]}
                  onChange={(event) => {

                    const value = event.target.value;

                    setJournalFilters((previous) => ({
                      ...previous,
                      [field.key]: value,
                    }));

                  }}
                  className={inputClass}
                >

                  <option value="">All</option>

                  <option value="unrecorded">
                    Not recorded
                  </option>

                  {getJournalFilterOptions(
                    trades,
                    field.key,
                    journalFilters[field.key],
                  ).map(([value, label]) => (

                    <option key={value} value={value}>
                      {label}
                    </option>

                  ))}

                </select>

              </label>

            ))}

            <label className="min-w-0 space-y-2">

              <span className="text-xs text-slate-400">
                Plan Followed
              </span>

              <select
                aria-label="Filter by plan adherence"
                value={planFilter}
                onChange={(event) =>
                  setPlanFilter(event.target.value)
                }
                className={inputClass}
              >

                <option value="all">All</option>
                <option value="yes">Yes</option>
                <option value="partial">Partially</option>
                <option value="no">No</option>
                <option value="not-recorded">Not recorded</option>

              </select>

            </label>

          </div>

        </div>

      </div>

      {/* Trade history table */}

      <div className={panelClass}>

        {/* Trade history header and export controls */}

        <div className="flex flex-wrap items-center justify-between gap-4 p-5">

          <div>

            <h2 className="text-xl font-semibold">
              Trade History
            </h2>

            <p className="mt-1 text-sm text-slate-400">
              Your recorded closed trades
            </p>

          </div>

          <div className="flex flex-wrap items-center gap-3">

            <span className="text-sm text-slate-400">
              {filteredTrades.length} of {totalTrades} trades
            </span>

            {/* Export all trades */}

            <button
              type="button"
              title="Download all trade records as CSV"
              disabled={
                exportBusy || totalTrades === 0
              }
              onClick={() =>
                void handleExport("all")
              }
              className={exportButtonClass}
            >

              {exporting === "all" ? (
                <RefreshCw
                  size={17}
                  className="animate-spin"
                />
              ) : (
                <Download size={17} />
              )}

              {exporting === "all"
                ? "Exporting..."
                : "Export All"}

            </button>

            {/* Export filtered trades */}

            <button
              type="button"
              title="Download matching trade records as CSV"
              disabled={
                exportBusy ||
                filteredTrades.length === 0
              }
              onClick={() =>
                void handleExport("filtered")
              }
              className={exportButtonClass}
            >

              {exporting === "filtered" ? (
                <RefreshCw
                  size={17}
                  className="animate-spin"
                />
              ) : (
                <Download size={17} />
              )}

              {exporting === "filtered"
                ? "Exporting..."
                : "Export Filtered"}

            </button>

          </div>

        </div>

        {/* Export error message */}

        {exportError && (

          <div
            role="alert"
            className="mx-5 mb-4 flex items-center gap-3 rounded-lg border border-red-900 bg-red-950/40 p-3 text-sm text-red-400"
          >

            <AlertCircle
              size={18}
              className="shrink-0"
            />

            <span className="flex-1">
              {exportError}
            </span>

            <button
              type="button"
              aria-label="Dismiss export error"
              onClick={() => setExportError("")}
            >
              <X size={18} />
            </button>

          </div>

        )}

        {/* Export success message */}

        {exportSuccess && (

          <div
            role="status"
            className="mx-5 mb-4 flex items-center gap-3 rounded-lg border border-emerald-900 bg-emerald-950/40 p-3 text-sm text-emerald-400"
          >

            <CheckCircle2
              size={18}
              className="shrink-0"
            />

            <span className="flex-1">
              {exportSuccess}
            </span>

            <button
              type="button"
              aria-label="Dismiss export message"
              onClick={() => setExportSuccess("")}
            >
              <X size={18} />
            </button>

          </div>

        )}

        {/* Trade table */}

        {loading ? (

          <div className="p-12 text-center text-slate-400">
            Loading trades...
          </div>

        ) : error && trades.length === 0 ? (

          <div className="p-12 text-center text-red-400">
            Unable to load trade records.
          </div>

        ) : filteredTrades.length === 0 ? (

          <div className="p-12 text-center text-slate-400">

            <BookOpen
              size={40}
              className="mx-auto mb-4 text-slate-600"
            />

            <p>No matching trades found.</p>

          </div>

        ) : (

          <div className="overflow-x-auto">

            <table className="w-full whitespace-nowrap text-left text-sm">

              <thead className="border-y border-slate-800 text-slate-400">

                <tr>
                  {[
                    "Symbol",
                    "Direction",
                    "Entry",
                    "Stop Loss",
                    "Take Profit",
                    "Exit",
                    "Quantity",
                    "Risk / Reward",
                    "Profit / Loss",
                    "Result",
                    "Actions",
                  ].map((heading) => (

                    <th
                      key={heading}
                      className="px-5 py-4 font-medium"
                    >
                      {heading}
                    </th>

                  ))}
                </tr>

              </thead>

              <tbody>

                {filteredTrades.map((trade) => {

                  const result = getResult(
                    trade.profit_loss
                  );

                  return (

                    <tr
                      key={trade.id}
                      className="border-b border-slate-800 transition last:border-b-0 hover:bg-slate-800/40"
                    >

                      <td className="px-5 py-4 font-semibold">
                        {trade.symbol}
                      </td>

                      <td className="px-5 py-4">

                        <span
                          className={`rounded-md px-2.5 py-1 text-xs font-semibold ${
                            trade.direction === "buy"
                              ? "bg-emerald-500/10 text-emerald-400"
                              : "bg-red-500/10 text-red-400"
                          }`}
                        >
                          {trade.direction.toUpperCase()}
                        </span>

                      </td>

                      <td className="px-5 py-4">
                        {formatNumber(trade.entry)}
                      </td>

                      <td className="px-5 py-4 text-red-400">
                        {formatNumber(trade.stop_loss)}
                      </td>

                      <td className="px-5 py-4 text-emerald-400">
                        {formatNumber(trade.take_profit)}
                      </td>

                      <td className="px-5 py-4">
                        {formatNumber(trade.exit_price)}
                      </td>

                      <td className="px-5 py-4">
                        {formatNumber(trade.quantity)}
                      </td>

                      <td className="px-5 py-4">
                        1:{trade.risk_reward.toFixed(2)}
                      </td>

                      <td
                        className={`px-5 py-4 font-semibold ${
                          trade.profit_loss > 0
                            ? "text-emerald-400"
                            : trade.profit_loss < 0
                              ? "text-red-400"
                              : "text-slate-400"
                        }`}
                      >
                        {formatMoney(trade.profit_loss)}
                      </td>

                      <td className="px-5 py-4">

                        <span
                          className={`rounded-md px-2.5 py-1 text-xs font-semibold ${
                            result === "WIN"
                              ? "bg-emerald-500/10 text-emerald-400"
                              : result === "LOSS"
                                ? "bg-red-500/10 text-red-400"
                                : "bg-slate-700 text-slate-300"
                          }`}
                        >
                          {result}
                        </span>

                      </td>

                      <td className="px-5 py-4">

                        <div className="flex items-center gap-2">

                          <button
                            type="button"
                            title="View journal details"
                            aria-label={`View journal details for ${trade.symbol}`}
                            disabled={saving || exporting !== null}
                            onClick={() => setDetailsId(trade.id)}
                            className="rounded-lg p-2 text-emerald-400 hover:bg-emerald-500/10 disabled:opacity-40"
                          >
                            <Eye size={17} />
                          </button>

                          <button
                            type="button"
                            title="Edit trade"
                            aria-label={`Edit ${trade.symbol}`}
                            disabled={
                              saving || exporting !== null
                            }
                            onClick={() =>
                              openEditForm(trade)
                            }
                            className="rounded-lg p-2 text-slate-400 hover:bg-slate-700 hover:text-white disabled:opacity-40"
                          >
                            <Pencil size={17} />
                          </button>

                          <button
                            type="button"
                            title="Delete trade"
                            aria-label={`Delete ${trade.symbol}`}
                            disabled={
                              saving || exporting !== null
                            }
                            onClick={() =>
                              setDeleteTarget(trade)
                            }
                            className="rounded-lg p-2 text-red-400 hover:bg-red-500/10 disabled:opacity-40"
                          >
                            <Trash2 size={17} />
                          </button>

                        </div>

                      </td>

                    </tr>

                  );
                })}

              </tbody>

            </table>

          </div>

        )}

      </div>

      {/* Read-only journal details */}

      {detailsTrade && (

        <JournalDetailsDialog
          key={detailsTrade.id}
          trade={detailsTrade}
          onClose={() => setDetailsId(null)}
        />

      )}

      {/* Add / Edit Trade modal */}

      {showForm && (

        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">

          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="trade-form-title"
            className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-slate-700 bg-slate-900 p-6 shadow-2xl"
          >

            <div className="mb-6 flex items-center justify-between">

              <div>

                <h2
                  id="trade-form-title"
                  className="text-2xl font-bold"
                >
                  {editingId !== null
                    ? "Edit Trade"
                    : "Add New Trade"}
                </h2>

                <p className="mt-1 text-sm text-slate-400">
                  Enter your closed trade details.
                </p>

              </div>

              <button
                type="button"
                aria-label="Close form"
                disabled={saving}
                onClick={closeForm}
                className="text-slate-400 hover:text-white"
              >
                <X size={24} />
              </button>

            </div>

            {formError && (

              <div
                role="alert"
                className="mb-5 rounded-lg border border-red-900 bg-red-950/40 p-3 text-sm text-red-400"
              >
                {formError}
              </div>

            )}

            <form onSubmit={handleSubmit}>

              <fieldset
                disabled={saving}
                className="space-y-5"
              >

                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">

                  <label className="space-y-2">

                    <span className="text-sm text-slate-300">
                      Symbol
                    </span>

                    <input
                      required
                      autoFocus
                      type="text"
                      placeholder="e.g. XAUUSD"
                      value={form.symbol}
                      onChange={(event) =>
                        updateField(
                          "symbol",
                          event.target.value.toUpperCase()
                        )
                      }
                      className={inputClass}
                    />

                  </label>

                  <label className="space-y-2">

                    <span className="text-sm text-slate-300">
                      Direction
                    </span>

                    <select
                      value={form.direction}
                      onChange={(event) =>
                        updateField(
                          "direction",
                          event.target.value
                        )
                      }
                      className={inputClass}
                    >
                      <option value="buy">BUY</option>

                      <option value="sell">SELL</option>
                    </select>

                  </label>

                  {NUMERIC_FIELDS.map((field) => (

                    <label
                      key={field.key}
                      className="space-y-2"
                    >

                      <span className="text-sm text-slate-300">
                        {field.label}
                      </span>

                      <input
                        required
                        type="number"
                        step="any"
                        min="0"
                        placeholder="0.00"
                        value={form[field.key]}
                        onChange={(event) =>
                          updateField(
                            field.key,
                            event.target.value
                          )
                        }
                        className={inputClass}
                      />

                    </label>

                  ))}

                  <div className="space-y-2">

                    <p className="text-sm text-slate-300">
                      Estimated Risk / Reward
                    </p>

                    <div className="rounded-lg border border-emerald-900 bg-emerald-950/30 px-4 py-3 font-semibold text-emerald-400">
                      {estimatedRR > 0
                        ? `1:${estimatedRR.toFixed(2)}`
                        : "—"}
                    </div>

                  </div>

                </div>

                <section className="space-y-4 border-t border-slate-800 pt-5">

                  <div>
                    <h3 className="text-lg font-semibold">
                      Journal Details
                    </h3>

                    <p className="mt-1 text-sm text-slate-400">
                      Optional context about your setup and execution.
                    </p>
                  </div>

                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">

                    {JOURNAL_TEXT_FIELDS.map((field) => (

                      <label key={field.key} className="space-y-2">

                        <span className="text-sm text-slate-300">
                          {field.label}
                        </span>

                        <input
                          type="text"
                          maxLength={field.maxLength}
                          placeholder={field.placeholder}
                          value={form[field.key]}
                          onChange={(event) =>
                            updateField(field.key, event.target.value)
                          }
                          className={inputClass}
                        />

                      </label>

                    ))}

                    <label className="space-y-2">

                      <span className="text-sm text-slate-300">
                        Plan Followed
                      </span>

                      <select
                        value={form.plan_followed}
                        onChange={(event) =>
                          updateField("plan_followed", event.target.value)
                        }
                        className={inputClass}
                      >
                        <option value="">Not recorded</option>
                        <option value="yes">Yes</option>
                        <option value="partial">Partially</option>
                        <option value="no">No</option>
                      </select>

                    </label>

                  </div>

                  <div className="space-y-2">

                    <div className="flex items-center justify-between gap-2">

                      <p className="text-sm text-slate-300">
                        Setup Tags
                      </p>

                      <span className="text-xs text-slate-400">
                        {form.setup_tags.length}/20
                      </span>

                    </div>

                    <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">

                      {form.setup_tags.map((tag, index) => (

                        <div key={index} className="flex items-center gap-2">

                          <input
                            aria-label={`Setup tag ${index + 1}`}
                            type="text"
                            maxLength={40}
                            placeholder="e.g. FVG or MSS"
                            value={tag}
                            onChange={(event) => {

                              const value = event.target.value;

                              setForm((previous) => ({
                                ...previous,

                                setup_tags: previous.setup_tags.map((item, i) =>
                                  i === index ? value : item
                                ),
                              }));

                            }}
                            className={inputClass}
                          />

                          <button
                            type="button"
                            aria-label={`Remove setup tag ${index + 1}`}
                            onClick={() => setForm((previous) => ({
                              ...previous,

                              setup_tags: previous.setup_tags.filter((_, i) =>
                                i !== index
                              ),
                            }))}
                            className="rounded-lg p-2 text-slate-400 hover:bg-slate-800 hover:text-red-400"
                          >
                            <X size={18} />
                          </button>

                        </div>

                      ))}

                    </div>

                    <button
                      type="button"
                      disabled={form.setup_tags.length >= 20}
                      onClick={() => setForm((previous) => ({
                        ...previous,
                        setup_tags: [...previous.setup_tags, ""],
                      }))}
                      className="inline-flex items-center gap-2 rounded-lg border border-slate-700 px-3 py-2 text-sm text-emerald-400 hover:bg-emerald-500/10 disabled:opacity-40"
                    >

                      <Plus size={16} />

                      Add Tag

                    </button>

                  </div>

                  <label className="block space-y-2">

                    <span className="text-sm text-slate-300">
                      Trade Notes
                    </span>

                    <textarea
                      rows={4}
                      maxLength={4000}
                      placeholder="What did you observe? What went well? What could improve?"
                      value={form.notes}
                      onChange={(event) =>
                        updateField("notes", event.target.value)
                      }
                      className={inputClass + " resize-y"}
                    />

                    <span className="block text-right text-xs text-slate-500">
                      {form.notes.length}/4000
                    </span>

                  </label>

                </section>

                <div className="flex justify-end gap-3 border-t border-slate-800 pt-5">

                  <button
                    type="button"
                    onClick={closeForm}
                    className="rounded-lg border border-slate-700 px-5 py-3 text-slate-300 hover:bg-slate-800"
                  >
                    Cancel
                  </button>

                  <button
                    type="submit"
                    className="rounded-lg bg-emerald-600 px-6 py-3 font-semibold text-white hover:bg-emerald-500 disabled:opacity-50"
                  >
                    {saving
                      ? "Saving..."
                      : editingId !== null
                        ? "Update Trade"
                        : "Save Trade"}
                  </button>

                </div>

              </fieldset>

            </form>

          </div>

        </div>

      )}

      {/* Delete confirmation modal */}

      {deleteTarget && (

        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">

          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="delete-trade-title"
            className="w-full max-w-md rounded-2xl border border-slate-700 bg-slate-900 p-6 shadow-2xl"
          >

            <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-red-500/10">

              <Trash2
                size={24}
                className="text-red-400"
              />

            </div>

            <h2
              id="delete-trade-title"
              className="text-xl font-bold"
            >
              Delete Trade?
            </h2>

            <p className="mt-3 text-slate-400">
              Are you sure you want to delete the{" "}

              <strong className="text-white">
                {deleteTarget.symbol}
              </strong>{" "}

              trade? This action cannot be undone.
            </p>

            <div className="mt-6 flex justify-end gap-3">

              <button
                type="button"
                disabled={saving}
                onClick={() => setDeleteTarget(null)}
                className="rounded-lg border border-slate-700 px-4 py-2 hover:bg-slate-800"
              >
                Cancel
              </button>

              <button
                type="button"
                disabled={saving}
                onClick={() => void handleDelete()}
                className="rounded-lg bg-red-600 px-4 py-2 font-semibold text-white hover:bg-red-500 disabled:opacity-50"
              >
                {saving ? "Deleting..." : "Delete Trade"}
              </button>

            </div>

          </div>

        </div>

      )}

    </div>

  );
}