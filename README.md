# Pygame Space Shooter

A space shooter in Python and Pygame. It has two stages, falling meteors and a boss.

I use this project to teach software development.

| Key | Action |
|---|---|
| Enter | Start, or play again |
| Left and right arrows | Move |
| Space | Shoot |
| Shift | Clear the normal enemies (ready again after 10 seconds) |

Stage 2 starts at 15 points, meteors at 20 and the boss at 40.

## Run it

1. `pip install -r requirements.txt`
2. `python space_shooter.py`

The game draws plain shapes, so no image files are needed. To use your own pictures and sounds, put them in this folder: `player.png`, `enemy.png`, `enemy2.png`, `boss.png`, `bullet.png`, `meteor.png`, `background.png`, `background2.png`, `laser.wav`, `explosion.wav`, `stage_complete.wav` and `boss_arrival.wav`.

## License

MIT. See [LICENSE](LICENSE).
