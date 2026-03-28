import os
import re
import uuid
from urllib.parse import urlparse, parse_qs
from flask import Flask, render_template, request, jsonify
from youtube_transcript_api import YouTubeTranscriptApi
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
# Secret key for session/security
app.secret_key = os.environ.get("FLASK_SECRET_KEY", os.urandom(24))

gemini_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=gemini_key)

# In-memory store for chat sessions. Keys: session_id, Values: chat_object
chat_sessions = {}

def extract_video_id(link):
    parsed_url = urlparse(link)
    if "youtu.be" in parsed_url.netloc:
        return parsed_url.path.lstrip("/")
    elif "youtube.com" in parsed_url.netloc:
        qs = parse_qs(parsed_url.query)
        if "v" in qs:
            return qs["v"][0]
        else:
            match = re.search(r"v?=([a-zA-Z0-9_-]{11})", link)
            return match.group(1) if match else ""
    else:
        match = re.search(r"[a-zA-Z0-9_-]{11}", link)
        return match.group(0) if match else link

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/summarize", methods=["POST"])
def summarize():
    data = request.json
    link = data.get("url")
    if not link:
        return jsonify({"error": "No URL provided"}), 400
    
    video_id = extract_video_id(link)
    if not video_id:
        return jsonify({"error": "Could not extract Video ID from the link."}), 400

    try:
        ytt_api = YouTubeTranscriptApi()
        fetched_transcript = ytt_api.fetch(video_id)
    except Exception as e:
        return jsonify({"error": f"Failed to fetch transcript. The video might not have English captions or is invalid. Error: {str(e)}"}), 400

    transcript = ""
    for chunk in fetched_transcript:
        transcript+= "["+str(chunk.start)+"]"+" "+chunk.text+"\n"
    
    chat_config = types.GenerateContentConfig(
        system_instruction="Your role is to be a Youtube Video Summarizer. The user will give you the transcript of a Youtube Video, along with timestamps, and you need to provide a VERY detailed summary of the topics in the video. You also need to timestamp by topics in your response (timestamps in the transcript are not by topic, but by phrase. You will have to go through the transcript to find where one topic starts and ends)",
        temperature=0.1
    )
    
    try:
        # Note: Using the model specified in the original CLI script
        chat = client.chats.create(
            model="gemini-3-flash-preview", 
            config=chat_config
        )
        
        initial_prompt = f"Transcript: {transcript}\n\nPlease summarize this per instructions."
        response = chat.send_message(initial_prompt)
        
        session_id = str(uuid.uuid4())
        chat_sessions[session_id] = chat
        
        return jsonify({
            "summary": response.text,
            "session_id": session_id
        })
    except Exception as e:
        return jsonify({"error": f"Failed to generate summary from Gemini: {str(e)}"}), 500

@app.route("/api/chat", methods=["POST"])
def chat_endpoint():
    data = request.json
    session_id = data.get("session_id")
    message = data.get("message")
    
    if not session_id or session_id not in chat_sessions:
        return jsonify({"error": "Invalid or expired session. Please summarize a new video."}), 400
    
    if not message:
        return jsonify({"error": "No message provided."}), 400
        
    chat_obj = chat_sessions[session_id]
    
    try:
        response = chat_obj.send_message(message)
        return jsonify({"response": response.text})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True, port=5000)
