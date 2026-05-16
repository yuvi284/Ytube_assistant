import os
import re
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_pinecone import PineconeVectorStore
from pinecone import Pinecone, ServerlessSpec
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

# Load Environment Variables
load_dotenv()

app = Flask(__name__)
CORS(app) # Enable CORS so Chrome Extension can talk to it

# --- Pinecone Setup ---
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = "youtube-index"
pc = Pinecone(api_key=PINECONE_API_KEY)

# Initialize Models
embeddings = OllamaEmbeddings(model="nomic-embed-text")
llm = ChatOllama(model="llama3.2:3b")
prompt = PromptTemplate.from_template("""
You are a helpful assistant. Answer the question based ONLY on the following context and the chat history provided.
Use Markdown for formatting:
- Use **bold** for emphasis.
- Use # for headings.
- Use `code` for snippets.
- Use bullet points for lists.
- Use paragraphs for long explanations.

Chat History:
{chat_history}

Context:
{context}

Question: {question}

Answer:""")

# Helper Functions
def get_video_id(url):
    regex = r"(?:v=|\/)([0-9A-Za-z_-]{11}).*"
    match = re.search(regex, url)
    return match.group(1) if match else None

@app.route('/process_video', methods=['POST'])
def process_video():
    data = request.json
    url = data.get('url')
    video_id = get_video_id(url)
    
    if not video_id:
        return jsonify({"error": "Invalid URL"}), 400

    db_path = f"./db/{video_id}" # Local state check if needed, but Pinecone is primary
    index = pc.Index(INDEX_NAME)
    stats = index.describe_index_stats()
    
    if video_id not in stats.get('namespaces', {}):
        if data.get('check_only'):
            return jsonify({"status": "not_indexed", "video_id": video_id})
            
        try:
            loader = YouTubeTranscriptApi()
            # Try English first, then fall back to Hindi
            transcript_data = loader.fetch(video_id, languages=["en", "hi"])
            text = " ".join(chunk.text for chunk in transcript_data)
            chunks = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200).create_documents([text])
            PineconeVectorStore.from_documents(
                documents=chunks,
                embedding=embeddings,
                index_name=INDEX_NAME,
                namespace=video_id
            )
            return jsonify({"status": "indexed", "video_id": video_id})
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    return jsonify({"status": "already_indexed", "video_id": video_id})

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    video_id = data.get('video_id')
    question = data.get('question')
    history = data.get('history', []) # Expecting list of strings like ["User: hello", "AI: hi"]
    
    if not video_id or not question:
        return jsonify({"error": "Missing video_id or question"}), 400

    try:
        vector_store = PineconeVectorStore(index_name=INDEX_NAME, embedding=embeddings, namespace=video_id)
        retriever = vector_store.as_retriever(search_kwargs={"k": 4})
        
        chat_history_str = "\n".join(history)
        
        # Simple RAG chain
        rag_chain = (
            {"context": retriever, "question": RunnablePassthrough(), "chat_history": lambda x: chat_history_str} 
            | prompt 
            | llm 
            | StrOutputParser()
        )
        
        answer = rag_chain.invoke(question)
        return jsonify({"answer": answer})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(port=5000, debug=True)
