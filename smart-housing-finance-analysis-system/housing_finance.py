"""Smart Housing Finance Analysis System (base project).

Home loan EMI, affordability check, offer comparison, early repayment savings
and repayment schedule.

Run:  python housing_finance.py
Needs Python 3.8 or newer. No external libraries.
"""

import csv
import math
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# Example lending rules. Real banks each set their own.
MAX_EMI_SHARE = 0.40   # all loan instalments, as a share of monthly income
MAX_LOAN_SHARE = 0.80  # loan amount, as a share of the property price


def check(value, field, minimum=0.0, allow_minimum=False):
    number = float(value)
    ok = number >= minimum if allow_minimum else number > minimum
    if not math.isfinite(number) or not ok:
        word = "at least" if allow_minimum else "more than"
        raise ValueError(f"{field} must be {word} {minimum:g}")
    return number


def months_in(years):
    months = round(check(years, "Years") * 12)
    if not 1 <= months <= 480:
        raise ValueError("Loan period must be between 1 month and 40 years")
    return months


def emi(principal, annual_rate, months):
    """Equated monthly instalment: P*r*(1+r)^n / ((1+r)^n - 1)."""
    r = annual_rate / 1200
    if r == 0:
        return principal / months
    growth = (1 + r) ** months
    return principal * r * growth / (growth - 1)


def schedule(principal, annual_rate, months, extra=0.0):
    """Month-by-month repayment. `extra` is paid on top of the EMI each month."""
    payment = emi(principal, annual_rate, months)
    balance, rows = principal, []
    for month in range(1, months + 1):
        interest = balance * annual_rate / 1200
        repaid = min(balance, payment - interest + extra)
        if month == months:
            repaid = balance
        balance -= repaid
        rows.append({"month": month, "payment": interest + repaid,
                     "interest": interest, "principal": repaid,
                     "balance": max(balance, 0.0)})
        if balance <= 0.005:
            break
    return rows


def totals(rows):
    return sum(r["payment"] for r in rows), sum(r["interest"] for r in rows)


def affordability(income, existing_emi, price, down_payment, rate, years):
    income = check(income, "Monthly income")
    existing_emi = check(existing_emi, "Existing EMIs", allow_minimum=True)
    price = check(price, "Property price")
    down_payment = check(down_payment, "Down payment", allow_minimum=True)
    rate = check(rate, "Interest rate", allow_minimum=True)
    months = months_in(years)
    loan = price - down_payment
    if loan <= 0:
        raise ValueError("Down payment covers the price, so no loan is needed")

    instalment = emi(loan, rate, months)
    emi_share = (instalment + existing_emi) / income
    loan_share = loan / price

    # Largest loan that passes both rules.
    spare = max(0.0, income * MAX_EMI_SHARE - existing_emi)
    by_income = spare / emi(1, rate, months)
    max_loan = min(by_income, price * MAX_LOAN_SHARE)

    problems = []
    if emi_share > MAX_EMI_SHARE + 1e-9:
        problems.append(f"instalments would be {emi_share:.0%} of income "
                        f"(limit {MAX_EMI_SHARE:.0%})")
    if loan_share > MAX_LOAN_SHARE + 1e-9:
        problems.append(f"loan would be {loan_share:.0%} of the price "
                        f"(limit {MAX_LOAN_SHARE:.0%})")
    return {"loan": loan, "emi": instalment, "emi_share": emi_share,
            "loan_share": loan_share, "max_loan": max_loan,
            "problems": problems}


def compare_offers(path, loan, years):
    """Rank loan offers from a CSV file by total cost (interest + fee)."""
    loan = check(loan, "Loan amount")
    months = months_in(years)
    results = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for offer in csv.DictReader(f):
            rate = check(offer["annual_rate"], "Interest rate", allow_minimum=True)
            fee = loan * check(offer["fee_percent"], "Fee", allow_minimum=True) / 100
            instalment = emi(loan, rate, months)
            interest = instalment * months - loan
            results.append({"lender": offer["lender"], "rate": rate,
                            "emi": instalment, "interest": interest,
                            "fee": fee, "total_cost": interest + fee})
    if not results:
        raise ValueError("No loan offers found")
    return sorted(results, key=lambda r: r["total_cost"])


def save_schedule(rows, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        for row in rows:
            writer.writerow({k: v if k == "month" else round(v, 2)
                             for k, v in row.items()})


# ---------------------------------------------------------------------- Menu

def ask_loan():
    loan = check(input("Loan amount: "), "Loan amount")
    rate = check(input("Yearly interest rate %: "), "Interest rate",
                 allow_minimum=True)
    return loan, rate, months_in(input("Loan period in years: "))


def show_emi():
    loan, rate, months = ask_loan()
    paid, interest = totals(schedule(loan, rate, months))
    print(f"\nMonthly EMI    : {emi(loan, rate, months):,.2f}")
    print(f"Total interest : {interest:,.2f}")
    print(f"Total payment  : {paid:,.2f}")


def show_affordability():
    result = affordability(
        input("Monthly income: "), input("Existing monthly EMIs: "),
        input("Property price: "), input("Down payment: "),
        input("Yearly interest rate %: "), input("Loan period in years: "))
    print(f"\nLoan needed         : {result['loan']:,.2f}")
    print(f"Monthly EMI         : {result['emi']:,.2f}")
    print(f"Instalments / income: {result['emi_share']:.1%}")
    print(f"Loan / price        : {result['loan_share']:.1%}")
    print(f"Largest loan allowed: {result['max_loan']:,.2f}")
    if result["problems"]:
        print("Result: NOT AFFORDABLE under these rules - "
              + "; ".join(result["problems"]))
    else:
        print("Result: AFFORDABLE under these rules")


def show_offers():
    results = compare_offers(BASE_DIR / "loan_offers.csv",
                             input("Loan amount: "), input("Loan period in years: "))
    print(f"\n{'Lender':<12}{'Rate %':>8}{'EMI':>14}{'Interest':>16}"
          f"{'Fee':>12}{'Total cost':>16}")
    for r in results:
        print(f"{r['lender']:<12}{r['rate']:>8.2f}{r['emi']:>14,.2f}"
              f"{r['interest']:>16,.2f}{r['fee']:>12,.2f}{r['total_cost']:>16,.2f}")
    print(f"Lowest total cost: {results[0]['lender']}")


def show_prepayment():
    loan, rate, months = ask_loan()
    extra = check(input("Extra amount paid every month: "), "Extra amount")
    normal = schedule(loan, rate, months)
    faster = schedule(loan, rate, months, extra)
    print(f"\nInterest saved : {totals(normal)[1] - totals(faster)[1]:,.2f}")
    print(f"Months saved   : {len(normal) - len(faster)}")
    print("Check your lender's prepayment charges before relying on this.")


def show_schedule():
    rows = schedule(*ask_loan())
    path = BASE_DIR / "repayment_schedule.csv"
    save_schedule(rows, path)
    print(f"\n{len(rows)} months saved to {path}")


MENU = """
===== Smart Housing Finance Analysis System =====
1. EMI calculator
2. Affordability check
3. Compare loan offers
4. Early repayment savings
5. Save repayment schedule (CSV)
0. Exit
"""

ACTIONS = {"1": show_emi, "2": show_affordability, "3": show_offers,
           "4": show_prepayment, "5": show_schedule}


def main():
    while True:
        print(MENU)
        try:
            choice = input("Enter choice: ").strip()
            if choice == "0":
                break
            if choice in ACTIONS:
                ACTIONS[choice]()
            else:
                print("Invalid choice.")
        except (EOFError, KeyboardInterrupt):
            break
        except (ValueError, OSError, KeyError, TypeError, OverflowError) as error:
            print(f"Error: {error}")
    print("Goodbye.")


if __name__ == "__main__":
    main()
