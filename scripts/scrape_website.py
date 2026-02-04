#!/usr/bin/env python3
"""
Web Sitesi Scraping Script
==========================
Web sitesini tarayarak bilgi bankasını günceller.
Tek başına çalıştırılabilir.
"""

import asyncio
import sys
import os

# Proje root'unu path'e ekle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.rag.retriever import retriever


async def main():
    print("🌐 Erdal Koçyiğit Ayakkabı web sitesi taranıyor...")
    print("=" * 50)
    
    # Mevcut durumu göster
    stats_before = retriever.get_stats()
    print(f"📊 Mevcut KB durumu: {stats_before['total_chunks']} chunk")
    
    # Scraping başlat
    print("\n🔄 Scraping başlıyor...")
    chunk_count = await retriever.update_knowledge_base(max_pages=30)
    
    # Sonucu göster
    stats_after = retriever.get_stats()
    print("\n" + "=" * 50)
    print(f"✅ Tamamlandı!")
    print(f"📄 Taranan sayfa: {stats_after['scraped_pages']}")
    print(f"📦 Eklenen chunk: {chunk_count}")
    print(f"📊 Toplam chunk: {stats_after['total_chunks']}")


if __name__ == "__main__":
    asyncio.run(main())
