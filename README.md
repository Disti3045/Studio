# Studio

**Transform dense PDF textbooks into structured, concise study guides.**

Studio is a desktop application built with **Python** and **PySide6** that uses the Google Gemini API to convert large, information-dense textbooks into structured Markdown notes and professionally formatted, paginated PDF study guides.

Designed for large documents, Studio processes textbooks in manageable page chunks, saves progress automatically, and tracks API usage and estimated costs throughout the conversion process.

The resulting study guides feature rendered LaTeX mathematics, vector Mermaid diagrams, formatted code blocks, repeating table headers, and carefully controlled page breaks.

---
<img width="2688" height="1512" alt="program_screenshot2" src="https://github.com/user-attachments/assets/08ebe3bd-f898-4394-a2cc-8864108d9a91" />

## How It Works

<img width="2986" height="1280" alt="workflow_graph" src="https://github.com/user-attachments/assets/f2d5c318-8fb3-47e7-a473-280db6bf4496" />

Studio follows a chunk-based processing pipeline:

1. **Import:** Load a textbook PDF or combine multiple PDFs using the built-in PDF fuser.
2. **Split:** Divide the document into configurable page chunks.
3. **Process:** Send each chunk to the selected Gemini model.
4. **Save:** Store completed chunks and API usage in an incremental progress ledger.
5. **Generate:** Assemble the processed content into structured Markdown.
6. **Render:** Convert the Markdown into a professionally paginated PDF using Playwright and Chromium.

Progress is saved after every completed chunk, allowing interrupted jobs to resume without repeating previously completed work.

---

## Features

### Document Processing

- **Chunk-based processing:** Splits large PDFs into configurable page chunks (5 pages by default) to avoid output truncation and stay within model token limits.
- **Incremental progress saving:** Maintains an atomic `progress.json` ledger containing completed pages and API usage. Stop and resume processing without repeating completed chunks.
- **PDF merging:** Includes a built-in PDF fuser (`pdf_fuser.py`) for combining multiple source documents.
- **Test mode:** Process only the first chunk to evaluate the generated output before converting an entire textbook.

### Google Gemini Integration

- **Model selection:** Supports configurable Gemini models, including `gemini-4-hydrogen` (xhigh thinking level) and `gemini-3.8-flash` (high thinking level).
- **Media resolution:** Configurable `MEDIA_RESOLUTION_HIGH` and `MEDIA_RESOLUTION_MEDIUM` settings.
- **API telemetry:** Tracks requests, input tokens, output tokens, and thinking tokens in real time.
- **Cost estimation:** Calculates estimated API costs using Free Tier pricing (0.000) or custom Tier 1 rates.

### PDF Rendering

Studio uses an automated **Playwright + Chromium** rendering pipeline to transform generated Markdown into polished PDF study guides.

- **Mermaid diagrams:** Renders flowcharts, hierarchies, and sequence diagrams as crisp vector SVGs, with automatic height clamping and a warning-box fallback for invalid diagram syntax.
- **LaTeX mathematics:** Supports display equations (`$$...$$`, `\[...\]`) and inline formulas (`$...$`, `\(...\)`).
- **Currency protection:** Prevents currency values such as `$9.00` and `$5–$10` from being interpreted as mathematical expressions.
- **Code protection:** Preserves code blocks during mathematical formula processing.
- **Intelligent page breaks:** Prevents orphaned headings using `break-after: avoid` and keeps diagrams, equations, and code cards together using `break-inside: avoid`.
- **Repeating table headers:** Automatically repeats table headers across page breaks.
- **Page numbering:** Adds running `Page X of Y` footers.

### Desktop Interface

- Drag-and-drop PDF selection.
- Editable study-guide generation prompt.
- Configurable processing options.
- Built-in PDF merging utility.
- Test first chunk only option.
- Real-time API Usage & State dashboard.
- Persistent, non-shifting status banner.
- Quick access to generated files and output folders.
- Detailed error reporting.

---

## Installation

### 1. Obtain a Google AI Studio API Key

Studio requires a Google Gemini API key to process documents.

1. Visit [Google AI Studio – API Keys](https://aistudio.google.com/app/apikey).
2. Sign in with your Google account.
3. Create an API key.
4. Keep the key available for unlocking Studio.

**API key privacy**

Your API key is never stored or tracked by the application. The clipboard is automatically cleared after Studio has been unlocked.

### 2. Download or Build Studio

There are two ways to get started.

**Option A — Precompiled Windows Version**

Download the precompiled Windows application from the available project files.

Extract the downloaded distribution and launch:

`StudyGuide Studio.exe`

Keep the entire application directory together. The executable is distributed in PyInstaller's `onedir` format and requires its accompanying files.

**Option B — Build from Source**

Clone or download this repository and follow the Windows or WSL build instructions below.

---

## Building from Source

Studio uses PyInstaller to package the application. The following instructions cover both Windows and WSL/Linux environments.

### Windows

Open **PowerShell** in the repository directory.

**1. Install dependencies**

```powershell
python -m pip install -U google-genai PySide6 markdown pygments playwright pyinstaller
```

**2. Install Chromium**

```powershell
python -m playwright install chromium
```

**3. Compile the application**

```powershell
python -m PyInstaller --noconfirm --onedir --windowed `
  --name "StudyGuide Studio" `
  --collect-all playwright `
  --collect-submodules markdown `
  --collect-submodules pygments `
  --hidden-import process_book `
  --hidden-import pdf_fuser `
  study_guide_app.py

Copy-Item convert_mdpdf.py "dist\StudyGuide Studio\convert_mdpdf.py"
```

**4. Locate the compiled application**

```text
dist/
└── StudyGuide Studio/
    ├── StudyGuide Studio.exe
    └── convert_mdpdf.py
```

The entire `StudyGuide Studio` directory is required to run the packaged application.

### WSL / Linux

Open your WSL or Linux terminal in the repository directory.

**1. Install dependencies**

```bash
python3 -m pip install -U google-genai PySide6 markdown pygments playwright pyinstaller
```

**2. Install Chromium**

```bash
python3 -m playwright install chromium
```

**3. Compile the application**

```bash
python3 -m PyInstaller --noconfirm --onedir \
  --name "StudyGuide Studio" \
  --collect-all playwright \
  --collect-submodules markdown \
  --collect-submodules pygments \
  --hidden-import process_book \
  --hidden-import pdf_fuser \
  study_guide_app.py

cp convert_mdpdf.py "dist/StudyGuide Studio/convert_mdpdf.py"
```

**4. Locate the compiled application**

```text
dist/
└── StudyGuide Studio/
    ├── StudyGuide Studio
    └── convert_mdpdf.py
```

**Important:** PyInstaller builds for the operating system on which it runs. A build performed inside WSL produces a Linux executable, not a Windows `.exe`. To generate the Windows version, use the Windows build instructions in a native Windows Python environment.

---

## Usage Guide

### 1. Launch Studio

Start the precompiled executable or run the application directly from source:

```bash
python study_guide_app.py
```

### 2. Unlock Studio

Enter your Google AI Studio API key when prompted.

The clipboard is automatically cleared after unlocking. The application does not store or track your API key.

### 3. Import Your Textbook

Load a PDF using the built-in file selector or drag and drop it into the application.

For multiple documents, use the built-in PDF fuser (`pdf_fuser.py`) to combine them before processing.

### 4. Configure the Conversion

Before starting, configure the available processing options:

| Setting | Description |
|---|---|
| Study-guide prompt | Customize the instructions used by Gemini to generate the study guide. |
| Chunk size | Configure how many textbook pages are processed per API request. Default: 5 pages. |
| Gemini model | Select the desired Gemini model and its configured thinking level. |
| Media resolution | Choose between high and medium media resolution. |
| Test first chunk only | Process only the first chunk to evaluate the result before running the full conversion. |

### 5. Start Processing

Start the conversion and let Studio handle the processing pipeline.

Each chunk is processed individually, and completed work is saved automatically.

### 6. Monitor API Usage and Progress

The **API Usage & State** card provides real-time information about:

- API requests.
- Input tokens.
- Output tokens.
- Thinking tokens.
- Last processed page.
- Estimated API cost.

The status banner displays processing information and provides quick access to output folders and detailed error messages.

### 7. Resume or Retrieve Your Results

Processing can be stopped and resumed at any time.

Studio uses `progress.json` to identify completed chunks and continue from the last saved checkpoint without unnecessarily repeating API requests.

After processing is complete, use the output-folder shortcuts to access the generated Markdown and PDF study guides.

---

## Project Structure

```text
Studio/
├── study_guide_app.py      # Main PySide6 desktop application
├── process_book.py         # PDF processing and Gemini integration
├── pdf_fuser.py            # PDF merging utility
├── convert_mdpdf.py        # Markdown-to-PDF rendering pipeline
├── progress.json           # Processing progress and API usage ledger
├── assets/                 # Optional README screenshots and demo media
└── README.md
```

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application and processing logic |
| PySide6 | Desktop graphical interface |
| Google Gemini API | Textbook analysis and content generation |
| Playwright | Automated browser-based PDF rendering |
| Chromium | Markdown and HTML rendering engine |
| Markdown | Structured study-guide content |
| Pygments | Code syntax highlighting |
| Mermaid | Flowcharts, hierarchies, and sequence diagrams |
| KaTeX | LaTeX mathematics rendering |
| PyInstaller | Application compilation and packaging |

---
