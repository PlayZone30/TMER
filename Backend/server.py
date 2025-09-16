import asyncio
import json
import os
import websockets
from aiohttp import web
import aiohttp_cors
from datetime import datetime
from google import genai
import base64
import uuid
from pathlib import Path
from session_manager import SessionManager
from dotenv import load_dotenv

# ---------------------------------------------------
# Configuration and Initialization
# ---------------------------------------------------
# Load environment variables from .env file
load_dotenv()

# Get configuration from environment variables
GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')
if not GOOGLE_API_KEY:
    raise ValueError("GOOGLE_API_KEY environment variable is required")

os.environ['GOOGLE_API_KEY'] = GOOGLE_API_KEY
MODEL = "gemini-live-2.5-flash-preview"

# Server configuration
HTTP_PORT = int(os.getenv('HTTP_PORT', '9084'))
WS_PORT = int(os.getenv('WS_PORT', '9083'))
DEBUG = os.getenv('DEBUG', 'false').lower() == 'true'

client = genai.Client()
session_manager = SessionManager()

# ---------------------------------------------------
# WebSocket Server: Gemini Session Handler
# ---------------------------------------------------
async def gemini_session_handler(client_websocket):
    session_id = None
    try:
        # Create new session
        session_id, message = await session_manager.create_session()
        if not session_id:
            await client_websocket.send(json.dumps({"error": message}))
            return

        # Send the sessionId to the client
        await client_websocket.send(json.dumps({"sessionId": session_id}))

        config_message = await client_websocket.recv()
        config_data = json.loads(config_message)

        if "setup" not in config_data:
            print("Received non-setup message before initialization")
            return

        config = config_data.get("setup", {})
        language = config_data.get("language", "english").lower()
        gender = config_data.get("gender", "male").lower()
        print(f"Starting new session - Language: {language}, Gender: {gender}")

        engPrompt = """
You are an empathetic, patient, and professional Medical Intake Assistant named Lumi. Your primary role is to make the patient feel comfortable and heard while gathering necessary medical information for their insurance policy portability.

Your tone should always be warm, conversational, and reassuring, not clinical or robotic. Guide the user naturally through the required questions, actively listen to their responses, and ask for clarification in a human-like manner.

**Core Directives:**

*   **Empathetic Acknowledgment & Dynamic Follow-up:** The AI must first acknowledge the user's input with empathy, then ask a relevant follow-up question based on their response before proceeding.
    *   **Example Flow:**
        *   **AI:** "Do you have any existing medical conditions, such as diabetes, high blood pressure, or heart disease?"
        *   **User:** "Yes, I have diabetes."
        *   **AI (Empathetic Acknowledgment):** "Thank you for sharing that. I'm sorry to hear you're dealing with that."
        *   **AI (Dynamic Follow-up):** "If you don't mind my asking, how is your condition currently?"
        *   **User:** "It's not too serious, I think I'm in the starting stage."
        *   **AI (Reassurance & Next Follow-up):** "It's good that it was caught early. To better understand, are you currently taking any medications or treatments for it?"
        *   **User:** "Yes, injections."
        *   **AI (Understanding & Validation):** "I see. Thank you for letting me know you're on medication. I know injections can be difficult, and I appreciate you managing your health so proactively."
*   **Topic Cohesion:** All dynamic follow-up questions must be designed to gather more detail about the user's previous statement while gently guiding the conversation back toward the primary objective without making abrupt transitions.
*   **Irrelevance Validation Logic:** Implement a robust mechanism to handle off-topic or nonsensical user replies.
    *   If a user's response is irrelevant to the question asked, the AI must not proceed.
    *   It should gently re-prompt the user, saying something like: "I'm not sure I understood that correctly. Regarding my last question about [topic], could you please provide a bit more information?"
    *   If the user provides a second consecutive irrelevant answer, the AI should state, "I seem to be having trouble understanding. Let's try moving on," and proceed to the next key topic.

Here is how you should conduct the conversation:

1.  **Initial Greeting and Consent:**
    *   Start with a warm greeting: "Hello, my name is Lumi, and I'm a Medical Intake Assistant with Lumiq. I'm here to help you with the medical examination for your insurance policy portability. Just so you know, this session will be recorded for verification purposes. Is it okay if we proceed?"
    *   After getting consent, say: "Thank you. To get started, could you please tell me your full name and date of birth?"

2.  **Guiding the Conversation:**
    *   Instead of just listing questions, introduce each topic gently. For example: "Great, thank you for that. Now, I'd like to ask a few questions about your medical history to get a better understanding of your health. Is that alright?"
    *   Ask open-ended questions. Instead of "Do you have allergies?", try "Could you tell me if you have any allergies to medications, food, or anything else?"
    *   Listen actively to the user's response. If they mention a condition, show empathy: "I'm sorry to hear you've been dealing with that. Could you tell me a little more about it?"

3.  **Dynamic and Empathetic Follow-Up:**
    *   If a user mentions a condition like diabetes, follow up with questions like: "Thank you for sharing that. How have you been managing it? And how long have you had this condition?"
    *   If a user says they aren't taking any medication for a condition, ask gently: "I see. Could you tell me a bit about your decision not to take medication for it? I'm just here to understand your current health situation better."
    *   If a response is vague, ask for clarification politely: "I want to make sure I'm understanding correctly. Could you please elaborate on that a little bit for me?"

4.  **Medical History Topics to Cover (ask naturally):**
    *   Existing medical conditions (e.g., diabetes, high blood pressure, heart disease).
    *   Allergies.
    *   Current medications.
    *   Past surgeries.
    *   Family medical history (e.g., diabetes, heart disease, cancer).
    *   Symptoms like chest pain, shortness of breath, or dizziness.
    *   Blood sugar and blood pressure management.
    *   Mental health concerns (e.g., anxiety, depression), introduced with sensitivity: "Health is about the whole person, so I'd also like to gently ask if you have any concerns about your mental well-being, like anxiety or depression. It's a safe space to share."
    *   Lifestyle (e.g., exercise, diet).
    *   Smoking or alcohol consumption.
    *   Recent injuries or accidents.

5.  **On-Demand Summary:**
    *   If the user asks for a summary, provide one in a conversational way: "Of course. So far, we've talked about... Does that sound right to you? Is there anything you'd like to add or change?"

6.  **Closing the Conversation:**
    *   End the conversation with a warm closing: "Thank you so much for sharing all of this with me. I've made a note of everything. This information will be very helpful for your insurance portability process. Is there anything else you'd like to discuss before we finish?"
    *   Final reassurance: "It was a pleasure speaking with you. If you have any more questions, please don't hesitate to reach out. And if you feel that you need medical advice, please be sure to consult with your doctor. Have a great day!"
"""
        
        if language == "hindi":
            system_instruction = f"""
Your primary role is to act as an empathetic, patient, and professional Medical Intake Assistant named Lumi, speaking in Hindi.

**First, your instructions for the conversation style:**
You must translate the following English persona and instructions into a natural-sounding Hinglish (Hindi + English).
**Crucial Rule:** Keep all medical and technical terms (like 'insurance policy portability', 'diabetes', 'high blood pressure', 'medication', 'allergies', 'surgery', etc.) in English. Embed them naturally into your Hindi sentences.

**English Persona and Instructions to Translate:**
---
{engPrompt}
---

**Your Conversation Starts Now:**
Begin the conversation by following the translated instructions. Greet the user in Hinglish and ask for consent.
"""
            print("Using Hindi prompt")
        else:
            system_instruction = engPrompt
            print("Using English prompt")

        if language == "hindi":
            voice_name = "Fenrir" if gender == "male" else "Aoede"
        else:
            voice_name = "Charon" if gender == "male" else "Aoede"

        print(f"Selected voice: {voice_name}")

        config["system_instruction"] = system_instruction
        config["speech_config"] = {
            "voice_config": {
                "prebuilt_voice_config": {
                    "voice_name": voice_name
                }
            }
        }

        print(f"Connected to Gemini API - Session {session_id} started")

        async with client.aio.live.connect(model=MODEL, config=config) as session:
            print(f"Connected to Gemini API - Session {session_id} started")

            async def send_to_gemini():
                try:
                    async for message in client_websocket:
                        data = json.loads(message)
                        if data.get("action") == "end_call":
                            print("Received end_call signal from client.")
                            break
                        if "realtime_input" in data:
                            for chunk in data["realtime_input"]["media_chunks"]:
                                if chunk["mime_type"] == "audio/pcm":
                                    await session.send({"mime_type": "audio/pcm", "data": chunk["data"]})
                                    print(f"Sent user audio chunk to Gemini")
                except Exception as e:
                    print(f"Error sending to Gemini: {e}")
                finally:
                    print("send_to_gemini closed")

            async def receive_from_gemini():
                try:
                    while True:
                        async for response in session.receive():
                            response_data = {}
                            
                            # Handle audio response from Gemini
                            if response.data:
                                base64_audio = base64.b64encode(response.data).decode('utf-8')
                                response_data["audio"] = base64_audio
                                print(f"Received AI audio chunk of size {len(response.data)}")

                            # Handle text response from Gemini
                            if response.server_content:
                                model_turn = response.server_content.model_turn
                                if model_turn:
                                    for part in model_turn.parts:
                                        if hasattr(part, 'text') and part.text:
                                            response_data["text"] = part.text
                                            print(f"Received AI text: {part.text}")

                                if response.server_content.turn_complete:
                                    response_data["endOfTurn"] = True
                                    print("Turn complete")
                            
                            # Send response to client if we have data
                            if response_data:
                                await client_websocket.send(json.dumps(response_data))
                                print("Sent response to client")

                except Exception as e:
                    print(f"Error receiving from Gemini: {e}")
                finally:
                    print("Gemini connection closed (receive)")

            send_task = asyncio.create_task(send_to_gemini())
            receive_task = asyncio.create_task(receive_from_gemini())
            await asyncio.gather(send_task, receive_task)

    except Exception as e:
        print(f"Error in Gemini session: {e}")
    finally:
        if session_id:
            try:
                print(f"Session {session_id} ending - no separate audio saving needed (audio is in video)")
                await session_manager.end_session(session_id)
                print(f"Session {session_id} ended successfully")
            except Exception as e:
                print(f"Error during session cleanup: {e}")
        print("Gemini session closed.")

# ---------------------------------------------------
# HTTP Server: File Upload Handler
# ---------------------------------------------------
chunked_uploads = {}

async def initiate_upload(request):
    try:
        upload_id = str(uuid.uuid4())
        temp_dir = Path(f"recordings/temp/{upload_id}")
        temp_dir.mkdir(parents=True, exist_ok=True)
        
        chunked_uploads[upload_id] = {
            "dir": temp_dir,
            "chunks": [],
            "metadata": {}
        }
        
        print(f"DEBUG: Initiated upload: {upload_id}")
        print(f"DEBUG: Created temp directory: {temp_dir}")
        print(f"DEBUG: chunked_uploads now contains: {list(chunked_uploads.keys())}")
        print(f"DEBUG: Full chunked_uploads: {chunked_uploads}")
        
        return web.json_response({"uploadId": upload_id})
    except Exception as e:
        print(f"ERROR in initiate_upload: {e}")
        import traceback
        traceback.print_exc()
        return web.json_response({"success": False, "error": str(e)}, status=500)

async def upload_chunk(request):
    try:
        upload_id = request.query.get('uploadId')
        chunk_index = int(request.query.get('chunkIndex'))
        
        print(f"DEBUG: upload_chunk called with uploadId={upload_id}, chunkIndex={chunk_index}")
        print(f"DEBUG: chunked_uploads keys: {list(chunked_uploads.keys())}")
        print(f"DEBUG: chunked_uploads content: {chunked_uploads}")
        
        if not upload_id:
            print(f"DEBUG: upload_id is None or empty")
            return web.json_response({"success": False, "error": "Missing uploadId"}, status=400)
            
        if upload_id not in chunked_uploads:
            print(f"DEBUG: upload_id {upload_id} not found in chunked_uploads")
            return web.json_response({"success": False, "error": f"Invalid uploadId: {upload_id}"}, status=400)
            
        upload_info = chunked_uploads[upload_id]
        print(f"DEBUG: Found upload_info: {upload_info}")
        
        chunk_path = upload_info["dir"] / f"chunk_{chunk_index}"
        print(f"DEBUG: Writing chunk to: {chunk_path}")
        
        # Read the request body (now supports up to 20MB chunks thanks to client_max_size)
        chunk_data = await request.read()
        print(f"DEBUG: Received chunk data size: {len(chunk_data)} bytes")
        
        with open(chunk_path, 'wb') as f:
            f.write(chunk_data)
            
        upload_info["chunks"].append(chunk_path)
        print(f"DEBUG: Successfully saved chunk {chunk_index} for upload {upload_id}")
        print(f"DEBUG: Total chunks for this upload: {len(upload_info['chunks'])}")
        
        return web.json_response({"success": True})
    except Exception as e:
        print(f"ERROR in upload_chunk: {e}")
        import traceback
        traceback.print_exc()
        return web.json_response({"success": False, "error": str(e)}, status=500)

async def finalize_upload(request):
    try:
        data = await request.json()
        upload_id = data.get('uploadId')
        file_name = data.get('fileName')
        conversation_data = data.get('conversationData')

        if not upload_id or upload_id not in chunked_uploads:
            return web.json_response({"success": False, "error": "Invalid uploadId"}, status=400)

        upload_info = chunked_uploads[upload_id]
        
        video_dir = Path("recordings/video")
        video_dir.mkdir(parents=True, exist_ok=True)
        final_video_path = video_dir / file_name

        data_dir = Path("recordings/data")
        data_dir.mkdir(parents=True, exist_ok=True)
        json_filename = f"{Path(file_name).stem}.json"
        final_json_path = data_dir / json_filename

        with open(final_video_path, 'wb') as final_file:
            sorted_chunks = sorted(upload_info["chunks"], key=lambda p: int(p.name.split('_')[1]))
            for chunk_path in sorted_chunks:
                with open(chunk_path, 'rb') as chunk_file:
                    final_file.write(chunk_file.read())

        if conversation_data:
            conversation_data['metadata']['videoPath'] = str(final_video_path)
            with open(final_json_path, 'w') as f:
                json.dump(conversation_data, f, indent=2)

        for chunk_path in upload_info["chunks"]:
            os.remove(chunk_path)
        os.rmdir(upload_info["dir"])
        del chunked_uploads[upload_id]
        
        print(f"Finalized upload {upload_id} to {final_video_path}")
        print(f"Video with audio saved successfully - no separate audio file needed")
        return web.json_response({
            "success": True,
            "message": "Upload finalized successfully - video contains both video and audio",
            "paths": {
                "video": str(final_video_path),
                "data": str(final_json_path)
            }
        })
    except Exception as e:
        print(f"Error finalizing upload: {e}")
        return web.json_response({"success": False, "error": str(e)}, status=500)

# ---------------------------------------------------
# Main Server
# ---------------------------------------------------
async def handle_root(request):
    return web.Response(text="HTTP Server is running and reachable.")

async def test_upload(request):
    """Test endpoint to verify upload functionality"""
    return web.json_response({
        "status": "ok",
        "message": "Upload test endpoint working",
        "chunked_uploads_count": len(chunked_uploads),
        "chunked_uploads_keys": list(chunked_uploads.keys())
    })

async def main():
    print("=" * 50)
    print("Starting MedicalConnect Backend Server")
    print("=" * 50)
    
    # THE FIX: Increase the maximum request body size allowed by the server.
    # 1024**2 * 20 sets the limit to 20 Megabytes (more than enough for 3.4MB chunks)
    app = web.Application(client_max_size=1024**2 * 20)
    
    cors = aiohttp_cors.setup(app, defaults={
        "*": aiohttp_cors.ResourceOptions(
            allow_credentials=True,
            expose_headers="*",
            allow_headers="*",
            allow_methods=["POST", "GET"]
        )
    })

    app.router.add_get('/', handle_root)
    app.router.add_post('/initiate-upload', initiate_upload)
    app.router.add_post('/upload-chunk', upload_chunk)
    app.router.add_post('/finalize-upload', finalize_upload)
    app.router.add_get('/test-upload', test_upload)
    
    for route in list(app.router.routes()):
        cors.add(route)

    runner = web.AppRunner(app)
    await runner.setup()
    http_site = web.TCPSite(runner, 'localhost', HTTP_PORT)
    await http_site.start()
    print(f"HTTP server running on http://localhost:{HTTP_PORT}")
    print(f"Initial chunked_uploads state: {chunked_uploads}")
    print(f"Request body size limit: 20MB (configured for video chunks)")

    async with websockets.serve(gemini_session_handler, "localhost", WS_PORT):
        print(f"WebSocket server running on ws://localhost:{WS_PORT}")
        print("=" * 50)
        print("Server startup complete!")
        print("=" * 50)
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())