"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";

import { LoadingGrid } from "@/components/loading-grid";
import { StoryboardGrid } from "@/components/storyboard-grid";
import { generateStoryboard } from "@/lib/api";
import { StoryboardResponse } from "@/types/storyboard";

// const defaultStory =
//   "A young founder rehearses her startup pitch late at night in a small office. The next morning, she presents in a packed conference hall while investors watch closely. She answers difficult questions with confidence and wins the room. Her team celebrates outside as city lights glow behind them.";

export default function HomePage() {
  const [story, setStory] = useState("");
  const [styleAnchor, setStyleAnchor] = useState("cinematic, ultra realistic, 4k, highly detailed, professional lighting");
  const [stylePreset, setStylePreset] = useState<"Cinematic" | "Cartoon" | "Realistic">("Cinematic");
  const [showPrompts, setShowPrompts] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<StoryboardResponse | null>(null);
  const [visibleCount, setVisibleCount] = useState(0);

  useEffect(() => {
    setStory("");
  }, []);

  const sceneCountLabel = useMemo(() => {
    if (!result) return "";
    return `${result.storyboard.length} scene${result.storyboard.length > 1 ? "s" : ""} generated`;
  }, [result]);

  useEffect(() => {
    if (!result) {
      setVisibleCount(0);
      return;
    }
    setVisibleCount(1);
    const timer = window.setInterval(() => {
      setVisibleCount((prev) => {
        if (prev >= result.storyboard.length) {
          window.clearInterval(timer);
          return prev;
        }
        return prev + 1;
      });
    }, 280);
    return () => window.clearInterval(timer);
  }, [result]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setLoading(true);
    setResult(null);
    try {
      const data = await generateStoryboard({
        text: story,
        style_preset: stylePreset,
        global_style: styleAnchor,
      });
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate storyboard.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="mx-auto min-h-screen w-full max-w-7xl p-6 md:p-10">
      <header className="mb-10 flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between">
        <div className="space-y-3">
          <p className="inline-flex rounded-full border border-violet-300/40 bg-violet-500/10 px-3 py-1 text-xs font-medium tracking-wide text-violet-200">
            AI Storyboard Generator
          </p>
          <h1 className="text-3xl font-semibold tracking-tight md:text-5xl">AI Pitch Visualizer</h1>
          <p className="max-w-2xl text-slate-300 md:text-base">
            Transform your pitch story into a consistent, cinematic storyboard—scene by scene.
          </p>
        </div>
        <div className="rounded-xl border border-white/10 bg-white/[0.03] px-4 py-3 text-sm text-slate-300">
          Built for pitch decks, product storytelling, and investor demos.
        </div>
      </header>

      <section className="mb-8 rounded-2xl border border-white/10 bg-slate-900/70 p-5 shadow-2xl shadow-black/20 backdrop-blur">
        <form onSubmit={onSubmit} className="space-y-5">
          <label className="block text-sm font-medium text-slate-200">
            Story
            <textarea
  key="story-input"
  name="story_unique_input"
  autoComplete="off"
  className="mt-2 h-52 w-full resize-none rounded-xl border border-white/10 bg-slate-950/70 p-4 text-sm leading-relaxed text-slate-100 outline-none ring-violet-400/70 transition focus:ring"
  value={story}
  onChange={(e) => setStory(e.target.value)}
              placeholder="Enter your story..."
  required
/>
          </label>
          <div className="grid gap-4 md:grid-cols-[1fr_auto] md:items-end">
            <div className="grid gap-4 md:grid-cols-2">
              <label className="block text-sm font-medium text-slate-200">
                Style Preset
                <select
                  className="mt-2 w-full rounded-xl border border-white/10 bg-slate-950/70 p-3 text-sm text-slate-100 outline-none ring-violet-400/70 transition focus:ring"
                  value={stylePreset}
                  onChange={(e) => setStylePreset(e.target.value as "Cinematic" | "Cartoon" | "Realistic")}
                >
                  <option value="Cinematic">Cinematic</option>
                  <option value="Cartoon">Cartoon</option>
                  <option value="Realistic">Realistic</option>
                </select>
              </label>
              <label className="block text-sm font-medium text-slate-200">
                Global Style
                <input
                  className="mt-2 w-full rounded-xl border border-white/10 bg-slate-950/70 p-3 text-sm text-slate-100 outline-none ring-violet-400/70 transition focus:ring"
                  value={styleAnchor}
                  onChange={(e) => setStyleAnchor(e.target.value)}
                  required
                />
              </label>
            </div>
            <button
              type="submit"
              disabled={loading}
              className="inline-flex h-12 items-center justify-center rounded-xl bg-gradient-to-r from-sky-500 to-violet-600 px-6 text-sm font-semibold text-white shadow-lg shadow-sky-900/30 transition hover:-translate-y-0.5 hover:brightness-110 disabled:translate-y-0 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? (
                <span className="inline-flex items-center gap-2">
                  <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
                  Generating storyboard...
                </span>
              ) : (
                "Generate Storyboard"
              )}
            </button>
          </div>
        </form>
      </section>

      {error ? (
        <div className="mb-6 rounded-xl border border-rose-700/40 bg-rose-900/20 p-5 text-sm text-rose-100">
          <p className="font-semibold">Generation failed</p>
          <p className="mt-1 text-rose-200/90">{error}</p>
          <button
            type="button"
            onClick={() => setError(null)}
            className="mt-3 rounded-lg border border-rose-400/30 px-3 py-1.5 text-xs font-medium text-rose-100 transition hover:bg-rose-400/20"
          >
            Dismiss
          </button>
        </div>
      ) : null}

      {loading ? <LoadingGrid /> : null}

      {result ? (
        <section className="space-y-5">
          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-300">{sceneCountLabel}</p>
            <div className="flex items-center gap-3">
              <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-slate-300">
                <input
                  type="checkbox"
                  checked={showPrompts}
                  onChange={(e) => setShowPrompts(e.target.checked)}
                  className="h-4 w-4 rounded border-white/20 bg-slate-900 accent-violet-500"
                />
                Prompt viewer
              </label>
              <p className="text-sm text-violet-300">Style: {stylePreset}</p>
            </div>
          </div>
          <StoryboardGrid scenes={result.storyboard.slice(0, visibleCount)} showPrompts={showPrompts} />
        </section>
      ) : null}
    </main>
  );
}
