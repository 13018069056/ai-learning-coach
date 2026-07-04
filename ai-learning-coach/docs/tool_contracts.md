# MCP风格工具契约

## 工具: search_notes

| 属性 | 值 |
|------|-----|
| **工具名称** | search_notes |
| **版本** | 1.0.0 |
| **描述** | 在本地笔记库中搜索与查询相关的笔记片段 |

### 输入参数

| 参数名 | 类型 | 必填 | 默认值 | 约束 | 描述 |
|--------|------|------|--------|------|------|
| query | string | ✅ | - | 1-200字符 | 搜索查询字符串 |
| top_k | integer | ❌ | 3 | 1-5 | 返回结果数量 |

### 输出结构

| 字段名 | 类型 | 描述 |
|--------|------|------|
| success | boolean | 是否成功 |
| items | array | 匹配的笔记条目列表 |
| items[].title | string | 笔记标题 |
| items[].snippet | string | 匹配内容片段（≤200字符） |
| items[].source | string | 源文件路径 |
| items[].relevance_score | number | 相关性分数 (0-1) |
| total_found | integer | 匹配总数 |

### 失败模式

| 错误码 | 触发条件 |
|--------|---------|
| validation_error | query为空或长度不足 |
| knowledge_base_missing | 笔记目录不存在 |
| no_results | 无匹配结果 |

### 安全边界

- 只读取 `./data/notes/` 目录
- 不访问任何其他本地路径
- 返回片段自动截断至200字符
