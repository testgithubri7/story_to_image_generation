# Pitch Visualizer

This project converts a short story into a visual storyboard using AI.

The idea is simple: instead of just reading a narrative, you can **see it unfold scene by scene** with generated images and cinematic prompts. This can be useful for pitch decks, storytelling, or quick visual ideation.

---

## What it does

* Takes a short story (3–5 sentences)
* Breaks it into meaningful scenes
* Converts each scene into a **cinematic prompt**
* Generates an image for every scene
* Displays everything as a clean storyboard

---

## Demo

### Input

A short narrative describing a situation or journey

### Output

* Multiple storyboard panels
* Each panel includes:

  * Generated image
  * Scene caption
  * Cinematic prompt



---

## Tech Stack

### Frontend

* Next.js (App Router)
* Tailwind CSS

### Backend

* FastAPI (Python)
* Gemini API (used for generating detailed prompts)
* Stability AI API (used for image generation)

---

## How to run locally

### 1. Clone the repo

```bash
git clone https://github.com/Ajay20Bdoller/AI-Agent--Image-generation.git

```

---

### 2. Backend setup

```bash
cd backend
pip install -r requirements.txt
```

Create a `.env` file:

```env
GEMINI_API_KEY=your_key_here
STABILITY_API_KEY=your_key_here
```
## 🔑 How to get API Keys

To run this project, we need API keys for Gemini (prompt generation) and Stability AI (image generation).

---

### Gemini API Key (Google AI)

1. Go to: https://aistudio.google.com/app/apikey
2. Sign in with your Google account
3. Click **“Create API Key”**
4. Copy the generated key

Add it to your `.env` file:

```
GEMINI_API_KEY=write here
```

> Note: The model (e.g., `gemini-1.5-flash`) is already defined in the backend code.

---

### Stability AI API Key

1. Go to: https://platform.stability.ai/
2. Sign up / log in
3. Navigate to **API Keys** section(click on profile section)
4. Create a new key and copy it

Add it to your `.env` file:

```
STABILITY_API_KEY=write-here
```

---





Run the server:

```bash
uvicorn app.main:app --reload
```

---

### 3. Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Open:

```
http://localhost:3000
```

---

## How prompt generation works

This is the core part of the project.

For each scene:

* The original sentence is **not reused directly**
* Gemini is used to expand it into a richer visual description

Each generated prompt includes:

* Subject (who is in the scene)
* Environment (where it happens)
* Lighting (e.g. dim, cinematic, natural)
* Mood (stress, excitement, etc.)
* Camera angle (close-up, wide shot)
* A consistent visual style across all scenes

The goal was to make outputs feel more like **movie frames**, not generic AI images.

---

## Example

### Input

A founder struggled with his startup. He worked late nights. Eventually, he succeeded.

### Output

* Scene 1 → stressed founder in a dim office
* Scene 2 → late-night work setup
* Scene 3 → success and celebration

---


## Things I’d improve next

* Better character consistency across scenes
* Export storyboard as PDF
* More control over styles
* Saving previous generations

---

## Notes

* `.env` is not included in the repo (add your own keys)
* If image generation fails, prompts are still generated

---

Thank You!!!
