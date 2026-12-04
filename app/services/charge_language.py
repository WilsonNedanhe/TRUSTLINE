"""Present a single, completed calculation in each display language."""
import json
from pathlib import Path

from app.models.charge_schemas import ChargeExplainResponse, ChargeGuidance

COPY = json.loads((Path(__file__).resolve().parents[1] / "data/charge_languages.json").read_text(encoding="utf-8"))


def breakdown_label(label: str, words: dict[str, str]) -> str:
    # Only substitute engine-owned labels. Preserve every rate, amount and rounding identifier.
    for source in ("Fixed fee", "Usage", "Percentage fee", "Tiered transaction charge",
                   "Minimum charge applied", "Capped at maximum charge", "Rounding",
                   "Actual deduction", "Difference (actual - expected)"):
        if label.startswith(source):
            tail = label[len(source):]
            for token in ("up to", "highest tier", " of ", "minute(s)", "transaction(s)"):
                key = token.strip().removesuffix("(s)")
                tail = tail.replace(token, f" {words[key]} " if token == " of " else words[key])
            return words[source] + tail
    return label


def missing_detail(detail: str, words: dict[str, str]) -> str:
    for prefix, key in (("Operator could", "need_operator"), ("Service type", "need_service"),
                        ("Currency", "need_currency"), ("Usage", "need_usage"),
                        ("Transaction amount", "need_transaction"), ("Actual deducted", "need_actual"),
                        ("No active tariff", "unsupported")):
        if detail.startswith(prefix):
            unit = detail.partition("(in ")[2].partition(")")[0]
            return words[key] + (f" ({words.get(unit, unit)})" if unit else "")
    return words["need_details"]


def guidance(result: ChargeExplainResponse, words: dict[str, str], details: dict) -> ChargeGuidance:
    amounts = {key: f"{result.currency} {value}" for key, value in (
        ("actual", result.actual_charge), ("expected", result.expected_charge), ("difference", result.difference))}
    labels = [breakdown_label(line["label"], words) for line in result.calculation_breakdown]
    draft = None
    if result.status == "VERIFIED_CHARGE":
        explanation = words["match"].format(**amounts)
        actions = [words["keep"]]
    elif result.status == "POTENTIAL_DISCREPANCY":
        explanation = words["difference"].format(**amounts)
        actions = [words["check"], words["ask"]]
        parts = [words["complaint"].format(**amounts, operator=result.operator,
                                           service=words.get(result.service_type, result.service_type))]
        for field, key in (("transaction_date", "date"), ("transaction_type", "type"), ("usage_quantity", "Usage")):
            if details.get(field):
                value = details[field]
                if field == "usage_quantity":
                    value = f"{value} {details.get('usage_unit') or ''}".strip()
                parts.append(f"{words[key]}: {value}")
        if result.tariff_source:
            parts.append(f"{words['reference']}: {result.tariff_source} ({result.tariff_effective_date})")
        if result.tariff_verification == "SYNTHETIC_DEMO":
            parts.append(words["demo"])
        parts.extend(f"{label}: {line['amount']}" for label, line in zip(labels, result.calculation_breakdown))
        draft = "\n".join([*parts, words["thanks"]])
    elif result.status == "UNSUPPORTED_TARIFF":
        explanation, actions = words["unsupported"], [words["check"], words["ask"]]
    else:
        explanation = words["offline" if result.analysis_source == "FALLBACK" else "missing"]
        actions = [words["enter"], words["ask"]]
    if result.tariff_verification == "SYNTHETIC_DEMO":
        explanation += " " + words["demo"]
    return ChargeGuidance(explanation=explanation, recommended_actions=actions, complaint_draft=draft,
                          breakdown_labels=labels, disclaimer=words["disclaimer"],
                          missing_information=list(dict.fromkeys(missing_detail(m, words) for m in result.missing_information)))


def localize_charge(result: ChargeExplainResponse, language: str, details: dict) -> ChargeExplainResponse:
    english = ChargeGuidance(**result.model_dump(), breakdown_labels=[x["label"] for x in result.calculation_breakdown])
    variants = {"en": english, **{lang: guidance(result, words, details) for lang, words in COPY.items()}}
    view = variants[language]
    lines = [{**line, "label": label} for line, label in zip(result.calculation_breakdown, view.breakdown_labels, strict=True)]
    return result.model_copy(update={**view.model_dump(exclude={"breakdown_labels"}), "calculation_breakdown": lines,
                                     "language": language, "localized_guidance": variants})

