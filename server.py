from flask import Flask, request, Response, stream_with_context
from flask_cors import CORS
import translate_agent
import json
import logging

app = Flask(__name__)
CORS(app)

# Configure basic logging
logging.basicConfig(level=logging.INFO)

@app.route('/health', methods=['GET'])
def health():
    return "OK", 200

@app.route('/translate', methods=['POST'])
def translate():
    try:
        data = request.get_json(force=True)
        content = data.get('content')
        target_language = data.get('target_language', 'es')
        mode = data.get('mode', 'google')
        if not content:
            return "No content provided", 400
        def generate():
            for message in translate_agent.run_translation(content, target_language=target_language, is_file=False, mode=mode):
                yield f"data: {json.dumps(message)}\n\n"
        return Response(stream_with_context(generate()), mimetype='text/event-stream')
    except Exception as e:
        logging.exception("Error in /translate endpoint")
        return f"Internal server error: {e}", 500

# Simple test endpoint to verify AI connectivity
@app.route('/test_ai', methods=['POST'])
def test_ai():
    try:
        data = request.get_json(force=True)
        sample_text = data.get('sample', 'Hello world')
        target_language = data.get('target_language', 'es')
        # Use AI mode directly
        generator = translate_agent.run_translation(sample_text, target_language=target_language, is_file=False, mode='ai')
        # Collect final result
        result = None
        for msg in generator:
            if msg.startswith('[RESULT]'):
                result = msg[8:]
                break
        if result is None:
            return "AI did not return a result", 500
        return json.dumps({"translated": result}), 200
    except Exception as e:
        logging.exception("Error in /test_ai endpoint")
        return f"Internal server error: {e}", 500

if __name__ == '__main__':
    # Run on all interfaces for container compatibility
    app.run(host='0.0.0.0', debug=True, port=5000)
