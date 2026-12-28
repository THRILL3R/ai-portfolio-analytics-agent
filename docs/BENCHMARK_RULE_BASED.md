# Benchmark report

Run 2026-12-28 17:08 · rule-based only (no API calls) · 1 run(s) · 57 questions

| Category | Run 1 |
|---|---|
| counting | 0/6 |
| lookup | 0/7 |
| aggregation | 0/7 |
| ranking | 0/6 |
| multi_table | 0/7 |
| history | 0/7 |
| exposure | 7/7 |
| should_refuse | 10/10 |
| **Total** | **17/57** |

## Failures

- Run 1, Q1 (counting): How many portfolios are there?  
  status unsupported: Question not recognized by rule-based SQL generator: 'How many portfolios are there?'. Supported questions include portfolio counts, active 
- Run 1, Q2 (counting): How many of the portfolios are passively managed?  
  status unsupported: Question not recognized by rule-based SQL generator: 'How many of the portfolios are passively managed?'. Supported questions include portfo
- Run 1, Q3 (counting): Count the bonds in the securities list.  
  status conversation: 
- Run 1, Q4 (counting): How many holdings does the Global Horizons Fund have?  
  status unsupported: Question not recognized by rule-based SQL generator: 'How many holdings does the Global Horizons Fund have?'. Supported questions include po
- Run 1, Q5 (counting): how many transactions were buys  
  status conversation: 
- Run 1, Q6 (counting): Number of technology stocks?  
  status unsupported: Question not recognized by rule-based SQL generator: 'Number of technology stocks?'. Supported questions include portfolio counts, active po
- Run 1, Q7 (lookup): List the names of the low risk portfolios.  
  status unsupported: Question not recognized by rule-based SQL generator: 'List the names of the low risk portfolios.'. Supported questions include portfolio cou
- Run 1, Q8 (lookup): Which funds follow an index strategy?  
  status unsupported: Question not recognized by rule-based SQL generator: 'Which funds follow an index strategy?'. Supported questions include portfolio counts, 
- Run 1, Q9 (lookup): What is the current price of NVLX?  
  status unsupported: That's outside what I can help with. I answer questions about the sample portfolios, their holdings, securities and sectors, and I can calcu
- Run 1, Q10 (lookup): Which companies are in the Energy sector?  
  status conversation: 
- Run 1, Q11 (lookup): What benchmark does the Micro Value Fund track?  
  routed to exposure_calculator
- Run 1, Q12 (lookup): Show the coupon rate of each bond.  
  status conversation: 
- Run 1, Q13 (lookup): which portfolios hold VLTA  
  status conversation: 
- Run 1, Q14 (aggregation): What is the total AUM across all portfolios?  
  status unsupported: Question not recognized by rule-based SQL generator: 'What is the total AUM across all portfolios?'. Supported questions include portfolio c
- Run 1, Q15 (aggregation): Average AUM of the active portfolios?  
  status unsupported: Question not recognized by rule-based SQL generator: 'Average AUM of the active portfolios?'. Supported questions include portfolio counts, 
- Run 1, Q16 (aggregation): How much money is in low risk funds altogether?  
  status unsupported: Question not recognized by rule-based SQL generator: 'How much money is in low risk funds altogether?'. Supported questions include portfoli
- Run 1, Q17 (aggregation): Show the total AUM for each risk level.  
  status unsupported: Question not recognized by rule-based SQL generator: 'Show the total AUM for each risk level.'. Supported questions include portfolio counts
- Run 1, Q18 (aggregation): How many portfolios are there for each strategy type?  
  status unsupported: Question not recognized by rule-based SQL generator: 'How many portfolios are there for each strategy type?'. Supported questions include po
- Run 1, Q19 (aggregation): What were the total transaction fees paid?  
  status conversation: 
- Run 1, Q20 (aggregation): Average share price of healthcare stocks  
  status unsupported: Question not recognized by rule-based SQL generator: 'Average share price of healthcare stocks'. Supported questions include portfolio count
- Run 1, Q21 (ranking): Which three portfolios have the largest AUM?  
  status unsupported: Question not recognized by rule-based SQL generator: 'Which three portfolios have the largest AUM?'. Supported questions include portfolio c
- Run 1, Q22 (ranking): What is the smallest fund by assets?  
  status conversation: 
- Run 1, Q23 (ranking): Top 5 most expensive stocks by current price  
  status unsupported: Question not recognized by rule-based SQL generator: 'Top 5 most expensive stocks by current price'. Supported questions include portfolio c
- Run 1, Q24 (ranking): Show the 3 biggest positions by weight in the Summit Leaders Fund.  
  status unsupported: Question not recognized by rule-based SQL generator: 'Show the 3 biggest positions by weight in the Summit Leaders Fund.'. Supported questio
- Run 1, Q25 (ranking): Which sector has the most securities?  
  status unsupported: Question not recognized by rule-based SQL generator: 'Which sector has the most securities?'. Supported questions include portfolio counts, 
- Run 1, Q26 (ranking): Which security is held by the most portfolios?  
  status unsupported: Question not recognized by rule-based SQL generator: 'Which security is held by the most portfolios?'. Supported questions include portfolio
- Run 1, Q27 (multi_table): List the symbols and weights of everything in the Harbor Income Fund.  
  status unsupported: Question not recognized by rule-based SQL generator: 'List the symbols and weights of everything in the Harbor Income Fund.'. Supported ques
- Run 1, Q28 (multi_table): What is the total market value of the Quantum Systems Fund at current prices?  
  status unsupported: Question not recognized by rule-based SQL generator: 'What is the total market value of the Quantum Systems Fund at current prices?'. Suppor
- Run 1, Q29 (multi_table): Total cost basis per portfolio  
  status unsupported: Question not recognized by rule-based SQL generator: 'Total cost basis per portfolio'. Supported questions include portfolio counts, active 
- Run 1, Q30 (multi_table): Which portfolios own any bonds?  
  status unsupported: Question not recognized by rule-based SQL generator: 'Which portfolios own any bonds?'. Supported questions include portfolio counts, active
- Run 1, Q31 (multi_table): What is the unrealised gain of each holding in the Micro Value Fund?  
  routed to exposure_calculator
- Run 1, Q32 (multi_table): Which securities have never been traded?  
  status unsupported: Question not recognized by rule-based SQL generator: 'Which securities have never been traded?'. Supported questions include portfolio count
- Run 1, Q33 (multi_table): How many different sectors does each active portfolio hold stocks in?  
  status unsupported: Question not recognized by rule-based SQL generator: 'How many different sectors does each active portfolio hold stocks in?'. Supported ques
- Run 1, Q34 (history): What is the latest NAV of the Summit Leaders Fund?  
  status unsupported: Question not recognized by rule-based SQL generator: 'What is the latest NAV of the Summit Leaders Fund?'. Supported questions include portf
- Run 1, Q35 (history): What was the closing price of CRDT on 2025-06-30?  
  status unsupported: That's outside what I can help with. I answer questions about the sample portfolios, their holdings, securities and sectors, and I can calcu
- Run 1, Q36 (history): Highest closing price QNTA reached in 2024?  
  status unsupported: That's outside what I can help with. I answer questions about the sample portfolios, their holdings, securities and sectors, and I can calcu
- Run 1, Q37 (history): What is the worst max drawdown recorded for the Rising Economies Fund?  
  status unsupported: Question not recognized by rule-based SQL generator: 'What is the worst max drawdown recorded for the Rising Economies Fund?'. Supported que
- Run 1, Q38 (history): Which portfolio has the highest Sharpe ratio at the latest date?  
  status unsupported: Question not recognized by rule-based SQL generator: 'Which portfolio has the highest Sharpe ratio at the latest date?'. Supported questions
- Run 1, Q39 (history): Latest 95% value at risk for the Anchor Bond Fund  
  status unsupported: Question not recognized by rule-based SQL generator: 'Latest 95% value at risk for the Anchor Bond Fund'. Supported questions include portfo
- Run 1, Q40 (history): What was the average volatility of the World Index Fund during 2025?  
  status unsupported: Question not recognized by rule-based SQL generator: 'What was the average volatility of the World Index Fund during 2025?'. Supported quest
