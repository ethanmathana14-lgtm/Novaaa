
# NOVA AI

Your personal local AI assistant.

## Features

- Local AI inference using llama.cpp
- Qwen 3 1.7B language model
- Streaming responses
- Fast, Balanced and Detailed modes
- Modern responsive chat interface
- Offline-capable web interface
- Android standalone app support

## Requirements

- Android device
- Termux
- llama.cpp
- Compatible GGUF model

## Start Nova's AI server

Run in Termux:

```bash
llama-server -m ~/models/qwen3-1.7b-q4_k_m.gguf --host 127.0.0.1 --port 8080 -c 1024 -t 6 -np 1
```

## API endpoint

```text
http://127.0.0.1:8080/v1/chat/completions
```

## Project structure

```text
Novaaa/
├── index.html
├── sw.js
├── manifest.webmanifest
├── icon-192.png
├── icon-512.png
└── README.md
```

## Privacy

Nova is designed to communicate with a locally running AI server.

The GitHub Pages website hosts the interface; the local model runs separately on the device.

## Project

Nova AI — Personal Local Assistant
