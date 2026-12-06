# AphasiaBridge

AphasiaBridge is an AI-powered communication assistant designed to help people with expressive aphasia communicate more easily.

The application allows users to select visual symbols or enter text. An AI backend generates short Arabic sentence suggestions. Users can review, edit, and approve a suggestion before using text-to-speech.

## Features

- Arabic right-to-left interface
- Visual communication symbols
- Text input and selected-symbol tray
- AI-generated sentence suggestions
- Clarification when the user's meaning is unclear
- Edit and approve suggestions
- Arabic text-to-speech after explicit user approval
- Responsive mobile-friendly layout

## Project Structure

```text
aphasiabridge/
├── backend/
└── web/
    ├── index.html
    └── symbols.json
```

## Running the Frontend

1. Open the project folder in Visual Studio Code.
2. Open `web/index.html`.
3. Run it using the Live Server extension.
4. The application opens in your browser.

The frontend requires the backend service to be running for real AI suggestions.

## Backend Integration

The frontend sends requests to the backend `/suggest` endpoint.

The backend is maintained separately by the backend team member.

## Technologies

- HTML
- CSS
- JavaScript
- JSON
- FastAPI backend
- AI-powered language generation
- Browser Speech Synthesis API

## Project Goal

To provide an accessible, simple, and user-controlled communication experience for people with expressive aphasia.
