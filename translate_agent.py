import sys
import re
import time
import math
from playwright.sync_api import sync_playwright

# Configuration
GOOGLE_TRANSLATE_URL = "https://translate.google.com/?hl=es&sl=auto&tl=es&op=translate"
MAX_CHARS = 4500

def parse_srt_content(content):
    """Parses SRT content string into blocks using a robust state machine."""
    # Normalize newlines
    content = content.replace('\r\n', '\n').replace('\r', '\n')
    lines = content.split('\n')
    
    blocks = []
    current_block_lines = []
    
    for i, line in enumerate(lines):
        line = line.strip()
        
        # Check if this line is a timestamp line (contains -->)
        # If so, the PREVIOUS line was likely the index.
        # This means a new block started at the previous line.
        if '-->' in line:
            # If we have accumulated lines, we need to split them.
            # The 'index' line (previous line) belongs to the NEW block.
            # Everything before that belongs to the OLD block.
            
            if len(current_block_lines) > 1:
                # The last line in current_block_lines is the index for the new block.
                # The lines before it are the text of the previous block.
                
                # Extract the previous block content
                prev_block_content = current_block_lines[:-1]
                
                # If there is actual content, save it as a block
                if prev_block_content:
                    blocks.append("\n".join(prev_block_content))
                
                # Start new block with the index line (which was the last line)
                current_block_lines = [current_block_lines[-1]]
            
            # If current_block_lines has 0 or 1 line, it's just the start of the first block or a continuation
            # We don't need to do anything special, just append the timestamp line below.
            
        current_block_lines.append(line)
        
    # Append the last block
    if current_block_lines:
        blocks.append("\n".join(current_block_lines))
        
    # Now parse the raw blocks into structured data
    parsed_blocks = []
    for block in blocks:
        lines = block.split('\n')
        # Filter out empty lines at start/end
        lines = [l for l in lines if l.strip()]
        
        if len(lines) >= 2:
            # Try to identify Index and Timestamp
            index = None
            timestamp = None
            text_start = 0
            
            # Standard case: Line 0 is Index, Line 1 is Timestamp
            if lines[0].isdigit() and '-->' in lines[1]:
                index = lines[0]
                timestamp = lines[1]
                text_start = 2
            # Missing index case: Line 0 is Timestamp
            elif '-->' in lines[0]:
                index = str(len(parsed_blocks) + 1)
                timestamp = lines[0]
                text_start = 1
            # Weird case: Line 0 is Index, Line 1 is Text (Missing timestamp? Invalid block)
            else:
                # Skip invalid block
                continue
                
            text = "\n".join(lines[text_start:])
            parsed_blocks.append({
                "index": index,
                "timestamp": timestamp,
                "text": text,
                "original_block": block
            })
            
    return parsed_blocks

def parse_srt(file_path):
    """Parses SRT file into blocks."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except UnicodeDecodeError:
        with open(file_path, 'r', encoding='latin-1') as f:
            content = f.read()
    return parse_srt_content(content)

def create_batches(blocks):
    """Groups blocks into batches <= MAX_CHARS with ID tags."""
    batches = []
    current_batch = ""
    # Store the count of IDs in each batch to verify later
    # But we return list of strings. We can re-count later.
    
    for i, block in enumerate(blocks):
        # Create tagged text: [[ID=i]]\nText
        tagged_text = f"[[ID={i}]]\n{block['text']}\n"
        
        if len(current_batch) + len(tagged_text) > MAX_CHARS:
            batches.append(current_batch)
            current_batch = tagged_text
        else:
            current_batch += tagged_text
            
    if current_batch:
        batches.append(current_batch)
        
    return batches

def translate_text(page, text):
    """Scrapes Google Translate for a given text."""
    # Selector for the input text area.
    input_selector = 'textarea'
    
    try:
        page.wait_for_selector(input_selector, timeout=10000)
        page.fill(input_selector, "")
        page.fill(input_selector, text)
    except Exception as e:
        return None
    
    # Wait for translation
    output_selector = "span[lang='es']" # Target language is ES
    
    try:
        page.wait_for_selector(output_selector, timeout=5000)
        # Get all text from the output selector(s)
        elements = page.query_selector_all(output_selector)
        translated_text = "".join([el.inner_text() for el in elements])
        return translated_text
    except:
        return None

def reconstruct_srt(original_blocks, translated_map):
    """Reconstructs the SRT file."""
    output_content = ""
    for i, block in enumerate(original_blocks):
        translated_text = translated_map.get(i, block['text']) # Fallback to original if missing
        output_content += f"{block['index']}\n{block['timestamp']}\n{translated_text}\n\n"
    return output_content

def run_translation(input_content, is_file=True):
    """
    Generator that yields progress updates and finally the translated SRT.
    Yields strings: "[Console] ..." or "[RESULT] <final_srt_content>"
    """
    if is_file:
        yield f"[Console] Reading file: {input_content}"
        blocks = parse_srt(input_content)
    else:
        yield "[Console] Reading content..."
        blocks = parse_srt_content(input_content)
        
    batches = create_batches(blocks)
    
    total_batches = len(batches)
    yield f"[Console] Total de bloques: {total_batches}"
    yield "[Console] Iniciando traducción..."
    
    translated_map = {}
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(GOOGLE_TRANSLATE_URL)
        
        # Accept cookies if present
        try:
            page.click('button[aria-label="Accept all"]', timeout=2000)
        except:
            pass

        for i, batch in enumerate(batches):
            fallbacks = 0
            success = False
            translated_batch = ""
            
            # Count expected IDs in this batch
            expected_ids = re.findall(r'\[\[ID=(\d+)\]\]', batch)
            expected_count = len(expected_ids)
            
            while not success:
                translated_batch = translate_text(page, batch)
                
                if translated_batch:
                    # Verify we got all IDs back
                    found_ids = re.findall(r'\[\[ID=(\d+)\]\]', translated_batch)
                    found_count = len(found_ids)
                    
                    # We need strict equality or at least close enough?
                    # User said "repeat many times necessary until finish all blocks"
                    # So we should be strict.
                    if found_count == expected_count:
                        success = True
                    else:
                        fallbacks += 1
                        # yield f"[Console] Warning: Batch {i+1} incomplete ({found_count}/{expected_count} IDs). Retrying..."
                        time.sleep(1)
                else:
                    fallbacks += 1
                    time.sleep(1)
            
            # Parse the translated batch to extract IDs and Text
            normalized_batch = re.sub(r'\[\[\s*ID\s*=\s*(\d+)\s*\]\]', r'[[ID=\1]]', translated_batch)
            parts = re.split(r'\[\[ID=(\d+)\]\]', normalized_batch)
            
            for j in range(1, len(parts), 2):
                block_id = int(parts[j])
                text_content = parts[j+1].strip()
                translated_map[block_id] = text_content

            percentage = ((i + 1) / total_batches) * 100
            yield f"[Console] Bloque {i+1}/{total_batches} completado ({percentage:.2f}%)."
            yield f"[Console] Fallbacks usados en este bloque: {fallbacks}"
            
        browser.close()

    yield "[Console] Traducción finalizada al 100%."
    yield "[Console] Reconstruyendo archivo .srt..."
    
    final_srt = reconstruct_srt(blocks, translated_map)
    yield "[Console] Proceso completo ✔️"
    
    # Yield the final result with a special prefix or as the last item
    # We'll use a separator or just yield it. 
    # For the generator, let's yield a special marker.
    yield f"[RESULT]{final_srt}"

def main():
    if len(sys.argv) < 2:
        print("Usage: python translate_agent.py <input_srt_file>")
        sys.exit(1)

    input_file = sys.argv[1]
    
    # Consume generator for CLI usage
    for message in run_translation(input_file, is_file=True):
        if message.startswith("[RESULT]"):
            final_srt = message[8:]
            output_file = input_file.replace('.srt', '_translated.srt')
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(final_srt)
        else:
            print(message)

if __name__ == "__main__":
    main()
