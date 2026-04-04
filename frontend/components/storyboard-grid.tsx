"use client";

import { useMemo, useState } from "react";
import { SceneResult } from "@/types/storyboard";

/** Same-origin proxy avoids broken <img> when remote hosts use strict CORP / hotlink rules. */
function displayImageSrc(raw: string): string {
  if (!raw || raw.startsWith("data:") || raw.startsWith("/")) {
    return raw;
  }
  try {
    const u = new URL(raw);
    if (u.hostname === "image.pollinations.ai") {
      return `/api/proxy-image?url=${encodeURIComponent(u.toString())}`;
    }
  } catch {
    /* ignore */
  }
  return raw;
}

export function StoryboardGrid({
  scenes,
  showPrompts,
}: {
  scenes: SceneResult[];
  showPrompts: boolean;
}) {
  const [loaded, setLoaded] = useState<Record<number, boolean>>({});
  const [failed, setFailed] = useState<Record<number, boolean>>({});

  // Check if any backend image exists
  const hasAnyImage = useMemo(
    () => scenes.some((scene) => Boolean(scene.image_url)),
    [scenes]
  );

  return (
    <section className="space-y-4">
      {!hasAnyImage && (
        <div className="rounded-xl border border-amber-300/30 bg-amber-500/10 p-4 text-sm text-amber-100">
          Image generation is unavailable right now. Check backend provider/API key configuration and try again.
        </div>
      )}

      <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
        {scenes.map((scene) => {
          const imageSrc = displayImageSrc(scene.image_url);

          return (
            <article
              key={scene.scene_id}
              className="group overflow-hidden rounded-2xl border border-white/10 bg-white/[0.03] shadow-xl shadow-black/20 transition duration-300 hover:-translate-y-1 hover:border-violet-300/50 hover:shadow-violet-900/30"
            >
              {/* IMAGE SECTION */}
              <div className="relative h-56 w-full overflow-hidden bg-slate-800">
                {/* Loading overlay */}
                <div
                  className={`absolute inset-0 z-10 bg-slate-900/30 transition-opacity duration-700 ${
                    loaded[scene.scene_id] ? "opacity-0" : "opacity-100"
                  }`}
                />

                {/* Image */}
                {imageSrc && !failed[scene.scene_id] ? (
                  <img
                    src={imageSrc}
                    alt={`Scene ${scene.scene_id}`}
                    loading="lazy"
                    onLoad={() =>
                      setLoaded((prev) => ({
                        ...prev,
                        [scene.scene_id]: true,
                      }))
                    }
                    onError={() => {
                      setFailed((prev) => ({ ...prev, [scene.scene_id]: true }));
                      setLoaded((prev) => ({ ...prev, [scene.scene_id]: true }));
                    }}
                    className={`h-full w-full object-cover transition duration-700 group-hover:scale-105 ${
                      loaded[scene.scene_id] ? "opacity-100" : "opacity-0"
                    }`}
                  />
                ) : (
                  <div className="flex h-full items-center justify-center px-5 text-center text-sm text-slate-300">
                    Image unavailable for this scene.
                  </div>
                )}
              </div>

              {/* TEXT SECTION */}
              <div className="space-y-3 p-4">
                <p className="text-xs font-semibold uppercase tracking-[0.14em] text-violet-300">
                  Scene {scene.scene_id}
                </p>

                <p className="line-clamp-3 text-sm leading-relaxed text-slate-100">
                  {scene.text}
                </p>

                {showPrompts && (
                  <details className="rounded-lg border border-white/10 bg-slate-900/70 p-3 text-xs text-slate-300">
                    <summary className="cursor-pointer text-slate-100">
                      Cinematic prompt
                    </summary>
                    <p className="mt-2 leading-relaxed">{scene.prompt}</p>
                  </details>
                )}
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}

