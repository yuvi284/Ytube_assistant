# YouTube Video RAG Chatbot

A powerful Retrieval-Augmented Generation (RAG) application that allows you to chat with any YouTube video. The application fetches the video transcript, chunks and embeds the data, and stores it in a Pinecone vector database. You can then interact with the video's content using local Large Language Models (LLMs) via Ollama.

This project includes a **CLI Agent**, a **Flask REST Server**, and a structure designed to communicate with a **Chrome Extension** for a seamless user experience.

## Features
- **YouTube Transcript Processing:** Automatically fetches video transcripts (English/Hindi fallback).
- **Pinecone Vector Database:** Efficient cloud-based vector storage using namespaces to isolate data per video.
- **Local LLMs via Ollama:** Utilizes `llama3.2:3b` for conversational responses and `nomic-embed-text` for fast local embeddings.
- **RESTful API Backend:** A Flask server providing endpoints for a Chrome Extension to interact with the chatbot.
- **Interactive CLI Mode:** Chat directly in your terminal using `agent.py`.

## Tech Stack
- **Framework:** [LangChain](https://python.langchain.com/)
- **Vector Store:** [Pinecone](https://www.pinecone.io/) (Serverless AWS)
- **Local LLMs:** [Ollama](https://ollama.com/)
- **Backend:** Flask & Flask-CORS
- **Transcript Parsing:** `youtube-transcript-api`

## Installation

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd yt_chatbot
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On Mac/Linux:
   source venv/bin/activate
   ```

3. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Install Ollama & Models:**
   Ensure [Ollama](https://ollama.com/) is installed and running on your system, then pull the required models:
   ```bash
   ollama pull llama3.2:3b
   ollama pull nomic-embed-text
   ```

5. **Environment Variables:**
   Create a `.env` file in the root directory and add your Pinecone API Key:
   ```env
   PINECONE_API_KEY=your_pinecone_api_key_here
   ```

## Usage

### Option 1: Run the Terminal CLI
Interact with videos directly from your command line.
```bash
python agent.py
```
*Paste a YouTube URL when prompted, wait for the transcript to be indexed in Pinecone, and start chatting.*

### Option 2: Run the Flask API Server (For Chrome Extension)
Start the backend server to communicate with the frontend extension.
```bash
python server.py
```
*The server will run on `http://localhost:5000` and exposes `/process_video` and `/chat` endpoints.*

## Project Structure
- `server.py`: Flask API backend to process videos and serve chat responses.
- `agent.py`: Command Line Interface (CLI) version of the application.
- `yt_data_fetch.py`: Legacy/Local script showcasing Chroma DB integration instead of Pinecone.
- `/extension/`: Directory designated for the Chrome Extension UI.
- `.env`: Environment variables (not tracked by Git).
