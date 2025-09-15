from langchain_groq import ChatGroq
from config import GROQ_MODEL_NAME, get_groq_api_key


def main() -> None:
    api_key = get_groq_api_key()

    # Initialize the LangChain chat wrapper around Groq's free-tier model
    llm = ChatGroq(
        model=GROQ_MODEL_NAME,
        api_key=api_key,
        temperature=0,
        max_tokens=150, # Gives room for thinking + short reply
        reasoning_effort="low",
        timeout=10,
        max_retries=1,
    )

    response = llm.invoke("Reply with a single short sentence confirming you are ready.")
    print("Model response:", response.content)


if __name__ == "__main__":
    main()