import os
import re
from pathlib import Path
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)

class NoteSearcher:
    def __init__(self, data_dir: str = "./data/notes"):
        self.data_dir = Path(data_dir)
        self.notes = {}
        self._initialize()
    
    def _initialize(self):
        if not self.data_dir.exists():
            self.data_dir.mkdir(parents=True, exist_ok=True)
            self._create_sample_notes()
        self._load_notes()
    
    def _create_sample_notes(self):
        samples = {
            "python_basics.md": "# Python基础知识\n\n## 列表推导式\n列表推导式是Python中一种简洁的创建列表的方式。\n语法: [expression for item in iterable if condition]\n示例: [x**2 for x in range(10) if x % 2 == 0]",
            "ml_evaluation.md": "# 机器学习评估指标\n\n## 准确率\n准确率 = (TP + TN) / (TP + TN + FP + FN)\n适用于平衡数据集",
            "data_structures.md": "# 数据结构\n\n## 栈\n后进先出(LIFO)结构\n主要操作: push, pop, peek\n\n## 队列\n先进先出(FIFO)结构\n主要操作: enqueue, dequeue"
        }
        for filename, content in samples.items():
            file_path = self.data_dir / filename
            file_path.write_text(content, encoding="utf-8")
        logger.info(f"Created {len(samples)} sample notes")
    
    def _load_notes(self):
        self.notes = {}
        for file_path in self.data_dir.glob("*.md"):
            try:
                content = file_path.read_text(encoding="utf-8")
                self.notes[file_path.stem] = {
                    "content": content,
                    "source": str(file_path),
                    "title": file_path.stem
                }
            except Exception as e:
                logger.warning(f"Failed to load {file_path}: {e}")
        logger.info(f"Loaded {len(self.notes)} notes")
    
    def search(self, query: str, top_k: int = 3) -> Dict[str, Any]:
        if not query or len(query.strip()) == 0:
            return {"success": False, "error": "validation_error", "message": "查询不能为空"}
        if len(query) > 200:
            return {"success": False, "error": "validation_error", "message": f"查询过长 ({len(query)} > 200)"}
        if top_k < 1:
            top_k = 1
        if top_k > 5:
            top_k = 5
        results = []
        query_lower = query.lower()
        for title, data in self.notes.items():
            content_lower = data["content"].lower()
            relevance = self._calculate_relevance(query_lower, content_lower)
            if relevance > 0:
                snippet = self._extract_snippet(data["content"], query_lower)
                results.append({
                    "title": title,
                    "snippet": snippet[:200],
                    "source": data["source"],
                    "relevance_score": round(relevance, 3)
                })
        results.sort(key=lambda x: x["relevance_score"], reverse=True)
        results = results[:top_k]
        if not results:
            return {"success": True, "items": [], "total_found": 0, "message": "no_results"}
        return {"success": True, "items": results, "total_found": len(results)}
    
    def _calculate_relevance(self, query: str, content: str) -> float:
        query_words = set(query.split())
        content_words = set(content.split())
        if not query_words:
            return 0.0
        matches = len(query_words & content_words)
        return matches / len(query_words)
    
    def _extract_snippet(self, content: str, query: str, max_len: int = 200) -> str:
        lines = content.split("\n")
        for line in lines:
            if query in line.lower():
                line = line.strip()
                if len(line) > max_len:
                    line = line[:max_len] + "..."
                return line
        first_line = lines[0].strip() if lines else ""
        if len(first_line) > max_len:
            first_line = first_line[:max_len] + "..."
        return first_line


_searcher = None

def search_notes(query: str = None, keyword: str = None, top_k: int = 3) -> Dict[str, Any]:
    """搜索笔记 - 支持 query 和 keyword 两种参数名"""
    global _searcher
    if _searcher is None:
        _searcher = NoteSearcher()
    # 支持两种参数名
    search_query = query or keyword
    if search_query is None:
        return {"success": False, "error": "validation_error", "message": "查询不能为空"}
    return _searcher.search(search_query, top_k)
