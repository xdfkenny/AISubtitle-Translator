import translate_agent

# Case 1: Standard with blank lines (User's example)
input_content_1 = """1
00:00:01,000 --> 00:00:04,000
Hello world.
This is a test subtitle.

2
00:00:05,000 --> 00:00:09,000
We are testing the translation agent.
It should handle multiple lines.

3
00:00:10,000 --> 00:00:15,000
And it should preserve the structure.
Good luck!"""

# Case 2: No blank lines (Potential edge case)
input_content_2 = """1
00:00:01,000 --> 00:00:04,000
Hello world.
2
00:00:05,000 --> 00:00:09,000
We are testing.
3
00:00:10,000 --> 00:00:15,000
Good luck!"""

print("--- Testing Case 1 (Standard) ---")
blocks1 = translate_agent.parse_srt_content(input_content_1)
print(f"Found {len(blocks1)} blocks.")
for b in blocks1:
    print(f"Index: {b['index']}")

print("\n--- Testing Case 2 (No blank lines) ---")
blocks2 = translate_agent.parse_srt_content(input_content_2)
print(f"Found {len(blocks2)} blocks.")
for b in blocks2:
    print(f"Index: {b['index']}")
