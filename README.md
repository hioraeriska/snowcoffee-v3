# Ticket 42, Still Smiling

![make.fun](https://make.fun/badge/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588.svg)
![rank](https://make.fun/badge/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588/hioraeriska/snowcoffee-v3/rank.svg)
![reward](https://make.fun/badge/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588/hioraeriska/snowcoffee-v3/reward.svg)

One square image for the make.fun bounty
["One Image: A Snowman Waiting in Line for Hot Coffee"](https://make.fun/bounty/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588): a giant, gently melting snowman — earmuffs, striped
scarf, drooping carrot nose, rosy cheeks, brave smile — waits in a cafe
queue holding ticket 42 and an empty mug, dreaming of a steaming cup.
A sleepy bear and a penguin wait behind him; ahead, a reindeer places an
endless phone order while a barista cat works the counter.

`main.py` is a pure-standard-library rasterizer (no PIL): it renders the
scene at 2x, box-downscales, and writes a deterministic 1024x1024 PNG to
`$MAKEFUN_OUTPUT_DIR/entry.png` (default `/output/entry.png`).

Run: `python3 main.py`
