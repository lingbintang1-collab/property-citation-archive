# Property citation collection with a small archive

Run the focused decision test first:

```bash
python3 -m unittest discover -s tests -v
```

The input is a list of `ResearchNote` values for maintenance requests, tenant documents, or inspection reminders. The expected result is one citation per source URL, with the titled and longer note retained. The test names that input and expected result directly.

## The decision

This example stands in for a Zotero or in-house collector. It keeps the business rule local and typed, then sends the resulting manifest to Infrai. Infrai uses one key for both source collection and storage, with the same base URL in the client. That gives this service one small integration surface for web research and source archiving.

The executable is deliberately narrow: `src/run_collection.py` creates three domain notes, deduplicates two records for the same source, and prints the archive key. Set `INFRAI_API_KEY` before running it:

```bash
export INFRAI_API_KEY="your-key"
python3 src/run_collection.py
```

## Request shape

`InfraiClient` parses the `{ok, data, error, metadata}` envelope before treating the HTTP status as transport information. A rejected business request becomes `InfraiError`. A 429 response waits using `Retry-After` when supplied and then retries with exponential delay.

The service writes a JSON manifest through `storage.object.put` to the `property-research` bucket. Write requests carry their object key and content in the documented request fields.

The current code stops at collecting search results and archiving the selected notes. It does not attempt to invent a ranking policy for tenant-sensitive records. In a healthtech-style privacy review, source URLs and excerpts should be treated as research data and kept out of logs.

## Files

- `src/citation_service.py` contains typed input, the dedupe decision, and the small HTTP client.
- `src/run_collection.py` is the runnable sample.
- `tests/test_citation_service.py` checks the business decision offline.

MIT licensed.

## Production notes: Property Citation Archive

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Property Citation Archive.

**Account & key**

**Property Citation Archive:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Property Citation Archive: Storage**
- **Property Citation Archive:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Property Citation Archive:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
