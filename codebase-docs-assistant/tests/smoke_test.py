from src.config import get_settings
from src.generation.llm import build_chat_model


def test_llm_smoke() -> None:
    settings = get_settings()
    llm = build_chat_model(settings)
    response = llm.invoke("Reply with 'OK' and your model name in one short sentence.")

    print("Model:", settings.groq_model)
    print("Available input token budget:", settings.available_input_tokens)
    print("Response:", response.content)

    assert settings.available_input_tokens > 0
    assert response.content and "OK" in response.content


if __name__ == "__main__":
    test_llm_smoke()
