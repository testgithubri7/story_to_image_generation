export function LoadingGrid() {
  return (
    <section className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
      {Array.from({ length: 3 }).map((_, index) => (
        <div
          key={index}
          className="overflow-hidden rounded-2xl border border-white/10 bg-white/[0.03] shadow-2xl shadow-black/20"
        >
          <div className="h-52 animate-pulse bg-gradient-to-r from-slate-800 via-slate-700 to-slate-800" />
          <div className="space-y-3 p-4">
            <div className="h-4 w-24 animate-pulse rounded bg-slate-700" />
            <div className="h-3 w-full animate-pulse rounded bg-slate-800" />
            <div className="h-3 w-2/3 animate-pulse rounded bg-slate-800" />
          </div>
        </div>
      ))}
    </section>
  );
}
