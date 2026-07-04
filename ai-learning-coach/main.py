import os
import sys
import argparse
import logging
from dotenv import load_dotenv
from src.model_client import ModelClient
from src.agent import LearningCoachAgent

load_dotenv()
os.makedirs("logs", exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/agent.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def check_model():
    print("=" * 50)
    print("模型连通性测试")
    print("=" * 50)
    client = ModelClient()
    result = client.check_connectivity()
    print(f"模型: {result['model']}")
    print(f"类型: {result['type']}")
    print(f"状态: {'可用' if result['available'] else '不可用'}")
    print(f"响应时间: {result['response_time']:.2f}s")
    print(f"Token: {result['tokens']['total']}")
    print(f"响应: {result['sample_response'][:100]}...")
    if not result['available']:
        print("\n⚠️ 模型不可用，请检查:")
        print("  - Ollama是否运行: ollama serve")
        print("  - 模型是否下载: ollama pull qwen2.5:7b")
        return False
    return True

def run_agent(goal: str):
    print("=" * 50)
    print("智能学习教练")
    print("=" * 50)
    print(f"目标: {goal}")
    print("-" * 50)
    agent = LearningCoachAgent()
    result = agent.run(goal)
    print("\n" + "=" * 50)
    print("执行结果")
    print("=" * 50)
    if not result['success']:
        print(f"失败: {result.get('message')}")
        return result
    print(result['summary'])
    if result['state']['notes']:
        print("\n检索到的笔记:")
        for note in result['state']['notes'][:3]:
            print(f"  - {note['title']} (相关度: {note['relevance_score']})")
    if result['state']['quiz']:
        print(f"\n生成的题目 ({len(result['state']['quiz'])}道):")
        for q in result['state']['quiz'][:2]:
            print(f"  - {q['question'][:50]}...")
    print("\n执行日志:")
    for log in result['logs'][-5:]:
        print(f"  [{log['timestamp'][11:19]}] {log['level']}: {log['message'][:60]}")
    print("\n统计:")
    stats = result.get('stats', {})
    print(f"  调用次数: {stats.get('calls', 0)}")
    print(f"  总Token: {stats.get('total_tokens', 0)}")
    print(f"  总成本: {stats.get('total_cost', '$0')}")
    return result

def main():
    parser = argparse.ArgumentParser(description='AI学习教练')
    parser.add_argument('--check-model', action='store_true', help='测试模型连通性')
    parser.add_argument('--goal', type=str, help='学习目标')
    parser.add_argument('--interactive', '-i', action='store_true', help='交互模式')
    args = parser.parse_args()
    if args.check_model:
        sys.exit(0 if check_model() else 1)
    if args.interactive:
        print('智能学习教练 - 交互模式 (输入 quit 退出)')
        while True:
            goal = input("\n请输入学习目标: ")
            if goal.lower() in ['quit', 'exit', 'q']:
                break
            if goal.strip():
                run_agent(goal)
        return
    if args.goal:
        run_agent(args.goal)
        return
    parser.print_help()

if __name__ == '__main__':
    main()
