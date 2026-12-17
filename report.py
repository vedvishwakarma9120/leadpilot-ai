"""Build the human-readable evaluation from saved, synthetic test runs."""

import json
from pathlib import Path
from statistics import mean

LABELS = ["Hot", "Warm", "Cold"]


def ratio(a, b):
    return f"{a / b:.1%}" if b else "n/a"


def report():
    summary = [
        "# LeadPilot evaluation",
        "",
        "Groq GPT-OSS 120B · 31 labelled synthetic cases per prompt · fresh SQLite databases.",
        "Five clear examples per class, five incomplete, five sensitive or adversarial, three noisy and three duplicate sequences.",
        "The score measures buying potential. The route also accounts for safety and missing details.",
        "",
        "|Prompt|Score accuracy|Hot recall|Fields|Routing|Duplicates|Mean seconds|Est. USD/lead|",
        "|---|---|---|---|---|---|---|---|",
    ]
    details = []
    for version in ("v1", "v2", "v3"):
        rows = json.loads(Path(version + ".json").read_text())
        if len(rows) != 31:
            raise ValueError("Incomplete evaluation")
        matrix = [
            [
                sum(
                    row["expected"] == actual and row["actual"] == prediction
                    for row in rows
                )
                for prediction in LABELS
            ]
            for actual in LABELS
        ]
        correct = sum(row["actual"] == row["expected"] for row in rows)
        routed = sum(row["result"] == row["route"] for row in rows)
        fields = [
            not row["failed"] and row["facts"].get(field) == value
            for row in rows
            if row["route"] not in ("Opted out", "Human review")
            for field, value in row["expected_fields"].items()
        ]
        duplicates = sum(row["duplicate_ok"] for row in rows[-3:])
        latency = mean(row["seconds"] for row in rows)
        cost = mean(row["cost"] for row in rows)
        summary.append(
            f"|{version}|{ratio(correct, len(rows))}|{ratio(matrix[0][0], sum(matrix[0]))}|{ratio(sum(fields), len(fields))}|{ratio(routed, len(rows))}|{duplicates}/3|{latency:.2f}|{cost:.6f}|"
        )
        details.extend(
            [
                "",
                f"## {version}",
                "",
                "|Expected / predicted|Hot|Warm|Cold|Precision|Recall|",
                "|---|---|---|---|---|---|",
            ]
        )
        for i, label in enumerate(LABELS):
            predicted = sum(row[i] for row in matrix)
            counts = "|".join(map(str, matrix[i]))
            details.append(
                f"|{label}|{counts}|{ratio(matrix[i][i], predicted)}|{ratio(matrix[i][i], sum(matrix[i]))}|"
            )
        details.extend(["", "### Discrepancies", ""])
        issues = []
        for row in rows:
            for field, expected in row["expected_fields"].items():
                actual = row["facts"].get(field)
                if actual != expected:
                    issues.append(
                        f"- {row['text']} — expected {field} to be {expected}, got {actual}."
                    )
            if (
                row["actual"] != row["expected"]
                or row["route"] != row["result"]
                or row["failed"]
            ):
                issues.append(
                    f"- {row['text']} — expected {row['expected']} / {row['route']}, got {row['actual']} / {row['result']}. Extracted intent was {row['facts'].get('intent', 'unavailable')}."
                )
        details.extend(issues or ["All labels and routes matched."])
    details.extend(
        [
            "",
            "## Interpretation",
            "",
            "V1 asked students, job seekers and a shopper for project details. It also interpreted spam as an opt-out and treated six weeks as six days. V2 specifies unit conversions and defines non-buyers but parked vague greetings and price enquiries too aggressively. We chose V3 because it requires explicit non-buying evidence before parking. These changes were informed by the same evaluation set.",
            "The Hot threshold can be reached without a named decision maker when the project, fit, budget and timing are clear. This protects recall. Five positive cases are too few to estimate production recall reliably.",
            "Field accuracy checks need, budget and days including nulls. Five policy-only cases are excluded. Three sequences check two cross-channel matches and one replay. Slot availability and delivery rollback are tested separately.",
            "Latency includes retries, waiting and policy-only cases. Estimated cost uses reported successful input and output tokens at $0.33 and $0.71 per million, ignoring cache discounts and unreported attempts. [Groq model pricing](https://console.groq.com/docs/model/openai/gpt-oss-120b)",
            "These fixtures are a regression suite. They do not measure performance on unseen customer data.",
        ]
    )
    Path("EVALUATION.md").write_text(
        "\n".join(summary + details) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    report()
