TARGET DECK: notes::1_ai::notes
Q: 006_Function Calling 是怎么工作的？模型和业务系统各负责哪一步？
A: 
# 006_Function Calling 是怎么工作的？模型和业务系统各负责哪一步？

## 1 面试口述版

Function Calling 可以理解为“模型提出工具调用请求，业务应用决定是否执行”。

应用先把用户问题和可用工具说明发给模型。工具说明包括工具名称、用途和参数格式。模型根据问题判断是否需要工具。如果需要，模型返回工具名和参数，这只是调用请求，模型不会直接执行应用里的业务方法。

应用收到请求后，先检查工具名、参数、权限和业务状态，再决定是否执行。工具结果可以直接展示时，应用直接返回。需要模型组织成自然语言时，应用把工具调用信息和结果放回对话，再请求模型生成答复。

所以，模型负责理解问题、选择工具和生成参数。业务应用负责提供工具、校验请求、控制权限、执行方法和处理结果。

## 2 一次调用的流程

### 2.1 发送工具说明

应用把用户问题和允许使用的工具一起发给模型。工具说明告诉模型工具叫什么、什么时候使用以及需要哪些参数。

### 2.2 返回调用请求

模型可能返回普通文本，也可能返回一个或多个工具调用请求。应用通过 `message.tool_calls` 判断当前响应是否请求调用工具。`tool_calls` 只表示当前响应中的调用，不包括后续轮次的调用。

### 2.3 检查并执行

应用逐个检查工具名、参数、权限和业务状态。检查通过后调用本地方法，检查不通过时拒绝执行或返回失败结果。模型的请求不能绕过应用的权限和业务规则。

### 2.4 处理工具结果

结果适合直接展示时，应用直接返回给用户。需要模型组织语言时，应用保留工具调用消息，追加工具结果，再请求模型。

### 2.5 生成最终答复

模型收到工具结果后，结合原问题生成自然语言答复。应用再决定是否把答复返回给用户。

## 3 多工具调用

### 3.1 提供多个工具

`tools` 是数组，所以一次请求可以提供多个工具，模型会从列表中选择。

### 3.2 返回多个调用

如果模型判断需要多个工具，当前响应中的 `tool_calls` 可以包含多个调用对象。每个对象都有自己的工具名、参数和 `id`。应用需要逐个检查、执行，并为每个调用准备对应的结果。

### 3.3 回传多个结果

应用通常先完成本轮允许执行的工具调用，再把对应的多条 `role: tool` 消息一起追加到对话中，最后统一请求模型。工具是否可以并行执行，要看它们之间是否存在依赖关系。模型收到本轮结果后，可能返回普通文本，也可能在下一次响应中提出新的 `tool_calls`。

## 4 职责边界和调用控制

### 4.1 模型负责什么

- 理解用户问题和上下文。
- 判断是否需要工具。
- 从工具列表中选择工具。
- 按参数格式生成参数。
- 根据工具结果组织答复。

模型只是生成请求，不直接拥有应用的数据库、缓存或业务权限。

### 4.2 业务应用负责什么

- 告诉模型有哪些工具可以使用。
- 限制模型可以选择的工具。
- 检查工具名、参数、权限和业务状态。
- 执行本地方法并处理异常。
- 关联正确的 `tool_call_id` 并处理工具结果。
- 决定直接返回工具结果，还是让模型继续生成答复。

### 4.3 `tool_choice` 的作用和发送时机

`tool_choice` 是应用请求模型时发送的参数，通常和 `messages`、`tools` 放在同一个请求对象中。它可以在首次请求或后续请求中设置，只能约束模型的工具选择，不能代替应用校验。

- `auto`：由模型判断是否调用。
- `none`：禁止调用工具。
- `required`：要求调用工具。
- 指定函数：要求调用指定工具。

具体支持哪些值，以接入平台的接口文档为准。

## 5 关键报文示例

### 5.1 应用发送工具定义

```json
{
  "model": "gpt-6.3-astra",
  "messages": [
    {
      "role": "user",
      "content": "北京今天的天气怎么样？"
    }
  ],
  "tools": [
    {
      "type": "function",
      "function": {
        "name": "get_weather",
        "description": "查询指定城市的当前天气",
        "parameters": {
          "type": "object",
          "properties": {
            "city": {
              "type": "string",
              "description": "要查询的城市名称"
            }
          },
          "required": ["city"],
          "additionalProperties": false
        }
      }
    }
  ]
}
```

关键参数：

- `model`：使用的模型，具体名称由接入平台决定。
- `messages`：对话消息，每条消息都有角色和内容。
- `tools`：应用允许模型使用的工具列表。
- `function.name`：工具名称，应用根据它找到对应的方法。
- `function.description`：工具用途说明。
- `parameters`：参数格式说明，使用 JSON Schema 描述参数结构。
- `properties`：参数名称、类型和说明。
- `required`：必须提供的参数。
- `additionalProperties`：设置为 `false` 时，不接受未声明的字段。应用仍要再次校验。

### 5.2 模型返回工具调用

```json
{
  "choices": [
    {
      "message": {
        "content": null,
        "tool_calls": [
          {
            "id": "call_123",
            "type": "function",
            "function": {
              "name": "get_weather",
              "arguments": "{\"city\":\"北京\"}"
            }
          }
        ]
      },
      "finish_reason": "tool_calls"
    }
  ]
}
```

应用要先解析 `function.arguments`，再检查参数，不能把模型生成的内容直接当成可信输入。

### 5.3 应用回传工具结果

如果应用希望模型继续生成答复，保留 `assistant.tool_calls` 消息，再追加 `role` 为 `tool` 的消息。`tool_call_id` 要和调用 ID 一致，`content` 用字符串保存结果。

```json
{
  "model": "gpt-6.3-astra",
  "messages": [
    {
      "role": "user",
      "content": "北京今天的天气怎么样？"
    },
    {
      "role": "assistant",
      "content": null,
      "tool_calls": [
        {
          "id": "call_123",
          "type": "function",
          "function": {
            "name": "get_weather",
            "arguments": "{\"city\":\"北京\"}"
          }
        }
      ]
    },
    {
      "role": "tool",
      "tool_call_id": "call_123",
      "content": "{\"city\":\"北京\",\"temperature\":26,\"condition\":\"晴\"}"
    }
  ]
}
```

结果已经适合展示时，可以跳过再次请求模型，直接返回给用户。

### 5.4 `tool_choice` 请求示例

```json
{
  "tool_choice": "auto"
}
```

```json
{
  "tool_choice": "none"
}
```

```json
{
  "tool_choice": "required"
}
```

```json
{
  "tool_choice": {
    "type": "function",
    "function": {
      "name": "get_weather"
    }
  }
}
```

## 6 Java 21 和 OkHttpClient 示例

### 6.1 示例说明

下面示例使用 OpenAI 兼容的 Chat Completions 接口。中转站需要支持 `POST /v1/chat/completions` 和工具调用格式。API key 通过环境变量 `OPENAI_API_KEY` 读取，不要把真实 key 写进源代码或提交到仓库。完整 Java 21 和 OkHttpClient 示例见 [FunctionCallingDemo.java](https://github.com/sunjiayu1105/ai-learning/blob/main/src/main/java/com/example/ailearning/FunctionCallingDemo.java)。

示例中的工具参数格式说明和 `executeTool` 方法由应用提供。模型只返回工具名和参数，应用仍要限制工具范围，并检查参数类型、取值范围和权限。

<!--ID: 1798101478032-->
