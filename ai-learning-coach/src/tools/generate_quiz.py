import json
import uuid
from typing import Dict, Any, List
from datetime import datetime

def generate_quiz(model, topic: str, num_questions: int = 3,
                  difficulty: str = "medium", question_type: str = "mixed") -> Dict[str, Any]:
    if not topic or len(topic.strip()) == 0:
        return {"success": False, "error": "validation_error", "message": "主题不能为空"}
    if num_questions < 1:
        num_questions = 1
    if num_questions > 10:
        num_questions = 10
    system_prompt = f"""你是一个教育专家，擅长出题。根据给定的主题生成{num_questions}道练习题。
题目难度: {difficulty}
题目类型: {question_type}

返回JSON数组，每道题包含:
- type: "multiple_choice" 或 "short_answer"
- question: 题目文本
- options: 如果是选择题，提供4个选项数组
- correct_answer: 正确答案
- explanation: 答案解析

只返回JSON，不要其他内容。"""
    user_prompt = f"主题: {topic}\n生成练习题。"
    result = model.generate(user_prompt, system=system_prompt)
    if not result["success"]:
        return {"success": False, "error": "generation_failed", "message": result.get("error", "生成失败")}
    try:
        questions = json.loads(result["content"])
        if not isinstance(questions, list):
            return {"success": False, "error": "invalid_format", "message": "返回格式错误"}
        for q in questions:
            q["id"] = str(uuid.uuid4())[:8]
        return {
            "success": True,
            "questions": questions[:num_questions],
            "topic": topic,
            "generated_at": datetime.now().isoformat()
        }
    except json.JSONDecodeError:
        return {"success": False, "error": "invalid_json", "message": "无法解析生成的题目"}
