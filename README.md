# Do published betting strategies still work on new data?

There are several academic papers describing ways to beat the bookmakers, usually with a backtest showing a profit of a few percent. I started this project hoping to find one that worked, and ended up more interested in a different question, which is what happens to these strategies when they are tested on matches their authors never saw. McLean and Pontiff (2016) did something similar for stock market anomalies and found that a good part of the returns disappears.

I took four rules based on this literature and tested them on football odds from 22 European leagues between 2012/13 and 2025/26, about 108,000 matches in total. On the five main leagues none of them passed the test I had set in advance. The most promising one simply had too few bets there, so I tried it again without changes on 17 smaller leagues, where it returned 4.2% per bet over 8,621 bets (98.75% interval from 0.4% to 8.0%).

Before anyone opens a betting account, that return assumes always getting the best price on the market. With average odds the same bets lose 5.9%, and even at a price 4% below the best one the profit is gone.

![Returns of the four rules](reports/figures/returns.png)

## The four rules

1. **Favourites.** Bet on every outcome with average odds up to 1.50, because bookmakers tend to price favourites more fairly than long shots.
2. **Consensus, alpha 0.05.** This is the strategy of Kaunitz, Zhong and Kreiner (2017). The average of all bookmakers is treated as the correct forecast, and you bet when one of them offers much more than that. Alpha is a safety margin, and 0.05 is the value used in the paper.
3. **Consensus, alpha 0.03.** The same idea with a smaller margin, which gives many more bets.
4. **Unlucky teams.** Flepp, Merz and Franck (2024) argue that the market gives too much weight to recent results. I estimate how many goals each team deserved from its shots, and bet on a team when its opponent has been luckier by at least half a goal per match over the last ten games.

## How the test works

I chose the rules looking only at the seasons up to 2018/19, then wrote them down together with the criterion for success (see [docs/pre_specification.md](docs/pre_specification.md)) before calculating any return on the later ones. A rule passes if the whole bootstrap interval of its return is above zero. Since I was testing four rules at once I used a 98.75% interval instead of the usual 95%, otherwise the chance of one looking good by luck would have been too high.

## Results on the five main leagues

Seasons 2019/20 to 2025/26:

| Rule | Bets | Return at best odds | 98.75% interval | Return at average odds |
|---|---|---|---|---|
| Favourites | 2,602 | +1.7% | -1.4% to +4.6% | -1.1% |
| Consensus, alpha 0.05 | 31 | +13.9% | -37.7% to +70.8% | +0.7% |
| Consensus, alpha 0.03 | 369 | +11.5% | -3.9% to +26.7% | +2.9% |
| Unlucky teams | 4,147 | +2.6% | -6.0% to +11.6% | -4.3% |

All four are positive at the best odds, but every interval includes zero, so I can't say that any of them works. The published version of the consensus rule found only 31 bets in seven seasons, which is far too few to conclude anything in either direction.

## A second test on 17 other leagues

The third rule had the highest return among those with a reasonable number of bets, and the files I had downloaded also contained lower divisions and smaller countries that I hadn't used. I added this second test to the same document before looking at any result from those leagues, keeping the rule and the criterion as they were. The main sample starts in 2015/16 because the data in the original paper end in June 2015.

| Sample | Bets | Return at best odds | 98.75% interval | Return at average odds |
|---|---|---|---|---|
| Main test, 2015/16 to 2025/26 | 8,621 | +4.2% | +0.4% to +8.0% | -5.9% |
| 2015/16 to 2019/20 only | 5,849 | +3.2% | -1.5% to +7.9% | -7.0% |
| 2020/21 to 2025/26 only | 2,772 | +6.4% | -0.3% to +13.2% | -3.6% |
| Without best odds more than 20% above the average | 8,093 | +4.1% | +0.3% to +7.9% | -5.3% |
| Years covered by the paper, 2012/13 to 2014/15 | 7,282 | -1.6% | -6.1% to +2.9% | -12.1% |

This time the rule passes, although not by much. It made money in 9 seasons out of 11, and the interval stays above zero if I resample entire days to allow for bets placed on the same day being related. The last row bothers me, because those are the years in which the authors reported a profit and in my data the rule loses money. I haven't found an explanation.

![Total profit at best and average odds](reports/figures/two_prices.png)

## Could you actually make money with this?

I doubt it. The gap between the two lines in the chart above shows that the rule has no particular skill in predicting matches, and that whatever it earns comes from finding a bookmaker who is paying too much. That price has to be there when you want to bet, and my data only record the highest odds that were quoted, without saying for how long or for what amount. Getting odds 1% lower than the best brings the return down to 3.2%, and 2% lower to 2.1%.

![Return with a worse price](reports/figures/slippage.png)

You would also need accounts with many bookmakers and about 780 bets per season, and Kaunitz and his coauthors describe how their accounts were restricted once they started winning. I haven't included taxes or commissions, and without the 20 largest wins the return drops to 2.5%.

What I would like to do next is follow the current season without betting, writing down each opportunity when it appears and checking whether the price could really be taken.

## A warning about the shots data

If you plan to use the shots on target from football-data.co.uk, check them first, because the way they are counted changes over time. In the Premier League the average drops from 7.1 per team in 2012/13 to 4.5 the season after. Serie A has a similar problem between 2018/19 and 2020/21, when about half of all shots are recorded as on target compared with roughly a third in the other seasons. I only noticed this one by looking at the ratio between the two columns, and I left those seasons out of the fourth rule.

## Running the code

It needs Python 3.10 or later.

```
pip install -r requirements.txt
python scripts/build_data.py
python scripts/run_analysis.py
python -m pytest
```

The odds come from [football-data.co.uk](https://www.football-data.co.uk/), which provides them for private use, so I can't include them here. You need to download the workbook of each season from 2012/13 to 2025/26 and save it in `data/raw` with a name like `all-euro-data-2012-2013.xls` (`.xlsx` from 2017/18). The rules are in `src/market/strategies.py`, the calculation of luck is in `luck.py` and the intervals in `evaluation.py`.

## References

- Flepp, R., Merz, O. and Franck, E. (2024). When the league table lies: Does outcome bias lead to informationally inefficient markets? *Economic Inquiry*, 62(1), 414-429. [doi:10.1111/ecin.13163](https://doi.org/10.1111/ecin.13163)
- Kaunitz, L., Zhong, S. and Kreiner, J. (2017). Beating the bookies with their own numbers - and how the online sports betting market is rigged. [arXiv:1710.02824](https://arxiv.org/abs/1710.02824)
- McLean, R. D. and Pontiff, J. (2016). Does academic research destroy stock return predictability? *Journal of Finance*, 71(1), 5-32.
