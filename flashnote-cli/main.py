from dotenv import load_dotenv
from langchain_groq import ChatGroq

# Load environment variables from .env before initializing the chat model
load_dotenv()


# Initialize a Groq chat model (reads GROQ_API_KEY from the environment)
llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0,
    max_tokens=150, # Gives room for thinking + short reply
    reasoning_effort="low",
    timeout=10,
    max_retries=1,
)


# Send a single small test prompt and print the response text
response = llm.invoke("Reply in one short sentence: confirm you are connected.")
print(response.content)
