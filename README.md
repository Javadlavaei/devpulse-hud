# devpulse-hud

Zero-dependency live developer HUD widget for terminal and browser. Monitors CPU load, RAM, disk, active listening ports, local Git repository cleanliness, and includes a built-in Pomodoro focus timer.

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
