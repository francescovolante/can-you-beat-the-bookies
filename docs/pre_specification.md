# Rules fixed before opening the tests

Written on 29 December 2026.

## First test

Seasons 2019/20 to 2025/26 of the five main leagues had been downloaded and checked for missing or wrong odds, but no return had been computed on them. The rules were chosen using seasons 2012/13 to 2018/19 only.

| # | Rule | Why |
|---|---|---|
| 1 | Favourites: bet on every outcome with average odds up to 1.50 | Only one of seven odds groups with a positive 95% interval at the best odds in development (+2.3%) |
| 2 | Consensus as published: alpha = 0.05 | Rule of Kaunitz, Zhong and Kreiner (2017), unchanged |
| 3 | Consensus, looser: alpha = 0.03 | Positive in both halves of development and with more bets; one of four values examined |
| 4 | Unlucky teams: bet on a team when its opponent has been luckier by at least 0.50 goals per match | Beat blind betting by about 5 points in development, with an interval that included zero; one of three gaps examined |

Details of rule 4:

- Expected goals come from shots on target and shots off target, with weights learned on season 2013/14 and never updated.
- Luck = (goals - xG) - (goals against - xG against), averaged over the previous 10 matches of the same season. The match itself is never included.
- Serie A 2018/19, 2019/20 and 2020/21 are excluded because shots were counted differently. This was decided from shot counts alone.
- During exploration, windows of 5, 6, 10, 15 and 19 matches and gaps from 0 to 1.5 were also tried on the development seasons.

How they are judged:

- One unit per bet. Rules 2 and 3 bet at most once per match, on the outcome with the highest expected profit.
- First set of odds collected by the source, not closing odds.
- Every result is shown at the best odds and at average odds, next to blind betting on similar odds.
- A rule passes only if the whole interval of its return at the best odds is above zero. With four rules the interval is 98.75% instead of 95%.
- Matches are dropped if odds are missing, or if the best odds would guarantee more than 5% to anyone betting on all three outcomes.

## Follow-up test

Added after the first test was opened. No rule had passed. Rule 3 had returned +11.5% on 369 bets, too few to decide, so it got one more test on matches never used before.

- **Rule:** consensus with alpha = 0.03, unchanged.
- **Matches:** the 17 other leagues in the same files, seasons 2015/16 to 2025/26. The data of the paper end in June 2015.
- **Bar:** the whole 98.75% interval at the best odds above zero.
- **Known before opening:** only odds and the number of bets (8,621).
- **Secondary checks, which do not change the verdict:** years of the paper; first and second half; without best odds more than 20% above the average, which could be recording errors.
