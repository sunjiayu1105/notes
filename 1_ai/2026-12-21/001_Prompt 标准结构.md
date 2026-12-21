# 001_Prompt 标准结构

## 1 组成结构

Prompt 通常由以下结构组成：

- **Role（角色）**：指定 AI 的身份和职责，帮助明确回答视角。
- **Context（上下文）**：提供背景信息，解决 AI 缺乏业务语境的问题。
- **Instruction（指令）**：告诉 AI 做什么，解决 AI 不知道任务目标的问题。
- **Examples（示例）**：提供参考案例，帮助保持输出稳定。
- **Constraints（约束）**：限制回答范围和行为，减少无关或不符合要求的内容。
- **Output Format（输出格式）**：规范输出结构，便于程序解析。

## 2 典型示例

```text
你是一名资深 Java 架构师（Role）

下面是一段高并发订单系统代码（Context）

请从线程安全、锁优化、JVM 性能角度分析代码问题（Instruction）

请参考以下分析格式：
问题：
原因：
优化建议（Examples）

如果不确定请明确说明，不要编造内容（Constraints）

请使用 Markdown 输出（Output Format）
```

