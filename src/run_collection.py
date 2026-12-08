import json
import sys

from citation_service import InfraiClient, ResearchNote, collect_and_archive


def main() -> None:
    notes = [
        ResearchNote("building-17", "maintenance", "Boiler inspection due in October.", "https://example.org/boiler", "Boiler schedule"),
        ResearchNote("building-17", "inspection", "Boiler inspection due in October.", "https://example.org/boiler"),
        ResearchNote("building-17", "tenant_document", "Lease renewal checklist.", "https://example.org/lease", "Lease checklist"),
    ]
    result = collect_and_archive(InfraiClient(), notes)
    print(json.dumps({"citation_count": result["citation_count"], "archive_key": result["archive_key"]}))


if __name__ == "__main__":
    sys.exit(main())
