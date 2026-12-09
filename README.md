# AphasiaBridge

## AI-Powered Communication and Language Practice Assistant

AphasiaBridge is an AI-powered communication support application designed to help people with expressive aphasia communicate their needs, thoughts, and feelings more easily.

The application provides a picture-based communication board, AI-generated sentence suggestions, text-to-speech support, personalized vocabulary, and language practice activities.

## Features

### 1. Patient Communication Interface
- Simple and accessible dashboard.
- Picture and symbol-based communication board.
- Searchable symbols and categories.
- Text input for additional communication.
- AI-generated Arabic sentence suggestions.
- Ability to edit and approve suggested sentences.
- Clarification options when the user's intended meaning is unclear.
- Arabic and English text-to-speech voices.
- Personalized vocabulary and saved phrases.
- Emergency communication phrases.

### 2. AI Therapy and Language Practice
- Picture naming exercises.
- Word matching activities.
- Sentence completion exercises.
- Personalized practice using saved vocabulary and phrases.
- Progress tracking for practice activities.

### 3. Evaluation and Accessibility
- Evaluation script for testing the application.
- CSV file containing test cases.
- Accessibility checklist for reviewing the interface.

## Technologies Used

- HTML
- CSS
- JavaScript
- Python
- FastAPI
- Google Gemini API
- Browser Speech Synthesis API
- Browser Local Storage
- CSV-based evaluation
- Pytest

## Project Structure

```text
AphasiaBridge/
│
├── backend/
│   ├── .github/
│   │   └── workflows/
│   │       └── ci.yml
│   ├── .env.example
│   ├── .gitignore
│   ├── Dockerfile
│   ├── README.md
│   ├── engine.py
│   ├── faithfulness.py
│   ├── main.py
│   ├── normalize.py
│   ├── preflight.py
│   ├── run_eval.py
│   ├── stt.py
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── test_*.py
│
├── web/
│   ├── index.html
│   └── symbols.json
│
├── evaluation/
│   ├── accessibility_checklist.md
│   ├── evaluate.py
│   └── test_cases.csv
│
└── README.md
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/MashaalFarrukh-max/aphasiabridge.git
cd aphasiabridge
```

### 2. Set Up the Backend

Open a terminal in the project folder:

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate
```

Install the required packages:

```bash
pip install -r requirements.txt
```

### 3. Configure the API Key

The backend requires a Gemini API key.

In PowerShell, set the key:

```powershell
$env:LLM_API_KEY="YOUR_GEMINI_API_KEY"
```

Replace the placeholder with a valid API key. Keep the key private and never upload it to GitHub.

### 4. Start the Backend

Run:

```bash
uvicorn main:app --reload --port 8000
```

The backend will be available at:

```text
http://127.0.0.1:8000
```

Check the health endpoint:

```text
http://127.0.0.1:8000/health
```

### 5. Start the Frontend

1. Open the project in Visual Studio Code.
2. Open the `web` folder.
3. Open `index.html`.
4. Run it using the Live Server extension.
5. Make sure the frontend API URL points to the running backend:

```javascript
const API_URL = "http://127.0.0.1:8000";
```

The backend must be running for live AI suggestions to work.

## API Endpoints

| Endpoint | Purpose |
|---|---|
| `/health` | Checks backend availability |
| `/suggest` | Generates communication sentence suggestions |
| `/transcribe` | Backend speech transcription endpoint |
| `/demo` | Demo interface or endpoint |

## Evaluation

The `evaluation` folder contains the following resources:

| File | Purpose |
|---|---|
| `evaluate.py` | Python evaluation script |
| `test_cases.csv` | CSV test cases for evaluating the application |
| `accessibility_checklist.md` | Checklist for reviewing accessibility |

These resources support application testing and accessibility review.

The backend also contains automated tests. From the `backend` directory, run:

```bash
pytest
```

## Security

- API keys should be stored as environment variables.
- The actual `.env` file and virtual environment should not be uploaded to GitHub.
- `.env.example` contains a placeholder configuration file.
- Personal information should not be included in public test data.

## Deployment

The backend includes deployment-related configuration files such as `Dockerfile`, `render.yaml`, and `fly.toml`. These can be used as starting points for deployment.

For local development, the backend runs on `127.0.0.1:8000`.

## Project Goal

The goal of AphasiaBridge is to make communication more accessible for people with expressive aphasia by combining picture-based communication, AI-assisted sentence generation, speech output, and language practice in one application.

The application is a development project and requires further testing with Arabic speakers, caregivers, and speech-language professionals before clinical use.