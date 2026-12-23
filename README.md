# Switch Score

Original NBA metrics built from real 2026-27 tracking data.

**Live page:** see the GitHub Pages link in this repo's About section.

## The question

Can a player cover three positions, on both ends, without becoming a liability? Coaches want players they can slide around the lineup and switch onto anyone. Switch Score rates every player with 150+ minutes from 0 to 100 on exactly that.

## How Switch Score works

1. **Played position.** Each player gets a spot from 1 to 5 (PG to C), halfway between his listed position and the positions of the players he actually guards, leaning toward who he guards when it is close.
2. **Three spots.** Wings are checked at their own spot plus one up and one down. Point guards and centers have only one neighbor, so they have to reach two spots away (PG, SG, SF or SF, PF, C). A center who can guard wings passes; one who can't is marked down.
3. **Defense end.** From NBA.com game-by-game matchup data, compare the points a defender allowed at each spot with what the same scorers usually get against everyone. Each spot starts at a below-average baseline worth 300 possessions, so "never guarded a wing" counts against you until proven otherwise. The defense end is his weakest spot.
4. **Offense end.** The smallest of his three spots needs guard skills (assists, threes taken, 3P%); the biggest needs big skills (offensive rebounds, rim attempts, rim finishing). Each is compared with a typical player at that spot, and the offense end is the weaker side.
5. **Score.** Each end is scored against players who face the same three spots, the two ends are averaged 50/50, and the result is ranked 0 to 100.

### Design decisions

- **50/50 between ends.** The defense end is noisier, and weighting by reliability would shrink its influence. I kept 50/50 because the definition says both ends matter equally, and because weights that drift every week would move a player's score without him playing any differently.
- **Position from who he guards, not from his stats.** An earlier version also used the player's stat profile, which double-counted: a passing center got moved to forward and then lost credit for the passing that made him versatile.
- **Unproven counts as below average.** A player who rarely guards a position starts below average there, so small samples can't produce a free pass.

### Does it predict anything?

The Nov 20 scores were frozen and checked against the 189 games played after them, through Dec 20. The outcome is points saved per 100 possessions when guarding the player's other two spots, adjusted for position and time spent on each scorer.

- The top third of players by defense end saved about 2.4 more points per 100 than the bottom third (95% range 0.6 to 4.3). The correlation is 0.20, against 0.08 for defensive DPM.
- Repeating it with the Nov 28 scores and the 138 games after them gave a similar, slightly weaker result (0.16).

Limits: the position and time adjustments were added after the first run showed that centers and short matchups skewed the raw numbers (0.29 before adjusting). A plain average of points saved predicted later defense better (0.30). The offense end has not been tested yet. An earlier version of this page reported split-half stability instead; that was dropped because a placebo score with no defensive skill in it was just as stable.

## Also on the page

- **Effective Height:** how tall a player plays, from six "tall" stats (blocks, rebounds, rim attempts, rim finishing, rim defense), compared with his length (height plus half of any extra wingspan), with small samples pulled toward zero.
- **Lineup finder:** the best five from each team's 10 most-used players that has a ball-handler, three shooters and a rim protector, ranked by Switch Score and DPM.

## Data

NBA.com (listed heights and weights, season and per-game matchup data), databallr (per-100 stats, wingspan, rim defense, DPM) and Basketball Reference (dunks). Raw data is not stored in this repo; `./refresh.sh` fetches it.

## Running it

```
python3 -m venv venv && ./venv/bin/pip install curl_cffi
./refresh.sh [LAST_GAME_DATE]
```

`refresh.sh` fetches every source, runs `build27.py` (all the stats), fills `template27.html` through `render.py` into `docs/index.html`, runs the checks in `tests/`, and uploads the result. Pass the last game date the season-total sources cover, for example `./refresh.sh 2026-11-28`.
