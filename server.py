from flask import Flask, request, Response, stream_with_context
from flask_cors import CORS
import translate_agent
import json

app = Flask(__name__)
CORS(app)

@app.route('/translate', methods=['POST'])
def translate():
    content = request.json.get('content')
    if not content:
        return "No content provided", 400

    def generate():
        # Run translation with is_file=False
        for message in translate_agent.run_translation(content, is_file=False):
            # SSE format: data: <json_encoded_message>\n\n
            # We use JSON encoding to safely handle newlines and special chars
            yield f"data: {json.dumps(message)}\n\n"

    return Response(stream_with_context(generate()), mimetype='text/event-stream')

if __name__ == '__main__':
    app.run(debug=True, port=5000)
