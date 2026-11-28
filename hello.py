from dotenv import load_dotenv
import anthropic

load_dotenv()                      # reads .env and loads your API key
client = anthropic.Anthropic()     # creates the connection; finds the key automatically

response = client.messages.create(
    model="claude-haiku-5-5",      # cheapest, fastest model
    max_tokens=200,                # max length of the reply
    messages=[
        {"role": "user", "content": "In one sentence: what does a bank complaint team do?"}
    ],
)

print(response.content[0].text)