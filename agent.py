import os
import re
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

# --- Pinecone Setup ---
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = "youtube-index"

pc = Pinecone(api_key=PINECONE_API_KEY)

# Ensure index exists
if INDEX_NAME not in [idx.name for idx in pc.list_indexes()]:
    print(f"Creating Pinecone index '{INDEX_NAME}'...")
    pc.create_index(
        name=INDEX_NAME,
        dimension=768,  # nomic-embed-text dimension
        metric="cosine",
        spec=ServerlessSpec(cloud="aws", region="us-east-1")
    )

def get_video_id(url):
    regex = r"(?:v=|\/)([0-9A-Za-z_-]{11}).*"
    match = re.search(regex, url)
    return match.group(1) if match else None

def get_vector_store(url, embeddings):
    video_id = get_video_id(url)
    if not video_id:
        print("Invalid URL.")
        return None

    # Connect to Pinecone index
    # We use 'namespace' to store different videos in the same index
    print(f"Checking Pinecone for video {video_id}...")
    
    # Check if namespace exists by describing index stats
    index = pc.Index(INDEX_NAME)
    stats = index.describe_index_stats()
    
    if video_id in stats.get('namespaces', {}):
        print("Video already indexed in Pinecone. Loading instantly...")
        return PineconeVectorStore(index_name=INDEX_NAME, embedding=embeddings, namespace=video_id)

    print(f"New video detected. Fetching transcript and uploading to Pinecone...")
    try:
        loader = YouTubeTranscriptApi()
        data = loader.fetch(video_id, languages=["en"])
        text = " ".join(chunk.text for chunk in data)
        
        chunks = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200).create_documents([text])
        
        # Upload to Pinecone
        vector_store = PineconeVectorStore.from_documents(
            documents=chunks,
            embedding=embeddings,
            index_name=INDEX_NAME,
            namespace=video_id
        )
        print("Upload complete.")
        return vector_store
    except Exception as e:
        print(f"Error indexing video: {e}")
        return None

# --- Setup ---
embeddings = OllamaEmbeddings(model="nomic-embed-text")
llm = ChatOllama(model="llama3.2:3b")
prompt = PromptTemplate.from_template("Answer based ONLY on context:\n{context}\n\nQuestion: {question}")

print("\n--- Production-Ready YouTube Chatbot (Pinecone) ---")

while True:
    url = input("\nPaste YouTube URL (or 'quit'): ")
    if url.lower() in ['quit', 'exit']: break
    
    vector_store = get_vector_store(url, embeddings)
    if not vector_store: continue

    retriever = vector_store.as_retriever(search_kwargs={"k": 4})
    rag_chain = ({"context": retriever, "question": RunnablePassthrough()} | prompt | llm | StrOutputParser())

    print("\nChatting with video! Type 'new' to change video or 'exit' to quit.")
    while True:
        user_input = input("\nYou: ")
        if user_input.lower() == 'new': break
        if user_input.lower() in ['exit', 'quit']: exit()
        
        print("\nAI: ", end="", flush=True)
        for chunk in rag_chain.stream(user_input):
            print(chunk, end="", flush=True)
        print("\n")
