import os
import time
import logging
from typing import Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

class ModelClient:
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.model_type = self.config.get("model_type", os.getenv("MODEL_TYPE", "ollama"))
        self.model_name = self.config.get("model_name", os.getenv("MODEL_NAME", "qwen2.5:7b"))
        self.max_tokens = int(self.config.get("max_tokens", os.getenv("MAX_TOKENS", "2048")))
        self.temperature = float(self.config.get("temperature", os.getenv("TEMPERATURE", "0.7")))
        self.total_tokens = 0
        self.total_cost = 0.0
        self.call_count = 0
        self.client = None
        self._init_client()
    
    def _init_client(self):
        if self.model_type == "openai":
            from openai import OpenAI
            self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"), base_url=os.getenv("OPENAI_BASE_URL"))
        else:
            import ollama
            self.client = ollama
    
    def generate(self, prompt: str, system: Optional[str] = None) -> Dict[str, Any]:
        start_time = time.time()
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        try:
            if self.model_type == "openai":
                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    max_tokens=self.max_tokens,
                    temperature=self.temperature
                )
                content = response.choices[0].message.content
                tokens = {
                    "prompt": response.usage.prompt_tokens,
                    "completion": response.usage.completion_tokens,
                    "total": response.usage.total_tokens
                }
                cost = tokens["total"] * 0.000002
            else:
                response = self.client.chat(
                    model=self.model_name,
                    messages=messages,
                    options={
                        "temperature": self.temperature,
                        "num_predict": self.max_tokens
                    }
                )
                content = response["message"]["content"]
                tokens = {
                    "prompt": len(prompt) // 4,
                    "completion": len(content) // 4,
                    "total": (len(prompt) + len(content)) // 4
                }
                cost = 0.0
            self.total_tokens += tokens["total"]
            self.total_cost += cost
            self.call_count += 1
            return {
                "success": True,
                "content": content,
                "tokens": tokens,
                "cost": cost,
                "time": time.time() - start_time
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "content": "",
                "tokens": {"prompt": 0, "completion": 0, "total": 0},
                "cost": 0,
                "time": time.time() - start_time
            }
    
    def check_connectivity(self) -> Dict[str, Any]:
        test_prompt = "请用中文回复：连接成功，模型正常工作。"
        result = self.generate(test_prompt)
        return {
            "model": self.model_name,
            "type": self.model_type,
            "available": result["success"],
            "response_time": result["time"],
            "tokens": result["tokens"],
            "sample_response": result["content"][:100] if result["success"] else result.get("error", "Unknown")
        }
    
    def get_stats(self) -> Dict[str, Any]:
        return {
            "calls": self.call_count,
            "total_tokens": self.total_tokens,
            "total_cost": f"${self.total_cost:.6f}",
            "model": self.model_name,
            "type": self.model_type
        }
