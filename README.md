# astrbot_plugin_voice_tool (AI 主动语音工具)

为 [AstrBot](https://github.com/AstrBotDevs/AstrBot) 注册 `send_voice` LLM Tool（Function Calling），让大模型真正理解用户意图（例如“用语音说”、“念给我听”、“发条语音”），**主动决定何时调用 TTS 发送语音消息**，而不是只能被动依赖全局随机概率。

## 功能特性

- **语义驱动的语音发送 (`send_voice`)**：通过 `@filter.llm_tool()` 注册工具，LLM 可根据上下文与用户指令主动合成为语音条并发送。
- **自动适配已配置 TTS**：优先使用当前会话生效的 TTS 提供商（如 `edge_tts`、CosyVoice、Seed Audio 等），也可在插件设置中指定 `tts_provider_id`。
- **内置测试指令**：支持 `/voice_test <文本>` 快速验证当前 TTS 合成与平台语音发送是否通畅。
- **安全与权限控制**：支持单次最大字数上限（`max_text_length`）与仅管理员触发开关（`only_admin`）。

## 使用方法

1. 在 AstrBot 后台 **模型提供商** 中至少配置一个 `text_to_speech` 提供商（例如 Edge TTS）。
2. 如果你希望**完全由 AI 自己决定何时发语音**，建议在 **配置文件 → 语音设置** 中将全局 `trigger_probability` 设为 `0`（或保留较低概率作为兜底）。
3. 安装并启用本插件后，在 QQ / 聊天窗口直接对机器人说：
   - “用语音跟我打个招呼”
   - “把刚才的话念一遍给我听”
   - “/voice_test 你好呀”

## 配置项

| 字段 | 默认值 | 说明 |
| :--- | :--- | :--- |
| `max_text_length` | `200` | 单条语音最大字数上限，避免超长文本导致 TTS 超时 |
| `tts_provider_id` | `""` | 指定 TTS 提供商 ID；留空则自动使用当前生效的 TTS 提供商 |
| `only_admin` | `false` | 是否仅允许 AstrBot 管理员触发 `send_voice` |
