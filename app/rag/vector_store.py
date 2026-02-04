"""
Vector Database (ChromaDB)
==========================
Embedding storage and semantic search for RAG system.
"""

import chromadb
from typing import List, Dict, Optional
import structlog
import hashlib
import os

from app.core.config import settings, business_config

logger = structlog.get_logger(__name__)


class VectorStore:
    """
    ChromaDB-based vector database.
    Stores text embeddings and performs semantic search.
    """
    
    def __init__(self):
        # Create persist directory
        os.makedirs(settings.chroma_persist_dir, exist_ok=True)
        
        # ChromaDB PersistentClient (v0.4+ API)
        self.client = chromadb.PersistentClient(
            path=settings.chroma_persist_dir
        )
        
        # Create or get collection
        self.collection = self.client.get_or_create_collection(
            name=settings.chroma_collection_name,
            metadata={"description": f"{business_config.business_name} Knowledge Base"}
        )
        
        logger.info(
            "VectorStore initialized",
            collection=settings.chroma_collection_name,
            persist_dir=settings.chroma_persist_dir
        )
    
    def _generate_id(self, text: str) -> str:
        """Generate unique ID for text"""
        return hashlib.md5(text.encode()).hexdigest()
    
    def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """
        Split text into chunks.
        
        Args:
            text: Text to split
            chunk_size: Character size of each chunk
            overlap: Overlap between chunks
        
        Returns:
            List of chunks
        """
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            
            # Try to break at sentence end
            if end < len(text):
                last_period = chunk.rfind('.')
                last_newline = chunk.rfind('\n')
                break_point = max(last_period, last_newline)
                
                if break_point > chunk_size * 0.5:
                    chunk = chunk[:break_point + 1]
                    end = start + break_point + 1
            
            if chunk.strip():
                chunks.append(chunk.strip())
            
            start = end - overlap
        
        return chunks
    
    async def add_documents(
        self,
        documents: List[Dict[str, str]],
        chunk_size: int = 500
    ) -> int:
        """
        Add documents to vector database.
        
        Args:
            documents: [{"url": str, "title": str, "content": str}, ...]
            chunk_size: Chunk size
        
        Returns:
            Number of chunks added
        """
        all_chunks = []
        all_metadatas = []
        all_ids = []
        
        for doc in documents:
            chunks = self._chunk_text(doc["content"], chunk_size)
            
            for i, chunk in enumerate(chunks):
                chunk_id = f"{self._generate_id(doc['url'])}_{i}"
                
                all_chunks.append(chunk)
                all_metadatas.append({
                    "url": doc["url"],
                    "title": doc["title"],
                    "chunk_index": i
                })
                all_ids.append(chunk_id)
        
        if all_chunks:
            # ChromaDB uses its own embedding model
            self.collection.add(
                documents=all_chunks,
                metadatas=all_metadatas,
                ids=all_ids
            )
            
            # PersistentClient saves automatically
            
            logger.info(
                "Documents added to vector store",
                document_count=len(documents),
                chunk_count=len(all_chunks)
            )
        
        return len(all_chunks)
    
    def add_document(self, content: str, metadata: Dict) -> str:
        """
        Add single document to vector store.
        
        Args:
            content: Document content
            metadata: Document metadata
        
        Returns:
            Document ID
        """
        doc_id = self._generate_id(content)
        
        self.collection.add(
            documents=[content],
            metadatas=[metadata],
            ids=[doc_id]
        )
        
        return doc_id
    
    async def search(
        self,
        query: str,
        n_results: int = 3
    ) -> List[Dict]:
        """
        Perform semantic search.
        
        Args:
            query: Search query
            n_results: Number of results to return
        
        Returns:
            [{"content": str, "metadata": dict, "score": float}, ...]
        """
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=n_results
            )
            
            output = []
            if results and results['documents']:
                for i, doc in enumerate(results['documents'][0]):
                    output.append({
                        "content": doc,
                        "metadata": results['metadatas'][0][i] if results['metadatas'] else {},
                        "score": results['distances'][0][i] if results['distances'] else 0
                    })
            
            logger.info(
                "Search completed",
                query=query[:50],
                results_count=len(output)
            )
            
            return output
            
        except Exception as e:
            logger.error("Search failed", error=str(e))
            return []
    
    def get_collection_count(self) -> int:
        """Return document count in collection"""
        return self.collection.count()
    
    def clear_collection(self):
        """Clear collection"""
        self.client.delete_collection(settings.chroma_collection_name)
        self.collection = self.client.create_collection(
            name=settings.chroma_collection_name
        )
        logger.info("Collection cleared")


# Singleton instance
vector_store = VectorStore()
