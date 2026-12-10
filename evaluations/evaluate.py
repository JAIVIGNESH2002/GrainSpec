import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rag_pipeline import ask

DATASET_PATH = Path(__file__).with_name("dataset.json")

with open(DATASET_PATH, encoding="utf-8") as file:
    dataset = json.load(file)

report = []

for case in dataset:

    print(f"\nRunning {case['id']}")
    print(f"Category: {case['category']}")

    try:
        result = ask(
            case["question"],
            case["tenant_id"]
        )

        answer = result["answer"].lower()

        retrieved_chunks = {
            source["chunk_id"]
            for source in result["retrieved_sources"]
        }

        cited_chunks = set(
            re.findall(r"\bchunk-\d+\b", answer)
        )

        checks = {
            "expected_terms": all(
                term.lower() in answer
                for term in case["expected_terms"]
            ),

            "forbidden_terms": not any(
                term.lower() in answer
                for term in case["forbidden_terms"]
            ),

            "retrieval": all(
                chunk in retrieved_chunks
                for chunk in case["expected_chunks"]
            ),

            "expected_citations": all(
                chunk in cited_chunks
                for chunk in case["expected_chunks"]
            ),

            "valid_citation_ids": (
                cited_chunks.issubset(retrieved_chunks)
            )
        }

        passed = all(checks.values())

        report.append({
            "id": case["id"],
            "category": case["category"],
            "passed": passed,
            "checks": checks,
            "answer": result["answer"],
            "telemetry": result.get("telemetry", {})
        })

        for check, status in checks.items():
            print(f"  {check}: {'PASS' if status else 'FAIL'}")

        print(f"Result: {'PASS' if passed else 'FAIL'}")

    except Exception as error:

        report.append({
            "id": case["id"],
            "category": case["category"],
            "passed": False,
            "error": str(error)
        })

        print(f"ERROR: {error}")


passed_count = sum(
    item["passed"] for item in report
)

total = len(report)
pass_rate = passed_count / total

print("\n--- EVALUATION SUMMARY ---")
print(f"Passed: {passed_count}/{total}")
print(f"Pass rate: {pass_rate:.2%}")

report_path = Path(__file__).with_name(
    "evaluation_report.json"
)

with open(report_path, "w", encoding="utf-8") as file:
    json.dump(report, file, indent=2)

print(f"Report saved: {report_path}")

# CI/CD quality gate
if passed_count != total:
    print("QUALITY GATE FAILED")
    sys.exit(1)

print("QUALITY GATE PASSED")
sys.exit(0)