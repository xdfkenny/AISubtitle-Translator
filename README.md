# AI Subtitle Translator

This tool automates the translation of SRT subtitle files using Google Translate. It features a robust web scraper, smart text batching, and a web-based interface with real-time progress monitoring.

## Features

- **Automated Translation**: Uses Playwright to translate text via Google Translate.
- **Smart Batching**: Groups subtitles to maximize efficiency and preserve context.
- **Robust Parsing**: Handles various SRT formats, including those with missing blank lines.
- **Strict Verification**: Ensures every single subtitle block is translated; retries automatically if anything is missed.
- **Web Interface**: Simple drag-and-paste interface with real-time console logs.

## Prerequisites

- **Python 3.8+**
- **Google Chrome** (or Chromium)

## Installation

1.  **Install Python Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Install Playwright Browsers**:
    ```bash
    python -m playwright install
    ```

## How to Run

Double-click the `run.ps1` file, or run it from PowerShell:

```powershell
.\run.ps1
```

This will:
1.  Start the local translation server (minimized window).
2.  Open the `subtitle_translator.html` interface in your default web browser.

## How to Use

1.  Open your `.srt` file in a text editor (like Notepad).
2.  Copy the entire content.
3.  Paste it into the **"Source Subtitle Text (SRT)"** box in the web interface.
4.  Click **"Translate Subtitles"**.
5.  Watch the **Console Output** for progress.
6.  Once finished ("Proceso completo"), copy the translated text from the **"Translated Subtitle (SRT)"** box.
7.  Save it as a new `.srt` file (e.g., `movie_es.srt`).

## Troubleshooting

- **Console shows "Retrying..."**: This is normal. If Google Translate fails or returns incomplete text, the agent automatically retries until it gets it right.
- **Server not starting**: Ensure you have installed all requirements. Check the console window for error messages.
