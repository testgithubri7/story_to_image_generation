import { StoryboardResponse } from "@/types/storyboard";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export async function generateStoryboard(payload: {
  text: string;
  style_preset: "Cinematic" | "Cartoon" | "Realistic";
  global_style: string;
}): Promise<StoryboardResponse> {
  const response = await fetch(`${API_BASE}/generate-storyboard`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    let detail = "Unexpected server error.";
    try {
      const data = (await response.json()) as { detail?: string | { msg?: string }[] | { msg?: string } };
      const rawDetail = data.detail;
      if (typeof rawDetail === "string") {
        detail = rawDetail;
      } else if (Array.isArray(rawDetail)) {
        detail = rawDetail.map((item) => item?.msg).filter(Boolean).join(", ") || detail;
      } else if (rawDetail && typeof rawDetail === "object") {
        detail = rawDetail.msg ?? JSON.stringify(rawDetail);
      }
    } catch {
      // Keep generic message if backend response is not JSON.
    }
    throw new Error(detail);
  }

  return (await response.json()) as StoryboardResponse;
}
