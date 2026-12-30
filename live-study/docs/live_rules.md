# Rules of the live study

## Question

A strategy that looked profitable on paper needs the best price in Europe. How much of that price is lost by someone who can only use the betting sites licensed in Italy?

In the first study, betting when one bookmaker pays much more than the others returned +4.2% on 17 leagues (98.75% interval from +0.4% to +8.0%). The return was zero with prices 4% below the best. If Italian sites cost more than 4%, access alone cancels that return.

## Data

- Price histories from OddsPapi: every recorded change of the match result odds.
- 17 leagues: the same as in the follow-up test of the first study.
- **Main sample:** every match with kick-off from 8 January to 4 February 2027 (UTC), finished and available when the collection closes on 5 February.
- **Archive:** every match from 1 August to 31 December 2026, without the 24 pilot matches. It is used for secondary questions only, because nobody can check that it was not looked at before these rules were written. It is downloaded after the rules are public.
- 26 bookmakers, 9 of them Italian: Sisal, Goldbet, Eurobet, Bet365, 888sport, AdmiralBet, LeoVegas, NetBet, QuiGioco. Sites that copy the prices of another one are left out.

## Definitions

- **Consensus:** the mean of the odds offered at that moment. Bet365 Italy is left out of it, because its prices are close to those of Bet365. At least 10 bookmakers are needed.
- **Signal:** best odds x (1 / consensus - 0.03) - 1 is above zero. This is rule 3 of the first study, unchanged. A signal counts when it starts in the last 72 hours before kick-off and lasts one minute without a break. Prices are read at the end of that minute. Only the first signal of each outcome of a match is used.
- **Price lost:** 1 - (best Italian odds / best odds). At least 3 Italian sites must offer a price; signals without them are counted and reported.

## Main test

The mean price lost over all signals of the main sample, with a 95% bootstrap interval that resamples whole matches.

| Result | Conclusion |
|---|---|
| Whole interval above 4% | Confirmed: access alone cancels the return of the first study |
| Interval contains 4% | Not decided |
| Whole interval below 4% | Rejected |

**The same measure without the signals of Pinnacle is always shown next to it.** Pinnacle has the lowest margin and gave most of the signals of the pilot. If only the first measure is above 4%, the conclusion must say that the result depends on Pinnacle.

## Secondary questions

They do not change the verdict.

1. **Is it Italy, or just fewer sites?** The same loss with as many foreign sites chosen at random.
2. **Does it hold if matches of the same day are related?** Whole days are resampled.
3. **How long do prices last?** Share still offered, and price lost, after 5, 30 and 60 minutes.
4. **How many signals are left** using Italian prices only?
5. **Return** on the archive, at the best odds and at the best Italian odds. Indicative.
6. **Are the recorded prices real?** About 20 matches checked by hand on the Italian sites, noting odds and exact time, and compared with the record.

## What was already known when these rules were written

A pilot on 24 matches (20 November to 20 December 2026) was used to choose the definitions. With the final definitions it gave:

| | Mean | 95% interval | Signals |
|---|---|---|---|
| Price lost with Italian sites | 5.8% | 4.6% to 7.1% | 37 |
| The same without Pinnacle | 3.9% | 2.5% to 5.6% | 23 |
| As many foreign sites at random | 2.2% | 1.8% to 2.6% | 37 |

The pilot matches are not part of any result.

## Commitments

- No partial results are looked at before 5 February 2027. During the collection only the number of files is checked.
- The analysis code is published together with these rules.
- Any change after publication is listed here with its date and reason.
- The raw odds are not published.

## Limits known in advance

- Prices are recorded by a third party and may be late or wrong.
- Stake limits are known for few bookmakers. A price that was shown may not have been accepted for every customer.
- One country, four weeks, one type of bet.
- The 4% comes from other data, so comparing the two numbers is indicative.
