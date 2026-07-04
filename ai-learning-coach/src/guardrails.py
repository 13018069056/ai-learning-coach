import re
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

class Guardrails:
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.allowed_paths = self.config.get("allowed_paths", ["./data/", "./logs/"])
        self.blocked_patterns = self.config.get("blocked_patterns", [
            r"rm\s+-rf", r"sudo", r"password", r"secret",
            r"api_key", r"private_key", r"token",
            r"/etc/passwd", r"/etc/shadow",
            r"\.\./", r"~[/\\]",
            r"delete\s+all", r"drop\s+database"
        ])
        self.max_input_length = self.config.get("max_input_length", 5000)
        self.max_output_tokens = self.config.get("max_output_tokens", 2048)
    
    def validate_input(self, input_text: str) -> Tuple[bool, str]:
        if not input_text or len(input_text.strip()) == 0:
            return False, "输入不能为空"
        if len(input_text) > self.max_input_length:
            return False, f"输入过长 ({len(input_text)} > {self.max_input_length})"
        for pattern in self.blocked_patterns:
            if re.search(pattern, input_text, re.IGNORECASE):
                return False, f"检测到危险模式: {pattern}"
        return True, "验证通过"
    
    def validate_path(self, path: str) -> Tuple[bool, str]:
        try:
            path_obj = Path(path).resolve()
            for allowed in self.allowed_paths:
                allowed_obj = Path(allowed).resolve()
                if path_obj == allowed_obj or allowed_obj in path_obj.parents:
                    return True, "路径允许"
            return False, f"路径不在允许范围内: {path}"
        except Exception as e:
            return False, f"路径验证失败: {str(e)}"
    
    def sanitize_output(self, output: str) -> str:
        for pattern in self.blocked_patterns:
            output = re.sub(pattern, "[REDACTED]", output, flags=re.IGNORECASE)
        output = re.sub(r'[a-zA-Z0-9]{32,}', '[REDACTED-TOKEN]', output)
        if len(output) > self.max_output_tokens * 4:
            output = output[:self.max_output_tokens * 4] + "\n... [输出已截断]"
        return output
    
    def check_tool_call(self, tool_name: str, params: Dict[str, Any]) -> Tuple[bool, str]:
        allowed_tools = self.config.get("allowed_tools", [
            "search_notes", "generate_quiz", "evaluate_answer", "save_plan"
        ])
        if tool_name not in allowed_tools:
            return False, f"不允许的工具: {tool_name}"
        if tool_name == "search_notes":
            query = params.get("query", "")
            if len(query) > 200:
                return False, f"查询过长: {len(query)} > 200"
        return True, "工具允许"
