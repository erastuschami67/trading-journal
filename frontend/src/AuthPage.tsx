import { useState } from "react";

import type { FormEvent } from "react";

import {
  TrendingUp,
  LogIn,
  UserPlus,
  Eye,
  EyeOff,
  Loader2,
  AlertCircle,
  CheckCircle2,
  LockKeyhole,
} from "lucide-react";

import {
  loginUser,
  registerUser,
} from "./api";

import type {
  UserAccount,
} from "./api";


interface AuthPageProps {

  onAuthenticated: (
    user: UserAccount
  ) => void;

  notice?: string;
}


type AuthMode = "login" | "register";


const inputClass =
  "w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-sm text-slate-100 outline-none transition placeholder:text-slate-600 focus:border-emerald-500";


export default function AuthPage({
  onAuthenticated,
  notice,
}: AuthPageProps) {

  const [mode, setMode] =
    useState<AuthMode>("login");

  const [username, setUsername] =
    useState("");

  const [email, setEmail] =
    useState("");

  const [password, setPassword] =
    useState("");

  const [confirmPassword, setConfirmPassword] =
    useState("");

  const [showPassword, setShowPassword] =
    useState(false);

  const [loading, setLoading] =
    useState(false);

  const [error, setError] =
    useState("");

  const [success, setSuccess] =
    useState("");


  const isRegister =
    mode === "register";


  function changeMode(
    nextMode: AuthMode
  ) {

    if (loading) return;

    setMode(nextMode);

    setError("");

    setSuccess("");

    setPassword("");

    setConfirmPassword("");

    setShowPassword(false);
  }


  async function handleSubmit(
    event: FormEvent<HTMLFormElement>
  ) {

    event.preventDefault();

    if (loading) return;

    setError("");

    setSuccess("");

    if (!username.trim()) {

      setError(
        "Username is required."
      );

      return;
    }

    if (!password) {

      setError(
        "Password is required."
      );

      return;
    }

    if (isRegister) {

      if (
        !/^[A-Za-z0-9_]{3,32}$/.test(
          username.trim()
        )
      ) {

        setError(
          "Username must contain 3 to 32 letters, numbers or underscores."
        );

        return;
      }

      if (!email.trim()) {

        setError(
          "Email address is required."
        );

        return;
      }

      if (password.length < 15) {

        setError(
          "Password must contain at least 15 characters."
        );

        return;
      }

      if (password.length > 128) {

        setError(
          "Password cannot exceed 128 characters."
        );

        return;
      }

      if (password !== confirmPassword) {

        setError(
          "Passwords do not match."
        );

        return;
      }
    }

    setLoading(true);

    try {

      if (isRegister) {

        const user = await registerUser({
          username: username.trim(),
          email: email.trim(),
          password,
        });

        setUsername(
          user.username
        );

        setMode("login");

        setEmail("");

        setPassword("");

        setConfirmPassword("");

        setShowPassword(false);

        setSuccess(
          "Account created successfully. You can now sign in."
        );

      } else {

        const user = await loginUser({
          username: username.trim(),
          password,
        });

        setPassword("");

        onAuthenticated(user);
      }

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : "Authentication failed. Please try again."
      );

    } finally {

      setLoading(false);

    }
  }


  return (

    <main className="flex min-h-screen items-center justify-center bg-slate-950 px-4 py-10 text-slate-100">

      <div className="w-full max-w-md">

        {/* Application branding */}

        <div className="mb-8 flex items-center justify-center gap-3">

          <TrendingUp
            size={32}
            className="text-emerald-400"
          />

          <span className="text-2xl font-bold tracking-tight">
            Trading Journal
          </span>

        </div>

        {/* Authentication card */}

        <section className="rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-2xl sm:p-8">

          {/* Form heading */}

          <header className="mb-6">

            <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-xl bg-emerald-500/10 text-emerald-400">

              {isRegister ? (

                <UserPlus size={24} />

              ) : (

                <LockKeyhole size={24} />

              )}

            </div>

            <h1 className="text-2xl font-bold">

              {isRegister
                ? "Create your account"
                : "Welcome back"}

            </h1>

            <p className="mt-2 text-sm text-slate-400">

              {isRegister
                ? "Start managing your personal trading journal."
                : "Sign in to access your trading journal."}

            </p>

          </header>

          {/* Authentication mode selector */}

          <div className="mb-6 grid grid-cols-2 gap-1 rounded-lg border border-slate-800 bg-slate-950 p-1">

            <button
              type="button"
              onClick={() => changeMode("login")}
              disabled={loading}
              aria-pressed={!isRegister}
              className={`rounded-md px-3 py-2.5 text-sm font-medium transition ${
                !isRegister
                  ? "bg-slate-800 text-white"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              Sign In
            </button>

            <button
              type="button"
              onClick={() => changeMode("register")}
              disabled={loading}
              aria-pressed={isRegister}
              className={`rounded-md px-3 py-2.5 text-sm font-medium transition ${
                isRegister
                  ? "bg-slate-800 text-white"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              Register
            </button>

          </div>

          {/* Session expiration notice */}

          {notice && !success && !error && (

            <div
              role="status"
              className="mb-5 flex items-start gap-3 rounded-lg border border-amber-900 bg-amber-950/30 p-3 text-sm text-amber-300"
            >

              <AlertCircle
                size={18}
                className="mt-0.5 shrink-0"
              />

              <span>{notice}</span>

            </div>

          )}

          {/* Error message */}

          {error && (

            <div
              role="alert"
              className="mb-5 flex items-start gap-3 rounded-lg border border-red-900 bg-red-950/40 p-3 text-sm text-red-400"
            >

              <AlertCircle
                size={18}
                className="mt-0.5 shrink-0"
              />

              <span>{error}</span>

            </div>

          )}

          {/* Success message */}

          {success && (

            <div
              role="status"
              className="mb-5 flex items-start gap-3 rounded-lg border border-emerald-900 bg-emerald-950/40 p-3 text-sm text-emerald-400"
            >

              <CheckCircle2
                size={18}
                className="mt-0.5 shrink-0"
              />

              <span>{success}</span>

            </div>

          )}

          {/* Login and registration form */}

          <form onSubmit={handleSubmit}>

            <fieldset
              disabled={loading}
              className="space-y-5"
            >

              {/* Username */}

              <div>

                <label
                  htmlFor="auth-username"
                  className="mb-2 block text-sm font-medium text-slate-300"
                >
                  Username
                </label>

                <input
                  id="auth-username"
                  type="text"
                  required
                  autoComplete="username"
                  autoCapitalize="none"
                  spellCheck={false}
                  maxLength={32}
                  placeholder="Enter your username"
                  value={username}
                  onChange={(event) =>
                    setUsername(event.target.value)
                  }
                  className={inputClass}
                />

              </div>

              {/* Registration email */}

              {isRegister && (

                <div>

                  <label
                    htmlFor="auth-email"
                    className="mb-2 block text-sm font-medium text-slate-300"
                  >
                    Email Address
                  </label>

                  <input
                    id="auth-email"
                    type="email"
                    required
                    autoComplete="email"
                    maxLength={320}
                    placeholder="you@example.com"
                    value={email}
                    onChange={(event) =>
                      setEmail(event.target.value)
                    }
                    className={inputClass}
                  />

                </div>

              )}

              {/* Password */}

              <div>

                <label
                  htmlFor="auth-password"
                  className="mb-2 block text-sm font-medium text-slate-300"
                >
                  Password
                </label>

                <div className="relative">

                  <input
                    id="auth-password"
                    type={
                      showPassword
                        ? "text"
                        : "password"
                    }
                    required
                    autoComplete={
                      isRegister
                        ? "new-password"
                        : "current-password"
                    }
                    maxLength={128}
                    placeholder="Enter your password"
                    value={password}
                    onChange={(event) =>
                      setPassword(event.target.value)
                    }
                    className={`${inputClass} pr-12`}
                  />

                  <button
                    type="button"
                    aria-label={
                      showPassword
                        ? "Hide passwords"
                        : "Show passwords"
                    }
                    onClick={() =>
                      setShowPassword(
                        !showPassword
                      )
                    }
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-200"
                  >

                    {showPassword ? (

                      <EyeOff size={18} />

                    ) : (

                      <Eye size={18} />

                    )}

                  </button>

                </div>

                {isRegister && (

                  <p className="mt-2 text-xs text-slate-500">
                    Use a unique password or passphrase of at least
                    15 characters.
                  </p>

                )}

              </div>

              {/* Password confirmation */}

              {isRegister && (

                <div>

                  <label
                    htmlFor="auth-confirm-password"
                    className="mb-2 block text-sm font-medium text-slate-300"
                  >
                    Confirm Password
                  </label>

                  <input
                    id="auth-confirm-password"
                    type={
                      showPassword
                        ? "text"
                        : "password"
                    }
                    required
                    autoComplete="new-password"
                    maxLength={128}
                    placeholder="Repeat your password"
                    value={confirmPassword}
                    onChange={(event) =>
                      setConfirmPassword(
                        event.target.value
                      )
                    }
                    className={inputClass}
                  />

                </div>

              )}

              {/* Submit button */}

              <button
                type="submit"
                disabled={loading}
                className="flex w-full items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-3 font-semibold text-white transition hover:bg-emerald-500 disabled:cursor-not-allowed disabled:opacity-50"
              >

                {loading ? (

                  <Loader2
                    size={19}
                    className="animate-spin"
                  />

                ) : isRegister ? (

                  <UserPlus size={19} />

                ) : (

                  <LogIn size={19} />

                )}

                {loading
                  ? isRegister
                    ? "Creating account..."
                    : "Signing in..."
                  : isRegister
                    ? "Create Account"
                    : "Sign In"}

              </button>

            </fieldset>

          </form>

          {/* Switch authentication mode */}

          <div className="mt-6 border-t border-slate-800 pt-5 text-center text-sm text-slate-400">

            {isRegister ? (
              "Already have an account?"
            ) : (
              "Don't have an account?"
            )}

            {" "}

            <button
              type="button"
              disabled={loading}
              onClick={() =>
                changeMode(
                  isRegister
                    ? "login"
                    : "register"
                )
              }
              className="font-medium text-emerald-400 hover:text-emerald-300"
            >

              {isRegister
                ? "Sign in"
                : "Register"}

            </button>

          </div>

        </section>

      </div>

    </main>

  );
}