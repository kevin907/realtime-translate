# Real-time Norwegian to English Speech Translator

A complete solution for real-time Norwegian to English speech translation using WebSocket streaming, OpenAI Whisper for speech recognition, and Google Translate for translation.

## Features

- **Real-time streaming**: Continuous microphone capture with WebSocket communication
- **High-quality transcription**: Uses OpenAI Whisper for accurate Norwegian speech recognition
- **Fast translation**: Google Translate API for instant Norwegian to English translation
- **Audio visualization**: Real-time frequency visualizer
- **Configurable chunking**: Adjustable audio chunk duration (2-5 seconds)
- **Auto-scroll**: Automatic scrolling of transcripts
- **Responsive UI**: Works on desktop and mobile browsers
- **Docker support**: Easy containerized deployment

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Frontend (Browser)                       │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────────────┐  │
│  │ Microphone  │───▶│ Audio API   │───▶│ WebSocket Client    │  │
│  │ (MediaAPI)  │    │ (16kHz PCM) │    │ (Binary Streaming)  │  │
│  └─────────────┘    └─────────────┘    └──────────┬──────────┘  │
│                                                    │             │
│  ┌─────────────────────────────────────────────────┴───────────┐│
│  │                    UI Components                             ││
│  │  ┌──────────────┐  ┌──────────────┐  ┌───────────────────┐  ││
│  │  │ Visualizer   │  │ Norwegian    │  │ English           │  ││
│  │  │ (Canvas)     │  │ Transcript   │  │ Translation       │  ││
│  │  └──────────────┘  └──────────────┘  └───────────────────┘  ││
│  └─────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
                                │
                                │ WebSocket (ws://host:8000/ws/translate)
                                │ Binary: PCM audio chunks
                                │ JSON: Control messages
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Backend (FastAPI)                           │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐                                            │
│  │ WebSocket       │                                            │
│  │ Handler         │                                            │
│  └────────┬────────┘                                            │
│           │                                                      │
│           ▼                                                      │
│  ┌─────────────────┐    ┌─────────────────┐                     │
│  │ Audio Buffer    │───▶│ Whisper STT     │                     │
│  │ (3s chunks)     │    │ (Norwegian)     │                     │
│  └─────────────────┘    └────────┬────────┘                     │
│                                  │                               │
│                                  ▼                               │
│                         ┌─────────────────┐                     │
│                         │ Google Translate│                     │
│                         │ (NO → EN)       │                     │
│                         └────────┬────────┘                     │
│                                  │                               │
│                                  ▼                               │
│                         ┌─────────────────┐                     │
│                         │ JSON Response   │                     │
│                         │ (transcription  │                     │
│                         │  + translation) │                     │
│                         └─────────────────┘                     │
└─────────────────────────────────────────────────────────────────┘
```

## Quick Start

### Using Docker (Recommended)

```bash
# Clone or copy the project files
cd realtime-translate

# Start with Docker Compose
docker-compose up -d

# Open browser
open http://localhost:8000
```

### Manual Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

# Install dependencies
cd backend
pip install -r requirements.txt

# Run server
python server.py
```

## Installation

### Prerequisites

- Python 3.9+ or Docker
- FFmpeg (for audio processing)
- Modern web browser with microphone support

### Step 1: Install FFmpeg

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install ffmpeg
```

**macOS:**
```bash
brew install ffmpeg
```

**Windows:**
```bash
# Using Chocolatey
choco install ffmpeg

# Or download from https://ffmpeg.org/download.html
```

### Step 2: Install Python Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### Step 3: Download Whisper Model (First Run)

The Whisper model downloads automatically on first use. Model sizes:

| Model  | Size   | Memory | Speed   | Accuracy |
|--------|--------|--------|---------|----------|
| tiny   | 75 MB  | ~1 GB  | Fast    | Lower    |
| base   | 142 MB | ~1 GB  | Good    | Good     |
| small  | 466 MB | ~2 GB  | Med     | Better   |
| medium | 1.5 GB | ~5 GB  | Slow    | High     |
| large  | 2.9 GB | ~10 GB | Slowest | Best     |

## Configuration

### Environment Variables

| Variable         | Default | Description                                             |
|------------------|---------|--------------------------------------------------------|
| `WHISPER_MODEL`  | `base`  | Whisper model size (tiny/base/small/medium/large)      |
| `OPENAI_API_KEY` | -       | Optional: Use OpenAI API instead of local Whisper      |

### Using OpenAI API (Cloud-based)

For faster processing without local GPU:

```bash
export OPENAI_API_KEY="sk-your-api-key"
python server.py
```

### Audio Settings

Configure in frontend or via WebSocket:

```javascript
const CONFIG = {
    sampleRate: 16000,      // Sample rate in Hz
    channels: 1,            // Mono audio
    bufferSize: 4096,       // Audio buffer size
    chunkDuration: 3        // Seconds per chunk
};
```

## API Reference

### WebSocket Endpoint

**URL:** `ws://host:8000/ws/translate`

#### Client to Server Messages

**Binary Data (Audio):**
```
Raw PCM audio data as Int16Array
Sample rate: 16000 Hz
Channels: 1 (mono)
```

**JSON Messages:**
```json
// Flush remaining audio buffer
{ "type": "flush" }

// Clear audio buffer
{ "type": "clear" }

// Keep-alive ping
{ "type": "ping" }
```

#### Server to Client Messages

**Processing indicator:**
```json
{
    "type": "processing",
    "timestamp": "2024-01-15T10:30:00.000Z"
}
```

**Transcription result:**
```json
{
    "type": "transcription",
    "text": "Hei, hvordan har du det?",
    "language": "no",
    "timestamp": "2024-01-15T10:30:01.500Z"
}
```

**Translation result:**
```json
{
    "type": "translation",
    "original": "Hei, hvordan har du det?",
    "translated": "Hi, how are you?",
    "source_language": "no",
    "target_language": "en",
    "timestamp": "2024-01-15T10:30:01.800Z"
}
```

**Silence detected:**
```json
{
    "type": "silence",
    "timestamp": "2024-01-15T10:30:03.000Z"
}
```

### REST Endpoints

**Health Check:**
```http
GET /health

Response:
{
    "status": "healthy",
    "whisper_available": true,
    "translator_available": true,
    "timestamp": "2024-01-15T10:30:00.000Z"
}
```

## Frontend Integration

### Minimal Integration Example

```html
<!DOCTYPE html>
<html>
<head>
    <title>Norwegian Translator</title>
</head>
<body>
    <button id="start">Start</button>
    <button id="stop">Stop</button>
    <div id="output"></div>

    <script>
        let ws, mediaStream, audioContext, processor;

        document.getElementById('start').onclick = async () => {
            // Connect WebSocket
            ws = new WebSocket('ws://localhost:8000/ws/translate');
            ws.onmessage = (e) => {
                const data = JSON.parse(e.data);
                if (data.type === 'translation') {
                    document.getElementById('output').innerHTML +=
                        `<p><b>NO:</b> ${data.original}<br><b>EN:</b> ${data.translated}</p>`;
                }
            };

            // Get microphone
            mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
            audioContext = new AudioContext({ sampleRate: 16000 });

            const source = audioContext.createMediaStreamSource(mediaStream);
            processor = audioContext.createScriptProcessor(4096, 1, 1);

            processor.onaudioprocess = (e) => {
                const input = e.inputBuffer.getChannelData(0);
                const pcm = new Int16Array(input.length);
                for (let i = 0; i < input.length; i++) {
                    pcm[i] = Math.max(-1, Math.min(1, input[i])) * 0x7FFF;
                }
                if (ws.readyState === WebSocket.OPEN) {
                    ws.send(pcm.buffer);
                }
            };

            source.connect(processor);
            processor.connect(audioContext.destination);
        };

        document.getElementById('stop').onclick = () => {
            if (ws) ws.send(JSON.stringify({ type: 'flush' }));
            if (processor) processor.disconnect();
            if (audioContext) audioContext.close();
            if (mediaStream) mediaStream.getTracks().forEach(t => t.stop());
        };
    </script>
</body>
</html>
```

### React Integration

```jsx
import { useEffect, useRef, useState, useCallback } from 'react';

function useNorwegianTranslator(wsUrl) {
    const [translations, setTranslations] = useState([]);
    const [isRecording, setIsRecording] = useState(false);
    const wsRef = useRef(null);
    const mediaRef = useRef(null);
    const audioCtxRef = useRef(null);

    const start = useCallback(async () => {
        // WebSocket
        wsRef.current = new WebSocket(wsUrl);
        wsRef.current.onmessage = (e) => {
            const data = JSON.parse(e.data);
            if (data.type === 'translation') {
                setTranslations(prev => [...prev, data]);
            }
        };

        // Audio
        mediaRef.current = await navigator.mediaDevices.getUserMedia({ audio: true });
        audioCtxRef.current = new AudioContext({ sampleRate: 16000 });

        const source = audioCtxRef.current.createMediaStreamSource(mediaRef.current);
        const processor = audioCtxRef.current.createScriptProcessor(4096, 1, 1);

        processor.onaudioprocess = (e) => {
            const input = e.inputBuffer.getChannelData(0);
            const pcm = new Int16Array(input.length);
            for (let i = 0; i < input.length; i++) {
                pcm[i] = Math.max(-1, Math.min(1, input[i])) * 0x7FFF;
            }
            if (wsRef.current?.readyState === WebSocket.OPEN) {
                wsRef.current.send(pcm.buffer);
            }
        };

        source.connect(processor);
        processor.connect(audioCtxRef.current.destination);
        setIsRecording(true);
    }, [wsUrl]);

    const stop = useCallback(() => {
        if (wsRef.current) {
            wsRef.current.send(JSON.stringify({ type: 'flush' }));
            wsRef.current.close();
        }
        if (audioCtxRef.current) audioCtxRef.current.close();
        if (mediaRef.current) mediaRef.current.getTracks().forEach(t => t.stop());
        setIsRecording(false);
    }, []);

    return { translations, isRecording, start, stop };
}

// Usage
function App() {
    const { translations, isRecording, start, stop } =
        useNorwegianTranslator('ws://localhost:8000/ws/translate');

    return (
        <div>
            <button onClick={isRecording ? stop : start}>
                {isRecording ? 'Stop' : 'Start'}
            </button>
            {translations.map((t, i) => (
                <div key={i}>
                    <p>NO: {t.original}</p>
                    <p>EN: {t.translated}</p>
                </div>
            ))}
        </div>
    );
}
```

## Deployment

### Docker Deployment

```bash
# Build and run
docker-compose up -d

# View logs
docker-compose logs -f translator

# Stop
docker-compose down
```

### AWS EC2 Deployment

```bash
# On EC2 instance (Ubuntu)
sudo apt-get update
sudo apt-get install docker.io docker-compose

# Clone project
git clone <your-repo>
cd realtime-translate

# Configure for production
export WHISPER_MODEL=small  # Better accuracy

# Run
docker-compose up -d
```

### NGINX Reverse Proxy

```nginx
server {
    listen 80;
    server_name translator.yourdomain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### SSL/HTTPS (Required for Microphone)

Browsers require HTTPS for microphone access. Use Let's Encrypt:

```bash
sudo apt-get install certbot python3-certbot-nginx
sudo certbot --nginx -d translator.yourdomain.com
```

Update WebSocket URL to use `wss://`:
```javascript
const wsUrl = 'wss://translator.yourdomain.com/ws/translate';
```

## Troubleshooting

### Common Issues

**Microphone not working:**
- Ensure HTTPS is enabled (required for microphone in browsers)
- Check browser permissions for microphone access
- Try a different browser

**Slow transcription:**
- Use a smaller Whisper model (`tiny` or `base`)
- Use OpenAI API instead of local Whisper
- Reduce chunk duration to 2 seconds

**High latency:**
- Decrease chunk duration
- Use OpenAI API for cloud processing
- Ensure stable network connection

**Memory issues:**
- Use smaller Whisper model
- Increase Docker memory limits
- Use OpenAI API to offload processing

### Debug Mode

Enable debug logging:

```python
# In server.py
logging.basicConfig(level=logging.DEBUG)
```

### Testing the Connection

```bash
# Test health endpoint
curl http://localhost:8000/health

# Test WebSocket with wscat
npm install -g wscat
wscat -c ws://localhost:8000/ws/translate
```

## License

MIT License - Feel free to use and modify for your projects.
