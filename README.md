# AI to Watch - Cloud

Personal HTTPS service for the AI to Watch iPhone Shortcut.
One or up to eight images per call, with total body limit of 18 MiB.
The server sends the input to OpenAI, renders the answer to PNG pages,
and returns JSON. It does not write uploaded images to disk.

## Render
Create a private GitHub repository containing these files at its root.
Create a Render Web Service using the repository:
- Runtime: Python
- Instance: Free
- Build command: pip install -r requirements.txt
- Start command: gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 2 --timeout 150 app:app
- Health check: /health
- Environment variable OPENAI_API_KEY: your existing API key (secret)
- Environment variable SHORTCUT_TOKEN: generate a long random secret locally
  with python3 -c 'import secrets; print(secrets.token_hex(24))'
- Environment variable OPENAI_MODEL: gpt-6.2-sol (optional; default)

Never commit secret values to GitHub. In your Shortcut, use the HTTPS Render
URL followed by /notes; no port number. Put the permanent SHORTCUT_TOKEN
in the X-Shortcut-Token header. The JSON body stays photos -> Combined Text.
With free hosting, requests after sleep can take longer or need a health
check before submitting the photo. The health endpoint does not call OpenAI.
Do not retry a paid POST automatically after an ambiguous time-out.

The API requests are billed by OpenAI. Keep API spend controls enabled.
