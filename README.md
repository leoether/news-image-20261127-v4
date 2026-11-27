# The World In One Day - Friday 27 November 2026

[![make.fun · news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/leoether/news-image-20261127-v4/rank.svg)](https://make.fun/bounty/news-image-20261127/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/leoether/news-image-20261127-v4/reward.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)

A [make.fun](https://make.fun) entry for the bounty
**[Sum up 27 November's world news in one image](https://make.fun/bounty/news-image-20261127)**.

`main.py` is a Python program (standard library only, no network, no
clock, no randomness) that draws a one-page world-news sheet and writes
it as a PNG. Run it twice and you get exactly the same bytes.

## What the picture shows

A newspaper-style front page for **Friday 27 November 2026** with:

- a dotted world map with a labelled marker for every region,
- a UTC timeline strip of the day,
- 40 story panels, each with a number badge, a region tag, a short
  headline and its own small pictogram drawn in code, covering eleven
  regions and politics, diplomacy, war, security, law, health,
  disasters, the economy, markets, tech, science, culture and sport.

The day's stories include EU leaders clashing over Ukraine funding,
Hernandez de Cos chosen to head the ECB, the IAEA bid for a
Zaporizhzhia ceasefire, Thanksgiving storms flooding US coasts, the
first-ever postponement of the Macy's parade, Lula naming Bradesco
chairman Trabuco to Brazil's finance ministry, Congo's Ebola outbreak
passing 12,000 cases, a Cairo fuel tanker fire killing at least 31,
China testing new Taiwan landing tactics, Seoul sending six rescued
North Koreans home, ESA's Hera showing the stadium-sized scar on the
asteroid Dimorphos, and the Bears beating the Lions 39-35 on a
last-second touchdown. Every story happened or was reported on
27 November 2026 and was read in that day's wire reporting (Reuters,
AP, Xinhua, CNA and national wires) before it was drawn.

## Run it

```sh
mkdir -p out
MAKEFUN_OUTPUT_DIR=out python3 main.py
# writes out/entry.png (1024x1024, about 36 KB)
```

Requires Python 3. The committed `entry.png` is the program's output.

## License

MIT - see [LICENSE](LICENSE).
