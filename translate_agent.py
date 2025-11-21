import sys
import re
import time
import math
from playwright.sync_api import sync_playwright
import requests

# Configuration
MAX_CHARS_GOOGLE = 4500
MAX_CHARS_AI = 4500

# GLM-4.6 Configuration
GLM_API_KEY = "c4593f01000140faaacf815b5a22af8f.nEUl0amlK9ohZp1W"
GLM_API_URL = "https://open.bigmodel.cn/api/coding/paas/v4"
GLM_MODEL_NAME = "GLM-4.6"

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
        if '-->' in line and current_block_lines:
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

def create_batches(blocks, max_chars):
    """Groups blocks into batches <= max_chars with ID tags."""
    batches = []
    current_batch = ""
    
    for i, block in enumerate(blocks):
        # Create tagged text: [[ID=i]]\nText
        tagged_text = f"[[ID={i}]]\n{block['text']}\n"
        
        if len(current_batch) + len(tagged_text) > max_chars:
            batches.append(current_batch)
            current_batch = tagged_text + "\n"
        else:
            current_batch += tagged_text + "\n"
            
    if current_batch:
        batches.append(current_batch)
        
    return batches

def translate_text(page, text, target_language='es'):
    """Scrapes Google Translate for a given text."""
    # Selector for the input text area.
    input_selector = 'textarea'
    
    try:
        page.wait_for_selector(input_selector, timeout=10000)
        page.fill(input_selector, "")
        page.fill(input_selector, text)
    except Exception as e:
        print(f"[DEBUG] Google Input Error: {e}")
        return None
    
    # Wait for translation
    # Use the robust selector for the output container
    output_selector = "span[jsname='W297wb']"
    
    try:
        page.wait_for_selector(output_selector, timeout=5000)
        # Get all text from the output selector(s)
        elements = page.query_selector_all(output_selector)
        translated_text = "".join([el.inner_text() for el in elements])
        return translated_text
    except Exception as e:
        print(f"[DEBUG] Google Output Error: {e}")
        return None

def translate_text_glm(text, target_language):
    """Translates text using GLM-4.6 API."""
    
    headers = {
        "Authorization": f"Bearer {GLM_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": GLM_MODEL_NAME,
        "messages": [
            {
                "role": "system",
                "content": f"You are a subtitle translation model. Output only the translation. Preserve ALL [[ID=X]]. Translate into '{target_language}'. No explanations."
            },
            {
                "role": "user",
                "content": text
            }
        ],
        "safe_mode": 0
    }
    
    # Retry logic – up to 3 attempts with exponential backoff
    max_retries = 3
    for attempt in range(1, max_retries + 1):
        try:
            # Increased timeout to 120 seconds
            response = requests.post(GLM_API_URL + "/chat/completions", headers=headers, json=payload, timeout=120)
            if response.status_code == 200:
                data = response.json()
                return data['choices'][0]['message']['content']
            else:
                print(f"[DEBUG] GLM API Error {response.status_code}: {response.text}")
        except Exception as e:
            print(f"[DEBUG] GLM Request Exception (attempt {attempt}): {e}")
        
        # Backoff before next attempt
        if attempt < max_retries:
            backoff = 2 ** attempt
            time.sleep(backoff)
            
    # All attempts failed
    return None

def reconstruct_srt(original_blocks, translated_map):
    """Reconstructs the SRT file."""
    output_content = ""
    for i, block in enumerate(original_blocks):
        translated_text = translated_map.get(i, block['text']) # Fallback to original if missing
        translated_text = translated_text.strip()
        output_content += f"{block['index']}\n{block['timestamp']}\n{translated_text}\n\n"
    return output_content

def run_translation(input_content, target_language='es', is_file=True, mode='google'):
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
        
    yield f"[Console] Modo seleccionado: {mode.upper()}"
    yield f"[Console] Idioma de destino: {target_language}"

    if mode == 'ai':
        max_chars = MAX_CHARS_AI
    else:
        max_chars = MAX_CHARS_GOOGLE

    batches = create_batches(blocks, max_chars)
    
    total_batches = len(batches)
    yield f"[Console] Total de bloques: {total_batches}"
    yield "[Console] Iniciando traducción..."
    
    translated_map = {}
    
    if mode == 'google':
        with sync_playwright() as p:
            # Add args for security and user agent
            browser = p.chromium.launch(headless=True, args=["--disable-web-security"])
            context = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
            page = context.new_page()
            
            # Construct URL dynamically
            url = f"https://translate.google.com/?hl=es&sl=auto&tl={target_language}&op=translate"
            page.goto(url)
            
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
                    translated_batch = translate_text(page, batch, target_language)
                    
                    if translated_batch:
                        # Verify we got all IDs back
                        found_ids = re.findall(r'\[\[ID=(\d+)\]\]', translated_batch)
                        found_count = len(found_ids)
                        
                        if found_count == expected_count:
                            success = True
                        else:
                            fallbacks += 1
                            time.sleep(1)
                    else:
                        fallbacks += 1
                        time.sleep(1)
                
                # Parse the translated batch to extract IDs and Text
                normalized_batch = re.sub(r'\[\[\s*ID\s*=\s*(\d+)\s*\]\]', r'[[ID=\1]]', translated_batch)
                parts = re.split(r'\[\[ID=(\d+)\]\]', normalized_batch)
                
                for j in range(1, len(parts), 2):
                    block_id = int(parts[j])
                    text_content = parts[j+1].lstrip("\n") # Clean leading newlines
                    translated_map[block_id] = text_content

                percentage = ((i + 1) / total_batches) * 100
                yield f"[Console] Bloque {i+1}/{total_batches} completado ({percentage:.2f}%)."
                yield f"[Console] Fallbacks usados en este bloque: {fallbacks}"
                
            browser.close()

    elif mode == 'ai':
        for i, batch in enumerate(batches):
            fallbacks = 0
            success = False
            translated_batch = ""
            
            # Count expected IDs in this batch
            expected_ids = re.findall(r'\[\[ID=(\d+)\]\]', batch)
            expected_count = len(expected_ids)
            
            while not success:
                translated_batch = translate_text_glm(batch, target_language)
                
                if translated_batch:
                    # Verify we got all IDs back
                    found_ids = re.findall(r'\[\[ID=(\d+)\]\]', translated_batch)
                    
                    # Check if IDs match exactly (sorted) to avoid hallucinations or missing IDs
                    if sorted(found_ids) == sorted(expected_ids):
                        success = True
                    else:
                        fallbacks += 1
                        time.sleep(1)
                else:
                    fallbacks += 1
                    time.sleep(1)
            
            # Parse the translated batch to extract IDs and Text
            normalized_batch = re.sub(r'\[\[\s*ID\s*=\s*(\d+)\s*\]\]', r'[[ID=\1]]', translated_batch)
            parts = re.split(r'\[\[ID=(\d+)\]\]', normalized_batch)
            
            for j in range(1, len(parts), 2):
                block_id = int(parts[j])
                text_content = parts[j+1].lstrip("\n") # Clean leading newlines
                translated_map[block_id] = text_content

            percentage = ((i + 1) / total_batches) * 100
            yield f"[Console] Bloque {i+1}/{total_batches} completado ({percentage:.2f}%)."
            yield f"[Console] Fallbacks usados en este bloque: {fallbacks}"

    yield "[Console] Traducción finalizada al 100%."
    yield "[Console] Reconstruyendo archivo .srt..."
    
    final_srt = reconstruct_srt(blocks, translated_map)
    yield "[Console] Proceso completo ✔️"
    
    yield f"[RESULT]{final_srt}"

def main():
    if len(sys.argv) < 2:
        print("Usage: python translate_agent.py <input_srt_file> [target_language] [mode]")
        sys.exit(1)

    input_file = sys.argv[1]
    target_language = sys.argv[2] if len(sys.argv) > 2 else 'es'
    mode = sys.argv[3] if len(sys.argv) > 3 else 'google'
    
    # Consume generator for CLI usage
    for message in run_translation(input_file, target_language=target_language, is_file=True, mode=mode):
        if message.startswith("[RESULT]"):
            final_srt = message[8:]
            output_file = input_file.replace('.srt', f'_{target_language}_{mode}.srt')
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(final_srt)
        else:
            print(message)

if __name__ == "__main__":
    main()
