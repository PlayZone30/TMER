import wave
import datetime
import numpy as np
import json
import os
from pathlib import Path
import pytz
import librosa
import soundfile as sf

class MediaHandler:
    def __init__(self, session_id):
        self.session_id = session_id
        self.base_path = Path("recordings/audio")
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        # Separate storage for user and AI audio with different sample rates
        self.user_audio_chunks = []      # 16kHz PCM
        self.ai_audio_chunks = []        # 24kHz PCM
        self.conversation_data = {
            "session_id": session_id,
            "timestamp": datetime.datetime.now().isoformat(),
            "questions": {},
            "audio_path": None,
            "video_path": None
        }

    def add_user_audio_chunk(self, chunk):
        """Add a user audio chunk (16kHz PCM)."""
        self.user_audio_chunks.append(chunk)

    def add_ai_audio_chunk(self, chunk):
        """Add an AI audio chunk (24kHz PCM)."""
        self.ai_audio_chunks.append(chunk)

    def add_audio_chunk(self, chunk):
        """Legacy method - now calls add_user_audio_chunk for backward compatibility."""
        self.add_user_audio_chunk(chunk)

    def add_qa_pair(self, question, answer):
        """Add a Q&A pair to the conversation data."""
        self.conversation_data["questions"][question] = {
            "response": answer,
            "timestamp": datetime.datetime.now().isoformat()
        }

    def save_session(self):
        """Save all session data including audio and conversation data."""
        ist = pytz.timezone('Asia/Kolkata')
        timestamp = datetime.datetime.now(ist).strftime("%Y-%m-%d_%H-%M-%S")
        
        # Save audio
        audio_filename = f"conversation_{timestamp}.wav"
        audio_path = self.base_path / audio_filename
        self._save_combined_audio(audio_path)
        self.conversation_data["audio_path"] = str(audio_path)

        # Save conversation data
        json_filename = f"conversation_{timestamp}.json"
        json_path = self.base_path.parent / "data"
        json_path.mkdir(exist_ok=True)
        json_filepath = json_path / json_filename
        with open(json_filepath, 'w') as f:
            json.dump(self.conversation_data, f, indent=2)

        return str(audio_path)

    def _save_combined_audio(self, filepath):
        """Save the combined user and AI audio as a WAV file at 24kHz."""
        if not self.user_audio_chunks and not self.ai_audio_chunks:
            return

        try:
            # Process user audio (16kHz)
            user_audio_data = None
            if self.user_audio_chunks:
                user_audio_data = np.frombuffer(b''.join(self.user_audio_chunks), dtype=np.int16)
                # Resample user audio from 16kHz to 24kHz
                user_audio_24k = librosa.resample(
                    user_audio_data.astype(np.float32) / 32768.0,  # Convert to float32
                    orig_sr=16000,
                    target_sr=24000
                )
                user_audio_24k = (user_audio_24k * 32768).astype(np.int16)

            # Process AI audio (24kHz)
            ai_audio_data = None
            if self.ai_audio_chunks:
                ai_audio_data = np.frombuffer(b''.join(self.ai_audio_chunks), dtype=np.int16)

            # Combine audio streams
            if user_audio_data is not None and ai_audio_data is not None:
                # Interleave user and AI audio for conversation flow
                # This is a simple approach - in production you might want more sophisticated mixing
                combined_audio = np.concatenate([user_audio_24k, ai_audio_data])
            elif user_audio_data is not None:
                combined_audio = user_audio_24k
            elif ai_audio_data is not None:
                combined_audio = ai_audio_data
            else:
                return

            # Save as 24kHz WAV file
            with wave.open(str(filepath), 'wb') as wav_file:
                wav_file.setnchannels(1)        # Mono
                wav_file.setsampwidth(2)        # 16-bit
                wav_file.setframerate(24000)    # 24 kHz
                wav_file.writeframes(combined_audio.tobytes())

            print(f"Saved combined audio: {len(self.user_audio_chunks)} user chunks, {len(self.ai_audio_chunks)} AI chunks")
            
        except Exception as e:
            print(f"Error saving combined audio: {e}")
            # Fallback to old method if librosa is not available
            self._save_audio_fallback(filepath)

    def _save_audio_fallback(self, filepath):
        """Fallback method to save audio without resampling."""
        try:
            if self.user_audio_chunks:
                audio_data = np.frombuffer(b''.join(self.user_audio_chunks), dtype=np.int16)
                with wave.open(str(filepath), 'wb') as wav_file:
                    wav_file.setnchannels(1)
                    wav_file.setsampwidth(2)
                    wav_file.setframerate(16000)
                    wav_file.writeframes(audio_data.tobytes())
                print(f"Saved user audio only (fallback): {len(self.user_audio_chunks)} chunks")
        except Exception as e:
            print(f"Error in fallback audio save: {e}")

    def _save_audio(self, filepath):
        """Legacy method - now calls _save_combined_audio."""
        self._save_combined_audio(filepath)