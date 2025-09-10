from langchain.memory import ConversationSummaryMemory
from langchain.chat_models.base import BaseChatModel


class SessionSummaryMemory:
    def __init__(self, llm: BaseChatModel):
        self.llm = llm
        self.summary_memories = {}
        self._fallback_buffers = {}

    def get_or_create_memory(self, session_id):
        if session_id not in self.summary_memories:
            self.summary_memories[session_id] = ConversationSummaryMemory(
                llm=self.llm,
                return_messages=False  # produce a summary string
            )
        return self.summary_memories[session_id]

    def update_from_history(self, session_id, history):
        mem = self.get_or_create_memory(session_id)
        # Try to rebuild the summary via memory; if fails, fallback to a short snippet
        try:
            try:
                mem.clear()
            except Exception:
                pass

            i = 0
            while i < len(history):
                msg = history[i]
                role = msg.get("role")
                content = msg.get("content", "")
                if role == "user":
                    ai = ""
                    if i + 1 < len(history) and history[i + 1].get("role") != "user":
                        ai = history[i + 1].get("content", "")
                    mem.save_context({"input": content}, {"output": ai})
                i += 1

            self._fallback_buffers[session_id] = None
        except Exception:
            last = history[-6:] if history else []
            lines = [f"{m.get('role','')}: {m.get('content','')}" for m in last]
            self._fallback_buffers[session_id] = " | ".join(lines)
        return mem

    def get_summary(self, session_id) -> str:
        mem = self.summary_memories.get(session_id)
        if not mem:
            return self._fallback_buffers.get(session_id) or ""
        # Prefer 'buffer' if present
        buf = getattr(mem, "buffer", None)
        if isinstance(buf, str) and buf.strip():
            return buf
        # Else try load_memory_variables
        try:
            data = mem.load_memory_variables({})
            for v in data.values():
                if isinstance(v, str) and v.strip():
                    return v
        except Exception:
            pass
        return self._fallback_buffers.get(session_id) or ""