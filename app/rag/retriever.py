"""
RAG Retriever
=============
Information retrieval module. Fetches relevant information
from the vector database based on user queries.
"""

from typing import Optional
import structlog

from app.rag.vector_store import vector_store
from app.rag.web_scraper import web_scraper

logger = structlog.get_logger(__name__)


class Retriever:
    """
    RAG Information Retriever.
    Returns the most relevant context for user queries.
    """
    
    def __init__(self):
        self.vector_store = vector_store
        self.web_scraper = web_scraper
    
    async def get_context(self, query: str, n_results: int = 3) -> Optional[str]:
        """
        Get relevant context for user query.
        
        Args:
            query: User's question
            n_results: Number of results to return
        
        Returns:
            Combined context text or None
        """
        # Search in vector database
        results = await self.vector_store.search(query, n_results)
        
        if not results:
            logger.info("No context found for query", query=query[:50])
            return None
        
        # Combine results
        context_parts = []
        for i, result in enumerate(results, 1):
            source = result.get("metadata", {}).get("title", "Unknown Source")
            content = result.get("content", "")
            
            context_parts.append(f"[Source {i}: {source}]\n{content}")
        
        context = "\n\n---\n\n".join(context_parts)
        
        logger.info(
            "Context retrieved",
            query=query[:50],
            context_length=len(context)
        )
        
        return context
    
    async def update_knowledge_base(self, max_pages: int = 50) -> int:
        """
        Update knowledge base by scraping website.
        
        Args:
            max_pages: Maximum number of pages to scrape
        
        Returns:
            Number of chunks added
        """
        logger.info("Starting knowledge base update...")
        
        # Scrape website
        documents = await self.web_scraper.scrape_website(max_pages)
        
        if not documents:
            logger.warning("No documents scraped")
            return 0
        
        # Add to vector database
        chunk_count = await self.vector_store.add_documents(documents)
        
        logger.info(
            "Knowledge base updated",
            documents=len(documents),
            chunks=chunk_count
        )
        
        return chunk_count
    
    def get_stats(self) -> dict:
        """Return knowledge base statistics"""
        return {
            "total_chunks": self.vector_store.get_collection_count(),
            "scraped_pages": len(self.web_scraper.visited_urls)
        }


# Singleton instance
retriever = Retriever()
