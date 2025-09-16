import uuid
import datetime
import pytz

class SessionManager:
    def __init__(self):
        self.sessions = {}
    
    async def create_session(self):
        """Create a new session and return session ID."""
        try:
            session_id = str(uuid.uuid4())
            self.sessions[session_id] = {
                "created_at": datetime.datetime.now(pytz.UTC),
                "status": "active"
            }
            print(f"Created new session: {session_id}")
            return session_id, "Session created successfully"
        except Exception as e:
            print(f"Error creating session: {e}")
            return None, f"Failed to create session: {str(e)}"
    
    async def get_session(self, session_id):
        """Get session information by ID."""
        return self.sessions.get(session_id)
    
    async def end_session(self, session_id):
        """End a session and clean up resources."""
        try:
            if session_id in self.sessions:
                self.sessions[session_id]["status"] = "ended"
                self.sessions[session_id]["ended_at"] = datetime.datetime.now(pytz.UTC)
                print(f"Session {session_id} ended successfully")
            else:
                print(f"Session {session_id} not found")
        except Exception as e:
            print(f"Error ending session {session_id}: {e}")
    
    def get_active_sessions(self):
        """Get all active sessions."""
        return {sid: data for sid, data in self.sessions.items() if data.get("status") == "active"}