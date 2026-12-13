# AI to Watch

AI to Watch is a personal automation project designed to
transform photos into AI-generated answers and study notes
that can be viewed directly on an Apple Watch.

The project integrates the OpenAI API with a Python backend,
iOS Shortcuts and cloud hosting to create an automated
workflow without requiring a permanently running computer.

## Features

- Capture photos directly through an iPhone Shortcut
- Select existing photos from the gallery
- Analyse up to eight images in a single AI request
- Generate accurate, concise and complete answers
- Convert text responses into watch-friendly PNG images
- Automatically split long responses into multiple pages
- Save generated images to a dedicated photo album
- Synchronise images with Apple Watch through Apple Photos
- Access the service through Wi-Fi or mobile data
- Protect API requests using token-based authentication

## System Architecture

```text
iPhone Camera / Photo Gallery
             |
       iOS Shortcut
             |
       HTTPS Request
             |
      Python Backend
        on Render
             |
        OpenAI API
             |
      Text Processing
             |
    PNG Image Generation
             |
     iPhone Photo Album
             |
        Apple Watch
```

## Technologies Used

| Technology | Purpose |
|------------|---------|
| Python | Backend logic and request processing |
| OpenAI API | Image analysis and answer generation |
| GPT-6.2 Sol | AI model |
| Pillow | Image generation and text rendering |
| Gunicorn | WSGI server |
| iOS Shortcuts | iPhone automation |
| Render | Cloud hosting |
| GitHub | Source code and version control |

## Project Structure

```text
ai-to-watch/
├── app.py
├── requirements.txt
├── fonts/
│   ├── DejaVuSans.ttf
│   └── LICENSE.txt
├── .gitignore
└── README.md
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /health | Check server availability |
| POST | /notes | Analyse photos and generate images |

The `/notes` endpoint receives Base64-encoded photographs
and returns a JSON response containing the generated answer
and its corresponding PNG images.

## Configuration

The following environment variables are required:

- `OPENAI_API_KEY` - OpenAI API authentication key
- `SHORTCUT_TOKEN` - Secret token used to authenticate requests
- `OPENAI_MODEL` - AI model used for image analysis

API keys and authentication tokens must not be stored
directly in the source code.

## Deployment

The application is hosted on Render using the free
hosting tier.

Build command:

```bash
pip install -r requirements.txt
```

Start command:

```bash
gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 2 --timeout 150 app:app
```

## Current Limitations

- An active internet connection is required.
- OpenAI API usage is billed separately.
- Free cloud hosting may introduce cold-start delays.
- AI-generated answers may occasionally contain errors.
- Apple Watch photo synchronisation depends on device settings.

## Future Improvements

- Custom answer formatting and font sizes
- Automatic server availability checks
- Improved image preprocessing
- Configurable AI models
- Request history and usage statistics
- Dedicated iOS and watchOS applications

## Author

Alexia Plesa
Computer Science and Information Technology Student
POLITEHNICA University of Bucharest
