# NeuralDesk

A browser-based human–computer interaction prototype with live hand tracking and an animated spatial workspace.

## Run locally

Clone this repository, open a terminal in its directory, and run `python -m http.server 8000`. Open http://localhost:8000 in Chrome or Edge. Alternatively deploy the static site to an HTTPS host.

## Controls

- Enable camera and grant permission.
- Point with your index finger. Pinch near the object to grab, move to drag, and release to drop.
- Pinch with both hands and change their separation to resize.
- Stop releases the camera. Mouse interaction is available when tracking is off.

The MediaPipe model and runtime download from external CDNs; camera inference occurs locally. Internet access is required for initial model loading. Gaze, voice and operating-system control are future work. Webcam behavior requires testing on a physical device.
