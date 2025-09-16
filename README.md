# MedicalConnect - AI-Powered Medical Consultation Platform

A comprehensive medical consultation platform that combines real-time video conferencing with AI-powered medical assistance using Google's Gemini Live API. The platform enables seamless medical consultations with integrated AI support for medical intake, conversation recording, and session management.

## 🏗️ Architecture Overview

MedicalConnect is built with a modern full-stack architecture:

- **Frontend**: React + TypeScript + Vite with modern UI components
- **Backend**: Python with aiohttp for async HTTP server and WebSocket handling
- **AI Integration**: Google Gemini Live API for real-time voice interactions
- **Media Processing**: Advanced audio/video recording and processing capabilities
- **Session Management**: Comprehensive session tracking and data persistence

## 🚀 Key Features

### Core Functionality
- **Real-time Video Conferencing**: High-quality video calls with participant management
- **AI Medical Assistant**: Intelligent medical intake assistant powered by Gemini Live API
- **Multi-language Support**: English and Hindi language support with appropriate voice selection
- **Session Recording**: Complete video and audio recording of consultations
- **Conversation Tracking**: Detailed conversation logging with Q&A pairs
- **Responsive Design**: Mobile-first design with adaptive UI components

### AI Capabilities
- **Voice Activity Detection**: Automatic speech detection and response
- **Natural Language Processing**: Context-aware medical conversation handling
- **Empathetic Responses**: Human-like medical assistant with emotional intelligence
- **Dynamic Follow-up Questions**: Intelligent conversation flow management
- **Medical History Collection**: Structured data gathering for insurance portability

### Technical Features
- **Chunked File Upload**: Efficient handling of large video files
- **Audio Mixing**: Real-time mixing of user and AI audio streams
- **Session Management**: Persistent session tracking and data storage
- **CORS Support**: Cross-origin resource sharing for web integration
- **Error Handling**: Comprehensive error management and user feedback

## 📁 Project Structure

```
medicalconnect_TIMER/
├── Backend/                    # Python backend server
│   ├── server.py              # Main server with WebSocket and HTTP handlers
│   ├── session_manager.py     # Session lifecycle management
│   ├── media_handler.py       # Audio/video processing utilities
│   ├── requirements.txt       # Python dependencies
│   └── recordings/            # Session recordings storage
│       ├── audio/             # Audio files
│       ├── video/             # Video files
│       ├── data/              # Conversation JSON data
│       └── temp/              # Temporary upload chunks
├── src/                       # React frontend
│   ├── components/            # Reusable UI components
│   │   ├── ui/               # Base UI components (shadcn/ui)
│   │   ├── MedicalChatBot.tsx # AI chat interface
│   │   ├── VideoFeed.tsx     # Video display component
│   │   └── ...
│   ├── hooks/                # Custom React hooks
│   │   ├── use-audio-websocket.ts # WebSocket audio handling
│   │   ├── use-session-recording.ts # Recording management
│   │   └── ...
│   ├── pages/                # Application pages
│   │   ├── Index.tsx         # Landing page
│   │   ├── Room.tsx          # Video consultation room
│   │   └── ...
│   ├── services/             # API services
│   ├── utils/                # Utility functions
│   └── ...
├── public/                    # Static assets
├── package.json              # Frontend dependencies
└── README.md                 # This file
```

## 🛠️ Technology Stack

### Frontend
- **React 18** with TypeScript
- **Vite** for build tooling and development server
- **Tailwind CSS** for styling
- **shadcn/ui** for UI components
- **Framer Motion** for animations
- **React Router** for navigation
- **TanStack Query** for data fetching

### Backend
- **Python 3.8+** with asyncio
- **aiohttp** for HTTP server and WebSocket handling
- **aiohttp-cors** for CORS support
- **Google Gemini API** for AI integration
- **librosa** and **soundfile** for audio processing
- **numpy** for numerical operations

### AI & Media
- **Google Gemini Live API** for real-time AI conversations
- **WebRTC** for media capture
- **MediaRecorder API** for recording
- **AudioContext** for audio processing
- **WebSocket** for real-time communication

## 🚀 Getting Started

### Prerequisites
- Node.js 18+ and npm/yarn
- Python 3.8+
- Google API key for Gemini Live API

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/PlayZone30/TMER.git
   cd TIMER
   ```

2. **Install frontend dependencies**
   ```bash
   npm install
   ```

3. **Install backend dependencies**
   ```bash
   cd Backend
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   - Copy `.env.example` to `.env`: `cp .env.example .env`
   - Update the Google API key in `.env` file
   - Ensure the API key has access to Gemini Live API

### Running the Application

1. **Start the backend server**
   ```bash
   cd Backend
   python server.py
   ```
   The backend will run on:
   - HTTP server: `http://localhost:9084`
   - WebSocket server: `ws://localhost:9083`

2. **Start the frontend development server**
   ```bash
npm run dev
   ```
   The frontend will be available at `http://localhost:8080`

3. **Access the application**
   - Open your browser and navigate to `http://localhost:8080`
   - Create a new room and start a medical consultation

## 🔧 Configuration

### Backend Configuration
- **API Key**: Set `GOOGLE_API_KEY` in `.env` file
- **Model**: Currently using `gemini-live-2.5-flash-preview`
- **Ports**: HTTP (9084), WebSocket (9083) - configurable via `.env`
- **CORS**: Configured for localhost development
- **Environment Variables**: All configuration now managed via `.env` file

### Frontend Configuration
- **API Endpoints**: Configured in `src/utils/api.ts`
- **WebSocket URL**: Set in `src/hooks/use-audio-websocket.ts`
- **Build**: Vite configuration in `vite.config.ts`

## 📱 Usage Guide

### Starting a Consultation
1. Navigate to the home page
2. Click "Create Room" to generate a unique room ID
3. Select your preferred language (English/Hindi) and gender
4. Grant camera and microphone permissions
5. Click "Create Room" to start the session

### During the Consultation
- **Microphone**: Click the mic button to start/stop speaking with the AI
- **Camera**: Toggle video on/off using the camera button
- **Chat**: Use the sidebar to access the medical chat interface
- **Recording**: Sessions are automatically recorded and saved

### AI Assistant Features
- **Medical Intake**: The AI will guide you through medical history questions
- **Empathetic Responses**: Natural, human-like conversation flow
- **Follow-up Questions**: Intelligent follow-up based on your responses
- **Multi-language**: Supports both English and Hindi conversations

## 🔒 Security & Privacy

- **Local Storage**: All recordings are stored locally on the server
- **Session Management**: Secure session handling with UUID-based identification
- **CORS Protection**: Properly configured cross-origin policies
- **Data Encryption**: Media streams are processed securely

## 📊 Data Storage

### Recording Structure
- **Video Files**: Stored in `Backend/recordings/video/` as WebM files
- **Audio Files**: Processed and stored in `Backend/recordings/audio/` as WAV files
- **Conversation Data**: JSON files in `Backend/recordings/data/` containing:
  - Q&A pairs with timestamps
  - Session metadata (language, gender, duration)
  - File paths for associated media

### Session Data Format
```json
{
  "questions": [
    {
      "userInput": "I have a headache",
      "systemResponse": "I understand you're experiencing headaches...",
      "timestamp": "2024-01-15T10:30:00Z"
    }
  ],
  "metadata": {
    "startTime": "2024-01-15T10:00:00Z",
    "endTime": "2024-01-15T10:30:00Z",
    "language": "english",
    "gender": "male",
    "videoPath": "/path/to/video.webm"
  }
}
```

## 🧪 Testing

### Backend Testing
```bash
cd Backend
python test_backend.py
```

### Frontend Testing
```bash
npm run lint
npm run build
```

## 🚀 Deployment

### Production Build
1. **Build the frontend**
   ```bash
   npm run build
   ```

2. **Configure production settings**
   - Update API endpoints for production
   - Configure proper CORS settings
   - Set up SSL certificates for HTTPS

3. **Deploy backend**
   - Use a production WSGI server (e.g., Gunicorn)
   - Configure reverse proxy (e.g., Nginx)
   - Set up proper file storage for recordings

### Environment Variables
Create a `.env` file in the project root with the following variables:

```env
# Google Gemini API Configuration
GOOGLE_API_KEY=your_google_api_key_here

# Server Configuration
HTTP_PORT=9084
WS_PORT=9083

# Development Settings
DEBUG=true
```

**Required Variables:**
- `GOOGLE_API_KEY`: Your Gemini API key (required)
- `HTTP_PORT`: HTTP server port (default: 9084)
- `WS_PORT`: WebSocket server port (default: 9083)
- `DEBUG`: Enable debug mode (default: false)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
- Create an issue in the repository
- Check the API documentation in `API_Documentation.md`
- Review the code comments for implementation details

## 🔮 Future Enhancements

- **Database Integration**: Persistent storage for session data
- **User Authentication**: Secure user management system
- **Advanced AI Features**: More sophisticated medical analysis
- **Mobile App**: Native mobile applications
- **Integration APIs**: Healthcare system integrations
- **Analytics Dashboard**: Session analytics and reporting

---

**Note**: This application is designed for medical consultation purposes and should be used in compliance with healthcare regulations and privacy laws. The AI assistant provides general medical information and should not replace professional medical advice.