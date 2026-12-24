import anthropic

client = anthropic.Anthropic()

def ask(messages):
    response = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=1024,
        messages=messages,
    )
    print("stop_reason:", response.stop_reason)
    for block in response.content:
        if block.type == "text":
            print(block.text)
    return response
first = ask([{"role": "user", "content": "What is the capital of France?"}])
ask([{"role": "user", "content": "What is its population?"}])

ask([
    {"role": "user", "content": "What is the capital of France?"},
    {"role": "assistant", "content": first.content},
    {"role": "user", "content": "What is its population?"},
])