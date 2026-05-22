class AIRouterService:
    def choose_model(self, offline: bool = True) -> str:
        if offline:
            return "ollama/llama3"
        return "openai/gpt-4o-mini"


ai_router_service = AIRouterService()
