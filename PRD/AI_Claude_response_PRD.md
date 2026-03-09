## 评估结论：**不太适合用 LangGraph**

---

### 为什么不适合？

LangGraph 的价值在于**复杂的多步骤决策、分支、循环、多Agent协作**。对照你的 PRD 来看：

**你的核心流程是：**
```
获取聊天记录 → 组装上下文 → LLM 生成回复 → 发送回复
```

这是一条**线性流水线**，没有：
- ❌ 复杂条件分支（要么A要么B的决策树）
- ❌ 循环重试逻辑
- ❌ 多 Agent 协作
- ❌ 工具调用决策（不需要 LLM 来决定调不调用工具，每次都调）

用 LangGraph 就像"用挖掘机种花"，引入了不必要的复杂度。

---

### 适合用什么？

**直接用 LangChain 就够了，甚至更简单：**

```python
# 你的业务本质就是这个
prompt = build_prompt(chat_history, persona, style, last_message)
response = llm.stream(prompt)  # 流式输出
send_to_platform(response)
```

**推荐技术栈：**

| 层 | 技术选型 |
|---|---|
| 后端框架 | FastAPI (Python) |
| AI 调用 | LangChain 或直接用 Anthropic/OpenAI SDK |
| 流式输出 | SSE (Server-Sent Events) |
| 数据库 | PostgreSQL（用户、会话、聊天记录） |
| 前端 | React + Tailwind |

---

### 什么情况下才值得引入 LangGraph？

如果后续需求升级，比如：

```
LLM 先判断消息类型
   ↓
[咨询类] → 查知识库 → 回复
[投诉类] → 情绪分析 → 安抚 or 转人工
[购买意向] → 查商品库 → 推荐话术
[无需回复] → 跳过
```

这种有**多分支决策**的时候，再引入 LangGraph 才值得。

---

### 当前 PRD 的合理架构

```
定时任务/轮询
     ↓
RPC 获取聊天记录（模式A/B）
     ↓
组装 Prompt（人设 + 风格 + 历史 + 最新消息）
     ↓
调用 LLM（流式）
     ↓
SSE 推送到前端展示
     ↓
发送回复到目标平台
```

**结论：当前 PRD 用 FastAPI + LangChain（或直接用 SDK）实现更合适，简单、够用、易维护。** LangGraph 留到业务逻辑复杂化之后再考虑引入。



## 直接用 SDK 指的是各大模型厂商的官方 SDK

### 如果用 OpenAI 的模型

```bash
pip install openai
```

```python
from openai import OpenAI

client = OpenAI(api_key="xxx")
response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "你好"}],
    stream=True  # 流式输出
)
```

---

### 如果用 Anthropic Claude

```bash
pip install anthropic
```

```python
import anthropic

client = anthropic.Anthropic(api_key="xxx")
response = client.messages.create(
    model="claude-sonnet-4-20250514",
    messages=[{"role": "user", "content": "你好"}],
    stream=True
)
```

---

### 如果用国内模型

```bash
# 阿里 通义千问
pip install dashscope

# 百度 文心
pip install qianfan

# 智谱 GLM
pip install zhipuai

# DeepSeek（兼容 OpenAI 格式，直接用 openai 包）
pip install openai
```

---

### 和 LangChain 的区别

| | 直接用 SDK | 用 LangChain |
|---|---|---|
| **代码量** | 少 | 多一些 |
| **灵活度** | 最高 | 稍有封装限制 |
| **换模型** | 要改代码 | 改一个参数 |
| **适合场景** | 逻辑简单、模型固定 | 需要换模型、用RAG、用工具 |

**你的 PRD 场景**：流程固定、模型固定 → 直接用 SDK 就够，没必要引入 LangChain 的额外复杂度。