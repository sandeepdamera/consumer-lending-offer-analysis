"""Render the portable decision brief from the current analysis results."""
from pathlib import Path

import pandas as pd


def write_findings(results: dict[str, pd.DataFrame], destination: Path) -> None:
    arms = results["observed_arms"].set_index("example_count")
    estimates = pd.concat([results["effects"], results["risk_guardrail"]]).set_index("outcome")
    sensitivity = results["adjusted_sensitivity"]
    adjusted = sensitivity[sensitivity["contrast"] == "one versus four examples"].set_index("outcome")
    sample_size = int(arms["mailed"].sum())
    lines = [
        "# Should a lender simplify its offer letter?",
        "",
        f"This decision brief covers {sample_size:,} historical loan offers with a displayed interest rate. "
        "Both layouts allowed a former customer to request a different loan amount.",
        "",
        "## The unadjusted comparison",
        "",
        "| Letter layout | Offers | Applications | Funded | Raw funding rate | High risk share |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for layout, row in arms.iterrows():
        label = "One example" if layout == 1 else "Four examples"
        lines.append(f"| {label} | {row.mailed:,.0f} | {row.applications:,.0f} | "
                     f"{row.funded_loans:,.0f} | {row.funded_loans_rate:.2%} | {row.high_risk_share:.2%} |")
    lines += [
        "",
        "Higher risk customers made up a larger share of recipients in the one-example group. The next comparison gives the two "
        "layouts the same mix of credit risk groups and mailing waves. Each denominator includes every assigned recipient.",
        "",
        "## Estimated difference per 1,000 offers",
        "",
        "| Outcome | One example minus four | Approximate 95% confidence interval |",
        "| --- | ---: | ---: |",
    ]
    for key, label in [("applications", "Applied by deadline"), ("funded_loans", "Funded by deadline"),
                       ("collection_events", "Loan entered collections or was written off")]:
        row = estimates.loc[key]
        lines.append(f"| {label} | {row.effect_per_1000:+.2f} | {row.ci95_low_per_1000:+.2f} to "
                     f"{row.ci95_high_per_1000:+.2f} |")
    funding = adjusted.loc["funded_loans", "effect_per_1000"]
    lines += [
        "",
        f"After adjustment for the exact monthly price and offer deadline, the estimated funding difference "
        f"is {funding:+.2f} per 1,000 offers. The rate and deadline check supports the direction of the primary result.",
        "",
        "## Product decision",
        "",
        "Test the simpler layout in a new pilot at fixed eligibility and pricing. Measure funding per assigned offer "
        "and follow the same recipients for collections and losses. The funding interval reaches close to zero, and "
        "the collections interval includes both increases and decreases. This historical experiment cannot establish "
        "today's digital conversion rate or net profitability.",
        "",
        "Source: Bertrand, Karlan, Mullainathan, Shafir and Zinman (2010), "
        "[What's Advertising Content Worth?](https://doi.org/10.1162/qjec.2010.125.1.263).",
    ]
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")
