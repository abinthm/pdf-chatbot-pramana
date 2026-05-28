class GeminiAnswerGenerator:
    def __init__(self, api_key: str | None, default_model: str, fallback_model: str) -> None:
        import google.generativeai as genai

        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is required for answer generation.")
        genai.configure(api_key=api_key)
        self.genai = genai
        self.default_model = default_model
        self.fallback_model = fallback_model

    def answer(self, question: str, context: str, model_name: str | None = None) -> str:
        import google.api_core.exceptions

        model_name = model_name or self.default_model
        prompt = (
            "You are a precise document question-answering assistant. "
            "Answer using only the provided PDF context. If the context is insufficient, say so. "
            "When source labels like [S1] are present, cite the relevant labels in the answer.\n\n"
            f"Context:\n{context}\n\nQuestion: {question}\nAnswer:"
        )
        try:
            response = self.genai.GenerativeModel(model_name).generate_content(prompt)
            return response.text.strip()
        except google.api_core.exceptions.ResourceExhausted:
            if model_name == self.fallback_model:
                return "Sorry, the AI service is currently rate-limited. Please try again later."
            response = self.genai.GenerativeModel(self.fallback_model).generate_content(prompt)
            return response.text.strip() + "\n\n(Note: Fallback model used due to quota limits.)"

    def answer_stream(self, question: str, context: str, model_name: str | None = None):
        import google.api_core.exceptions

        model_name = model_name or self.default_model
        prompt = (
            "You are a precise document question-answering assistant. "
            "Answer using only the provided PDF context. If the context is insufficient, say so. "
            "When source labels like [S1] are present, cite the relevant labels in the answer.\n\n"
            f"Context:\n{context}\n\nQuestion: {question}\nAnswer:"
        )
        try:
            response = self.genai.GenerativeModel(model_name).generate_content(prompt, stream=True)
            for chunk in response:
                if chunk.text:
                    yield chunk.text
        except google.api_core.exceptions.ResourceExhausted:
            if model_name == self.fallback_model:
                yield "Sorry, the AI service is currently rate-limited. Please try again later."
                return
            response = self.genai.GenerativeModel(self.fallback_model).generate_content(prompt, stream=True)
            for chunk in response:
                if chunk.text:
                    yield chunk.text
