import { StoryboardResponse } from "@/types/storyboard";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

/** Browser fetch has no default timeout; storyboard generation can be slow but should not spin forever. */
const GENERATE_TIMEOUT_MS = 240_000;

export async function generateStoryboard(payload: {
  text: string;
  style_preset: "Cinematic" | "Cartoon" | "Realistic";
  global_style: string;
}): Promise<StoryboardResponse> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), GENERATE_TIMEOUT_MS);

  let response: Response;
  try {
    response = await fetch(`${API_BASE}/storyboards/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      cache: "no-store",
      signal: controller.signal,
    });
  } catch (err) {
    if (err instanceof Error && err.name === "AbortError") {
      throw new Error(
        "Request timed out. Ensure the API is running (uvicorn on port 8000) and try again, or shorten the story."
      );
    }
    throw err;
  } finally {
    window.clearTimeout(timer);
  }

  if (!response.ok) {
    let detail = "Unexpected server error.";
    try {
      const data = await response.json();
      detail = data?.detail || detail;
    } catch {}
    throw new Error(detail);
  }

  return await response.json();
}