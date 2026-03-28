from youtube_transcript_api import YouTubeTranscriptApi
from google import genai
from google.genai import types
import os 
from dotenv import load_dotenv
load_dotenv()

gemini_key = os.getenv("GEMINI_API_KEY")

link = input("Please input full link to the Youtube Video you would like to summarize: ")
video_id = link[-11:]
print(video_id)


ytt_api = YouTubeTranscriptApi()
fetched_transcript = ytt_api.fetch(video_id)
#print(fetched_transcript[:5])
transcript = ""
for chunk in fetched_transcript:
    transcript+= "["+str(chunk.start)+"]"+" "+chunk.text+"\n"
print (transcript)


print("     ")


client = genai.Client(api_key = gemini_key)

chat_config = types.GenerateContentConfig(
    system_instruction="Your role is to be a Youtube Video Summarizer. The user will give you the transcript of a Youtube Video, along with timestamps, and you need to provide a VERY detailed summary of the topics in the video. You also need to timestamp by topics in your response (timestamps in the transcript are not by topic, but by phrase. You will have to go through the transcript to find where one topic starts and ends",
    temperature=0.1
)

chat = client.chats.create(
    model="gemini-3-flash-preview",
    config=chat_config
)

print("--- YouTube Summarizer CLI ---")
print("--- Generating Initial Summary ---")
initial_prompt = f"Transcript: {transcript}\n\nPlease summarize this per instructions."
response = chat.send_message(initial_prompt)
print(f"\nSummary:\n{response.text}\n")
print("You can now ask questions that you have. Type 'exit' or 'q' if you would like to quit.\n")

# 4. Interactive Loop
while True:
    # Get user input from terminal
    user_input = input("You: ")
    
    # Exit condition
    if user_input.lower() in ["exit", "quit", "q"]:
        print("Closing session...")
        break

    try:
        # Send message to Gemini; history is managed automatically by 'chat'
        response = chat.send_message(user_input)
        print(f"\nGemini: {response.text}\n")
    except Exception as e:
        print(f"An error occurred: {e}")

"""

response = client.models.generate_content(
    model="gemini-3-flash-preview",
    config=types.GenerateContentConfig(
        system_instruction="Your role is to be a Youtube Video Summarizer. The user will give you the transcript of a Youtube Video, along with timestamps, and you need to provide a VERY detailed summary of the topics in the video. You also need to timestamp by topics in your response (timestamps in the transcript are not by topic, but by phrase. You will have to go through the transcript to find where one topic starts and ends)",
        temperature=0.1
    ),
    contents = [transcript, "This is the Youtube video transcript that the user inputted through a link, create a detailed summary of this given instructions"]
)

"""


