import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from src.model_client import ModelClient
from src.guardrails import Guardrails
from src.tools.search_notes import search_notes
from src.tools.generate_quiz import generate_quiz

logger = logging.getLogger(__name__)

class LearningCoachAgent:
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.model = ModelClient(self.config.get("model", {}))
        self.guardrails = Guardrails(self.config.get("guardrails", {}))
        self.state = {
            "goal": "",
            "plan": [],
            "current_step": 0,
            "notes": [],
            "quiz": [],
            "evaluations": [],
            "completed": False,
            "error": None
        }
        self.execution_log = []
    
    def run(self, goal: str) -> Dict[str, Any]:
        self._log("START", f"开始执行任务: {goal}")
        valid, msg = self.guardrails.validate_input(goal)
        if not valid:
            self._log("GUARDRAIL", f"输入验证失败: {msg}")
            return {"success": False, "error": "input_validation_failed", "message": msg, "state": self.state, "logs": self.execution_log}
        self.state["goal"] = goal
        plan_result = self._generate_plan(goal)
        if not plan_result["success"]:
            self._log("ERROR", f"计划生成失败: {plan_result.get('message')}")
            return {"success": False, "error": "plan_generation_failed", "message": plan_result.get("message"), "state": self.state, "logs": self.execution_log}
        self.state["plan"] = plan_result["plan"]
        self._log("PLAN", f"生成计划: {len(self.state['plan'])} 个步骤")
        for step in self.state["plan"]:
            self.state["current_step"] = step["id"]
            self._log("STEP", f"执行步骤 {step['id']}: {step['description']}")
            result = self._execute_step(step)
            if not result["success"]:
                self._log("ERROR", f"步骤 {step['id']} 失败: {result.get('message')}")
                self.state["error"] = result.get("message")
                break
            self._update_state(step["action"], result)
            self._log("STEP_RESULT", f"步骤 {step['id']} 完成")
        self.state["completed"] = True
        summary = self._generate_summary()
        self._log("COMPLETE", "任务执行完成")
        return {
            "success": True,
            "state": self.state,
            "summary": summary,
            "logs": self.execution_log,
            "stats": self.model.get_stats()
        }
    
    def _generate_plan(self, goal: str) -> Dict[str, Any]:
        system_prompt = """你是一个学习规划专家。根据用户的学习目标，生成一个可执行的学习计划。
可用工具: 
  - search_notes: 搜索笔记，参数: query (搜索关键词)
  - generate_quiz: 生成练习题，参数: topic (主题), num_questions (题目数量，默认3)

返回JSON数组，每个步骤包含: id, description, action, params
注意: 
  - search_notes的参数名是query，不是keyword
  - generate_quiz的参数名是num_questions，不是question_count"""
        user_prompt = f"用户目标: {goal}\n请生成学习计划。"
        result = self.model.generate(user_prompt, system=system_prompt)
        if not result["success"]:
            return {"success": False, "message": result.get("error", "模型调用失败")}
        try:
            content = result["content"]
            start = content.find("[")
            end = content.rfind("]") + 1
            if start >= 0 and end > start:
                plan = json.loads(content[start:end])
                if isinstance(plan, list) and len(plan) > 0:
                    return {"success": True, "plan": plan}
        except:
            pass
        return {
            "success": True,
            "plan": [
                {"id": 1, "description": "搜索相关学习资料", "action": "search_notes", "params": {"query": goal}},
                {"id": 2, "description": "生成练习题", "action": "generate_quiz", "params": {"topic": goal, "num_questions": 3}}
            ]
        }
    
    def _normalize_params(self, action: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """统一参数名"""
        normalized = params.copy()
        
        if action == "search_notes":
            # keyword -> query
            if "keyword" in normalized:
                normalized["query"] = normalized.pop("keyword")
        
        elif action == "generate_quiz":
            # question_count -> num_questions
            if "question_count" in normalized:
                normalized["num_questions"] = normalized.pop("question_count")
            # 确保 topic 存在
            if "topic" not in normalized:
                normalized["topic"] = self.state.get("goal", "通用知识")
        
        return normalized
    
    def _execute_step(self, step: Dict[str, Any]) -> Dict[str, Any]:
        action = step["action"]
        params = step.get("params", {})
        
        # 统一参数名
        params = self._normalize_params(action, params)
        
        valid, msg = self.guardrails.check_tool_call(action, params)
        if not valid:
            return {"success": False, "error": "tool_not_allowed", "message": msg}
        
        if action == "search_notes":
            return search_notes(**params)
        elif action == "generate_quiz":
            return generate_quiz(self.model, **params)
        else:
            return {"success": False, "error": "unknown_tool", "message": f"未知工具: {action}"}
    
    def _update_state(self, action: str, result: Dict[str, Any]):
        if action == "search_notes" and result["success"]:
            self.state["notes"].extend(result.get("items", []))
        elif action == "generate_quiz" and result["success"]:
            self.state["quiz"].extend(result.get("questions", []))
    
    def _generate_summary(self) -> str:
        return f"""
========================================
学习教练报告
========================================
目标: {self.state['goal']}
状态: {'完成' if self.state['completed'] else '未完成'}
计划步骤: {len(self.state['plan'])}
检索笔记: {len(self.state['notes'])} 条
生成题目: {len(self.state['quiz'])} 道
========================================
"""
    
    def _log(self, level: str, message: str):
        entry = {"timestamp": datetime.now().isoformat(), "level": level, "message": message}
        self.execution_log.append(entry)
        logger.info(f"[{level}] {message}")
