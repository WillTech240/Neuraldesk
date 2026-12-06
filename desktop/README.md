# NeuralDesk Windows Desktop

Requires Windows 10/11, Python 3.11 (64-bit), a microphone, and an offline Vosk English model.

From the repository root in PowerShell:

    cd desktop
    py -3.11 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe neuraldesk.py

Download vosk-model-small-en-us-0.15 from https://alphacephei.com/vosk/models, extract its inner folder, and rename that folder to model inside desktop (desktop/model/am must exist). No model is bundled.

Enable microphone, then say "NeuralDesk open Chrome", "NeuralDesk search for biomedical engineering", "NeuralDesk volume up", "NeuralDesk volume down", "NeuralDesk toggle mute", "NeuralDesk open calculator", "NeuralDesk open notepad", "NeuralDesk open file explorer", "NeuralDesk open task manager", "NeuralDesk play pause", "NeuralDesk next track", or "NeuralDesk previous track". Say "NeuralDesk lock screen" followed by "NeuralDesk confirm lock" within eight seconds. Typed commands omit the prefix. Stop listening at any time.

Recognition runs locally. Searches open the default browser and transmit the search query to Google. No web server or arbitrary shell execution. Media keys depend on Windows and active media applications. This is a separate desktop companion, not a remote-control endpoint. Physical Windows and microphone testing remains required.
