"""AI 主动语音工具插件。

通过 @filter.llm_tool 注册 send_voice 工具，让大模型根据用户指令或语境
主动调用 AstrBot 已配置的 TTS 提供商合成并发送语音消息。
"""

import re

import astrbot.api.message_components as Comp
from astrbot import logger
from astrbot.api.event import AstrMessageEvent, MessageChain, filter
from astrbot.api.star import Context, Star
from astrbot.core.config.astrbot_config import AstrBotConfig


class VoiceToolPlugin(Star):
    """为大模型提供主动发送语音的能力。"""

    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)
        self.conf = config

    def _clean_text(self, text: str) -> str:
        """清理空白并按配置截断过长文本。"""
        cleaned = re.sub(r"\s+", " ", (text or "")).strip()
        try:
            max_len = int(self.conf.get("max_text_length") or 200)
        except (TypeError, ValueError):
            max_len = 200
        if max_len > 0 and len(cleaned) > max_len:
            cleaned = cleaned[:max_len]
        return cleaned

    async def _resolve_tts_provider(self, event: AstrMessageEvent):
        """按插件配置或当前会话解析可用的 TTS 提供商。"""
        target_id = str(self.conf.get("tts_provider_id") or "").strip()
        all_providers = self.context.get_all_tts_providers() or []

        if target_id:
            for prov in all_providers:
                meta = prov.meta() if callable(getattr(prov, "meta", None)) else None
                if getattr(meta, "id", "") == target_id:
                    return prov

        prov = await self.context.get_using_tts_provider_async(
            umo=event.unified_msg_origin
        )
        if prov is not None:
            return prov

        return all_providers[0] if all_providers else None

    async def _synthesize_and_send(
        self, event: AstrMessageEvent, text: str
    ) -> tuple[bool, str]:
        """合成语音并发送到当前会话。"""
        cleaned = self._clean_text(text)
        if not cleaned:
            return False, "语音内容为空，未发送。"

        tts_provider = await self._resolve_tts_provider(event)
        if tts_provider is None:
            return False, "未找到可用的 TTS 提供商，请先在 AstrBot 后台配置语音合成模型。"

        try:
            audio_path = await tts_provider.get_audio(cleaned)
            if not audio_path:
                return False, "TTS 未返回有效音频文件路径。"
            chain = MessageChain([Comp.Record(file=audio_path, url=audio_path, text=cleaned)])
            await event.send(chain)
            return True, f"已成功发送语音（{len(cleaned)}字）。"
        except Exception as exc:
            logger.exception("[voice_tool] TTS 合成或发送失败")
            return False, f"语音发送失败：{exc}"

    @filter.llm_tool(name="send_voice")
    async def send_voice(self, event: AstrMessageEvent, text: str) -> str:
        """将指定文字合成为语音消息并立即发送给当前会话。

        适用场景：
        - 用户明确要求用语音回复、朗读、念一段话、发语音条或说话时。
        - 仅传入需要说出口的纯文本（不要包含 Markdown 标记、括号动作或颜文字）。
        - 调用成功后语音已经发出，不需要在随后的文本回复中把同一句话完整重复一遍。

        Args:
            text(string): 要合成为语音并发送的纯文本内容。
        """
        if self.conf.get("only_admin", False) and not event.is_admin():
            return "当前插件已开启仅管理员可用，你没有权限触发语音。"

        ok, msg = await self._synthesize_and_send(event, text)
        return msg

    @filter.command("voice_test")
    async def voice_test(self, event: AstrMessageEvent, text: str = ""):
        """测试当前 TTS 语音发送：/voice_test [文本]"""
        sample = text.strip() or "你好呀，语音工具测试成功。"
        ok, msg = await self._synthesize_and_send(event, sample)
        if not ok:
            yield event.plain_result(msg)
