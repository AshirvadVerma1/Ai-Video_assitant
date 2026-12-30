# 🎬 AI Video Assistant
### Turn Any Video into Searchable Knowledge with Gemini AI

An intelligent, RAG-powered video understanding platform that transforms YouTube videos and uploaded recordings into structured, searchable, and actionable knowledge.

Built with **Google Gemini AI, Python, Streamlit, and Retrieval-Augmented Generation (RAG)**.

---

## 🌟 Overview

Watching lengthy videos, attending recorded lectures, and reviewing meetings can be time-consuming.

**AI Video Assistant** solves this problem by allowing users to extract meaningful information from video content without manually reviewing the entire recording.

Simply provide a YouTube URL or upload a video recording.

The system automatically:

- 🎙️ Generates multilingual transcripts
- 📝 Creates intelligent video summaries
- ✅ Extracts actionable tasks
- 🎯 Identifies important decisions
- ❓ Detects unresolved questions
- 🧠 Builds a searchable knowledge base
- 💬 Enables interactive AI-powered conversations
- 🔍 Retrieves relevant information using RAG

### One API Key. Multiple AI Capabilities.

Powered by Google's Gemini ecosystem.

No separate PyTorch, Whisper, ChromaDB, or system-wide FFmpeg installation required.

---

## 🚀 Key Features

### 🎥 1. Video Processing

Supports:

- YouTube video URLs
- Uploaded recordings
- Educational lectures
- Business meetings
- Technical tutorials
- Interviews and discussions

The system processes video audio into smaller segments for efficient transcription.

### 🎙️ 2. Multilingual AI Transcription

Gemini AI converts audio into readable text.

Features:

- English transcription
- Hindi transcription
- Hinglish transcription
- Speaker identification
- Segment-based processing

### 📝 3. Intelligent Video Summarization

Automatically generates structured notes containing:

- Video title
- Comprehensive summary
- Important discussion points
- Action items
- Key decisions
- Open questions

### 🧠 4. Retrieval-Augmented Generation (RAG)

The application uses RAG to answer questions grounded in video transcripts.

Instead of relying entirely on the language model's general knowledge, the system retrieves relevant transcript sections before generating answers.

#### RAG Workflow

1. Extract video transcript.
2. Divide transcript into smaller chunks.
3. Generate embeddings using Gemini.
4. Store searchable transcript representations.
5. Accept natural-language questions.
6. Retrieve relevant transcript chunks.
7. Generate context-aware answers.

If embedding generation fails, the application can fall back to keyword-based retrieval.

### 💬 5. Interactive Video Chat

Ask questions such as:

- What are the main topics discussed?
- Explain the third concept in simple language.
- What decisions were made?
- What tasks were assigned?
- What questions remain unanswered?
- Summarize the important technical explanations.

### 📋 6. Action Item Extraction

Automatically identifies tasks discussed in the recording.

Useful for:

- Team meetings
- Project discussions
- Recorded planning sessions
- Academic group projects

### 🌐 7. User-Friendly Interface

Built using Streamlit.

Provides a simple workflow for uploading videos, reviewing AI-generated notes, and asking questions about the content.

---

## 🏗️ System Architecture

```text
              USER
                |
        YouTube URL / Upload
                |
                v
          Media Processor
          (yt-dlp + FFmpeg)
                |
                v
         Audio Segmentation
                |
                v
          Gemini AI Model
          (Transcription)
                |
                v
          Video Transcript
                |
        +-------+--------+
        |                |
        v                v
   AI Analyzer       RAG Pipeline
        |                |
        v                v
   Structured Notes   Text Chunking
        |                |
        |                v
        |           Gemini Embeddings
        |                |
        |                v
        |           Retrieval Engine
        |                |
        |                v
        |           Gemini Response
        |                |
        +-------+--------+
                |
                v
         Streamlit Dashboard
                |
        +-------+--------+
        |                |
        v                v
     AI Notes        Video Chat
```

---

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| AI Model | Google Gemini |
| Transcription | Gemini Multimodal AI |
| Embeddings | gemini-embedding-001 |
| Retrieval | Custom RAG Pipeline |
| Video Download | yt-dlp |
| Audio Processing | Bundled FFmpeg |
| Structured Analysis | Gemini JSON Output |
| Configuration | python-dotenv |
| Testing | Python unittest |

---

## 📁 Project Structure

```text
AI-Video-Assistant/
│
├── app.py
├── cli.py
├── start.bat
├── requirements.txt
├── .env.example
├── README.md
│
├── core/
│   ├── media.py
│   ├── transcriber.py
│   ├── analyzer.py
│   └── rag.py
│
├── ui/
│   └── styles.py
│
└── tests/
```

### Module Responsibilities

| Module | Responsibility |
|---|---|
| `app.py` | Streamlit application |
| `cli.py` | Command-line interface |
| `core/media.py` | Media download and audio processing |
| `core/transcriber.py` | Gemini-powered transcription |
| `core/analyzer.py` | Structured video analysis |
| `core/rag.py` | Embeddings, retrieval, and chat |
| `ui/styles.py` | Interface styling |

---

## ⚡ Installation

### Prerequisites

- Python
- Internet connection
- Google Gemini API key

Get your API key:

https://aistudio.google.com/apikey

### 🪟 Windows Installation

The easiest way to start the application:

**Double-click `start.bat`.**

On the first launch, the script:

1. Creates a Python virtual environment.
2. Installs required dependencies.
3. Requests your Gemini API key.
4. Configures the application.
5. Launches Streamlit in your browser.

### 🐧 Linux / macOS Installation

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create the environment file:

```bash
cp .env.example .env
```

Add your Gemini API key:

```env
GEMINI_API_KEY=your_api_key_here
```

Start the application:

```bash
streamlit run app.py
```

---

## ⚙️ Environment Configuration

Configure the application through `.env`.

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.7-flash
```

Additional supported settings:

- `GEMINI_EMBED_MODEL`
- `CHUNK_MINUTES`

The application attempts older supported models when the configured model is unavailable.

**Important:** Model availability depends on your Gemini API access. Verify the configured model before deployment.

Never commit your actual `.env` file or API key to GitHub.

---

## 🖥️ Command-Line Interface

The application also supports command-line execution.

### Process a YouTube Video

```bash
python cli.py "YOUTUBE_URL" --save notes.md
```

### Process a Local Recording

```bash
python cli.py "recording.mp4" --save notes.md
```

The generated notes are saved to the specified Markdown file.

---

## 🔬 How the AI Pipeline Works

### Step 1: Media Extraction

The system downloads or reads the supplied media.

`yt-dlp` handles YouTube downloads.

Bundled FFmpeg converts the audio into manageable segments.

### Step 2: Audio Transcription

Each audio segment is submitted to Gemini for transcription.

The system supports Hindi, English, and Hinglish.

### Step 3: Structured Analysis

Gemini analyzes the transcript and produces structured JSON containing:

- Title
- Summary
- Action items
- Decisions
- Open questions

### Step 4: Knowledge Representation

The transcript is divided into smaller chunks.

Gemini embeddings represent the semantic meaning of those chunks.

### Step 5: Context Retrieval

When the user asks a question, the retrieval system searches for relevant transcript sections.

### Step 6: Response Generation

Retrieved context is passed to Gemini.

Gemini generates a response based on the available transcript information.

---

## 🎯 Real-World Applications

### 🎓 Education

Students can summarize recorded lectures, revise important concepts, and ask questions about course material.

### 💼 Business Meetings

Teams can extract decisions, action items, and unresolved questions from meeting recordings.

### 👨‍💻 Technical Learning

Developers can analyze programming tutorials and retrieve explanations of specific concepts.

### 📚 Research

Researchers can analyze recorded discussions, interviews, and educational presentations.

### 🎤 Interviews

Users can convert recorded interviews into structured notes and searchable transcripts.

---

## 🧪 Testing

Run the test suite:

```bash
python -m unittest discover -s tests -v
```

The provided tests do not require a Gemini API key.

---

## 🛠️ Troubleshooting

### Gemini API Quota Exceeded

**Problem:** HTTP 429 or quota error.

**Possible solutions:**

- Check API usage and quota.
- Retry after the applicable rate-limit window.
- Process a shorter recording.
- Verify your selected model.

### YouTube Download Failure

Some videos may be restricted or unavailable for download.

Try uploading a recording that you have permission to process.

The Windows startup script updates `yt-dlp` when launched.

### Gemini Model Unavailable

Verify that the configured model is accessible through your API key.

The application can attempt fallback models.

---

## 🔮 Future Enhancements

Planned improvements:

- Timestamp-based video citations
- Multi-video knowledge bases
- Cross-video question answering
- AI-generated quizzes
- Automatic flashcards
- Speaker-specific summaries
- Multilingual translation
- PDF and Markdown export
- Persistent vector database
- Meeting productivity dashboard
- Automatic topic detection
- Transcript-grounded answer verification

---

## 🔐 Security and Privacy

Recommended practices:

- Store API keys in environment variables.
- Never expose API credentials in frontend code.
- Add `.env` to `.gitignore`.
- Process only recordings you are authorized to use.
- Inform users when their media is processed by an external AI service.
- Avoid retaining sensitive recordings unnecessarily.

---

## 🏆 Project Vision

**AI Video Assistant aims to transform passive video consumption into interactive knowledge discovery.**

By combining multimodal AI, structured information extraction, and retrieval-augmented generation, the platform helps users move beyond simply watching videos.

It enables them to understand, search, question, and act on video content.

---

## ⭐ Support

If you find this project useful, consider starring the repository.

Contributions, suggestions, and improvements are welcome.

---

### Built with Python, Streamlit, RAG, and Google Gemini AI.
