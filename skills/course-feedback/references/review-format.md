# 评估 JSON

```json
{
  "submission_id": "从原始记录复制",
  "payload_sha256": "从原始记录复制完整 hash",
  "decision": "clarify",
  "evidence": [
    {
      "question_id": "q1",
      "verdict": "partial",
      "quote": "原答案里实际存在的一段话",
      "rationale": "结合原题解释正确部分、缺口和为什么需要澄清"
    }
  ],
  "next_action": "问一个能区分当前两种理解的问题"
}
```

每道题必须有一条 evidence；无题目的反馈可用空列表，但 next_action 仍需具体。

- correct：对该题的回答正确，不自动推断整个能力已掌握。
- partial：部分正确但缺关键步骤或理由。
- incorrect：存在可明确解释的错误。
- unverified：答案不足以检验能力。

工具只验证引用、hash、题目 ID 和结构，不替代事实校验。未核实来源的手动导入不得被描述为已验证作者。修改已记录评估应保留原文件，说明更正来源，不静默覆盖。
