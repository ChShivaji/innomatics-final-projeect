import os
import chromadb
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings

class VectorStore:
    def __init__(self, persist_directory="./chroma_db"):
        self.persist_directory = persist_directory
        self.embedding_function = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        
    def add_documents(self, chunks):
        """
        Creates or updates the vector store with document chunks.
        """
        vector_store = Chroma.from_documents(
            documents=chunks,
            embedding=self.embedding_function,
            persist_directory=self.persist_directory
        )
        return vector_store

    def get_retriever(self, search_kwargs={"k": 3}):
        """
        Returns a retriever instance if the vector store exists.
        """
        if not os.path.exists(self.persist_directory):
            return None
            
        vector_store = Chroma(
            persist_directory=self.persist_directory,
            embedding_function=self.embedding_function
        )
        return vector_store.as_retriever(search_kwargs=search_kwargs)
