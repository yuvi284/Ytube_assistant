from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_community.vectorstores import Chroma
from langchain_core.prompts import PromptTemplate

# LPZh9BOjkQs

video_id = "FF01B6urN0A" # only the ID, not full URL
try:
    # In version 1.2.4, use an instance of YouTubeTranscriptApi and the fetch method
    transcript_fetcher = YouTubeTranscriptApi()
    transcript_data = transcript_fetcher.fetch(video_id, languages=["en"])

    # Flatten it to plain text (chunk is a snippet object with a 'text' attribute)
    transcript = " ".join(chunk.text for chunk in transcript_data)
    
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = splitter.create_documents([transcript])
    # print(chunks)

    embeddings = OllamaEmbeddings(model="nomic-embed-text")
    vector_store = Chroma.from_documents(
        documents=chunks, 
        embedding=embeddings,
        persist_directory="./yt_db2",
        collection_name="youtube_transcript2"
    )
    # print(f"Vector store created and persisted in yt_chatbot/yt_db")

    # Retrieval
    retriever = vector_store.as_retriever(search_type="similarity", search_kwargs={"k": 4})

    prompt = PromptTemplate(
        template="""
        You are a helpful assistant.
        Answer ONLY from the provided transcript context.
        If the context is insufficient, just say you don't know.

        {context}
        Question: {question}
        """,
        input_variables = ['context', 'question']
    )

    llm = ChatOllama(model="gemma3:1b")

    question = "is the topic of riverbank discussed in this video?"

    retrieved_docs = retriever.invoke(question)

    context_text = "\n\n".join(doc.page_content for doc in retrieved_docs)

    final_prompt = prompt.invoke({"context": context_text, "question": question})

    print(final_prompt.to_string())

    answer = llm.invoke(final_prompt)

    print(answer.content)

except TranscriptsDisabled:
    print("No captions available for this video.")