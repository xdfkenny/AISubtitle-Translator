import translate_agent

input_content = "1\n00:00:01,000 --> 00:00:04,000\nHello world from the web.\n\n2\n00:00:05,000 --> 00:00:09,000\nThis is a test of the web interface."

print(f"Input content:\n{input_content!r}")

blocks = translate_agent.parse_srt_content(input_content)
print(f"Found {len(blocks)} blocks.")

for i, block in enumerate(blocks):
    print(f"Block {i}:")
    print(block)
    print("-" * 20)

if len(blocks) == 2:
    print("SUCCESS: Found 2 blocks.")
else:
    print("FAILURE: Did not find 2 blocks.")
