import anthropic
from agent.loop import run_agent

result = run_agent(anthropic.Anthropic(), "claude-haiku-5-5",
                   "What does this project do? Look at the files first.",
                   "/Users/soumy/Desktop/Projects/Shell/mysh")
print(result.final_text)
print(result.stop, result.steps, result.usage)