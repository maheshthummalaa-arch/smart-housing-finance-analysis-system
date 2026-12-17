# Smart Housing Finance Analysis System

A base project that helps a home buyer understand the cost and affordability of a housing loan.

## How to run

1. Install Python 3.8 or newer.
2. Open a terminal in the project folder.
3. Run `python housing_finance.py`.

## Features

1. EMI, total interest and total payment
2. Affordability check and largest allowed loan
3. Comparison of loan offers from `loan_offers.csv` (made-up lenders and rates)
4. Interest and time saved by paying extra each month
5. Month-by-month repayment schedule saved as CSV

## Formula

EMI = P x r x (1+r)^n / ((1+r)^n - 1), where P is the loan amount, r the monthly interest rate and n the number of months.

## Rules used

Total instalments up to 40% of income, and loan up to 80% of property price. These are example rules; change them at the top of the program.

## What "smart" means here

The system applies rules to judge affordability and ranks offers by total cost. It does not use machine learning. It assumes a fixed interest rate and ignores taxes, insurance and registration charges. It is not financial advice.

## Possible extensions

Web interface, saved customer profiles, charts, floating interest rates, machine learning for loan default prediction.
