from dotenv import load_dotenv
from langchain_groq import ChatGroq
from pathlib import Path
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

# Load environment variables from .env before initializing the chat model
load_dotenv()


MODE_INSTRUCTIONS: dict[str, str] = {
    "summary": (
        "Summarize the study notes clearly and concisely using short bullet points "
        "and bold key terms. Stay strictly faithful to the provided notes."
    ),
    "flashcards": (
        "Create study flashcards from the notes in 'Q: ... / A: ...' format. "
        "Keep answers concise and factual based only on the provided notes."
    ),
}


def load_notes(file_path: str) -> str:
    """Read raw study notes from a local text file and validate content."""
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Notes file not found: {path}")

    if not path.is_file():
        raise ValueError(f"Expected a file path, not a directory: {path}")

    content = path.read_text(encoding="utf-8").strip()
    if not content:
        raise ValueError(f"Notes file is empty: {path}")

    return content


# Initialize a Groq chat model
def get_llm(mode: str = "test") -> ChatGroq:
    """Create a ChatGroq instance configured for a specific workflow mode."""
    configs: dict[str, dict] = {
        "test": {
            "model": "openai/gpt-oss-20b",
            "temperature": 0,
            "max_tokens": 150, # Gives room for thinking + short reply
            "reasoning_effort": "low",
            "timeout": 10,
            "max_retries": 1,
        },
        "summary": {
            "model": "openai/gpt-oss-20b",
            "temperature": 0.2, # Keeps the summary factual and faithful to the source text
            "max_tokens": 300, # Leaves room for a ~150-token summary + brief reasoning tokens
            "reasoning_effort": "low", # Prevents the model from overthinking simple summarization
            "reasoning_format": "hidden", # Ensures only the clean summary is returned in response.content
            "timeout": 15.0, # Gives enough time to read 500 tokens and write the output
            "max_retries": 2, # Automatically retries on temporary network/rate-limit hiccups
        },
        "flashcards": {
            "model": "openai/gpt-oss-20b",
            "temperature": 0.2,
            "max_tokens": 450,  # Flashcards usually need a bit more room than a short summary
            "reasoning_effort": "low",
            "reasoning_format": "hidden",
            "timeout": 15.0,
            "max_retries": 2,
        },
    }
    
    normalized_mode = mode.strip().lower()
    if normalized_mode not in configs:
        raise ValueError(
            f"Unknown mode '{mode}'. Choose from: {list(configs.keys())}"
        )

    return ChatGroq(**configs[normalized_mode])


def build_study_chain(mode: str = "summary"):
    """Build an LCEL chain that turns study notes + mode into formatted text."""
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a helpful study assistant. {mode_instructions}",
            ),
            (
                "human",
                "Here are my study notes:\n\n{notes}",
            ),
        ]
    )

    llm = get_llm(mode=mode)
    parser = StrOutputParser()

    return prompt | llm | parser


def generate_study_material(notes: str, mode: str) -> str:
    """Validate the study mode and invoke the LCEL chain."""
    normalized_mode = mode.strip().lower()
    if normalized_mode not in MODE_INSTRUCTIONS:
        valid_modes = ", ".join(MODE_INSTRUCTIONS)
        raise ValueError(f"Unsupported mode '{mode}'. Choose from: {valid_modes}")

    chain = build_study_chain(mode=normalized_mode)
    return chain.invoke(
        {
            "mode_instructions": MODE_INSTRUCTIONS[normalized_mode],
            "notes": notes,
        }
    )


def main() -> None:
    notes = load_notes("notes.txt")

    print("--- SUMMARY ---")
    print(generate_study_material(notes, "summary"))

    print("\n--- FLASHCARDS ---")
    print(generate_study_material(notes, "flashcards"))


if __name__ == "__main__":
    main()