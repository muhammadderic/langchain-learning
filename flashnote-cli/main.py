from dotenv import load_dotenv
from langchain_groq import ChatGroq

# Load environment variables from .env before initializing the chat model
load_dotenv()


# Initialize a Groq chat model
def get_llm(mode: str = "test") -> ChatGroq:
    configs = {
        "test": {
            "model": "openai/gpt-oss-20b",
            "temperature": 0,
            "max_tokens": 150, # Gives room for thinking + short reply
            "reasoning_effort": "low",
            "timeout": 10,
            "max_retries": 1,
        },
        "summarize": {
            "model": "openai/gpt-oss-20b",
            "temperature": 0.2, # Keeps the summary factual and faithful to the source text
            "max_tokens": 300, # Leaves room for a ~150-token summary + brief reasoning tokens
            "reasoning_effort": "low", # Prevents the model from overthinking simple summarization
            "reasoning_format": "hidden", # Ensures only the clean summary is returned in response.content
            "timeout": 15.0, # Gives enough time to read 500 tokens and write the output
            "max_retries": 2, # Automatically retries on temporary network/rate-limit hiccups
        },
    }
    
    if mode not in configs:
        raise ValueError(f"Unknown mode '{mode}'. Choose from: {list(configs.keys())}")
        
    return ChatGroq(**configs[mode])


# Explicitly choose "test" or "summarize"
llm = get_llm(mode="test")

# Send a single small test prompt and print the response text
response = llm.invoke("Reply in one short sentence: confirm you are connected.")
print(response.content)
