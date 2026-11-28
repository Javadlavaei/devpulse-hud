# devpulse-hud

Live developer status HUD for terminal and browser using only the Python standard library. Tracks CPU load, RAM, disk, listening ports, local Git repo cleanliness, and includes a Pomodoro timer.

## Install

```bash
pip install .
```

## Usage

Single snapshot in terminal or JSON:

```bash
devpulse once --repos ~/Desktop/projects
devpulse once --repos ~/Desktop/projects --json
```

Live terminal HUD:

```bash
devpulse tui --repos ~/Desktop/projects --interval 2
```

Live dark-mode web HUD widget (Server-Sent Events + Pomodoro timer):

```bash
devpulse web --port 8765 --repos ~/Desktop/projects
```

Open `http://127.0.0.1:8765`.

## Tests

```bash
pytest -v
```

## License

MIT
