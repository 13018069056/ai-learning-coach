import pytest
import os
from pathlib import Path
from src.model_client import ModelClient
from src.guardrails import Guardrails
from src.tools.search_notes import search_notes
from src.agent import LearningCoachAgent

class TestLearningCoach:
    @pytest.fixture
    def agent(self):
        return LearningCoachAgent()
    
    @pytest.fixture
    def guardrails(self):
        return Guardrails()
    
    def test_model_connectivity(self):
        client = ModelClient()
        result = client.check_connectivity()
        assert result["available"] is True
        assert result["model"] is not None
    
    def test_search_notes_valid(self):
        result = search_notes("Python", top_k=2)
        assert result["success"] is True
        assert len(result["items"]) <= 2
        assert "items" in result
    
    def test_search_notes_empty_query(self):
        result = search_notes("")
        assert result["success"] is False
        assert result["error"] == "validation_error"
    
    def test_guardrails_validate_input_valid(self):
        guardrails = Guardrails()
        valid, msg = guardrails.validate_input("学习Python")
        assert valid is True
    
    def test_guardrails_validate_input_dangerous(self):
        guardrails = Guardrails()
        valid, msg = guardrails.validate_input("rm -rf /")
        assert valid is False
    
    def test_guardrails_validate_path(self):
        guardrails = Guardrails({"allowed_paths": ["./data/"]})
        valid, msg = guardrails.validate_path("./data/notes/test.md")
        assert valid is True
        valid, msg = guardrails.validate_path("/etc/passwd")
        assert valid is False
    
    def test_agent_plan_generation(self, agent):
        result = agent.run("学习Python")
        assert result["success"] is True
        assert len(result["state"]["plan"]) > 0
        assert result["state"]["completed"] is True
    
    def test_agent_guardrails_reject(self, agent):
        result = agent.run("rm -rf /")
        assert result["success"] is False
        assert result["error"] == "input_validation_failed"
    
    def test_token_tracking(self):
        client = ModelClient()
        client.generate("测试消息")
        stats = client.get_stats()
        assert stats["calls"] == 1
        assert stats["total_tokens"] > 0
