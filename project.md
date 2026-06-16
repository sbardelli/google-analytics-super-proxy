# Instagram Enrichment — Project Plan & Progress

> **Status:** In progress. This document lives in the repository (committed to
> branch `claude/instagram-enrichment-3ryoe6`) so the plan is no longer trapped
> on a single laptop. Update it as work proceeds.

## Background

The Google Analytics superProxy is a Google App Engine (Python 2.7) app that
lets users publish cached Google Analytics reporting data through public
endpoints. The relevant flow:

1. An `ApiQuery` stores a GA API request URL + refresh interval.
2. A scheduled task fetches the GA response and stores it as an
   `ApiQueryResponse` (`query_helper.FetchApiQueryResponse` /
   `SaveApiQueryResponse`).
3. Public requests hit `public.PublicQueryResponseHandler` ->
   `query_helper.GetPublicEndpointResponse`, which pulls the cached response
   (memcache, then datastore), optionally anonymizes it, then runs a
   **transform** (`controllers/transform/transformers.py`) to render JSON, CSV,
   TSV, or a Google Charts DataTable.

A GA Core Reporting response is a dict shaped like:

```json
{
  "columnHeaders": [{"name": "ga:pagePath", "dataType": "STRING"}, ...],
  "rows": [["/p/abc", "120"], ...],
  "totalsForAllResults": {...}
}
```

## Goal

**Enrich cached Google Analytics responses with Instagram metrics** before they
are served. Each GA row is joined to an Instagram media object on a configurable
GA dimension (the "join column"), and the requested Instagram insight metrics
are appended as new columns. This lets a published superProxy query power a
dashboard that mixes GA traffic data with Instagram engagement (likes,
reach, impressions, etc.) without the client doing two API calls.

The enrichment is exposed as a new response format, `&format=instagram`, so it
slots into the existing transform machinery and caching model with no schema
migration.

## Architecture / where things plug in

| Concern | File | Notes |
|---|---|---|
| Feature config (token, IG account, join column, metrics) | `src/config.py` | New `INSTAGRAM_CONFIG` block |
| Format registration + constants + errors | `src/controllers/util/co.py` | Add `instagram` to `SUPPORTED_FORMATS` |
| Instagram Graph API client (+ memcache) | `src/controllers/util/instagram_helper.py` | urlfetch + memcache, mirrors existing helpers |
| Pure merge logic (GA dict + IG data -> enriched dict) | `src/controllers/transform/enrichers.py` | No GAE deps -> unit-testable |
| Transform that ties helper + enricher together | `src/controllers/transform/transformers.py` | New `TransformInstagram`, wired into `GetTransform` |
| Tests for the pure merge logic | `src/controllers/transform/enrichers_test.py` | Runs without the GAE SDK |

### Why a separate `enrichers.py` (pure) + `instagram_helper.py` (I/O)

Keeping the row-merging logic pure (no network, no GAE imports) means it can be
unit-tested anywhere, including this cloud environment where the GAE SDK and a
live Instagram token are not available. `instagram_helper.py` isolates the
network/caching side so it can be exercised in a real deployment.

## Join model

- `JOIN_COLUMN`: the GA `columnHeaders` name whose cell value identifies the
  Instagram media (e.g. a custom dimension holding the IG media id, or a path
  segment that maps to one). Configurable.
- The enricher builds a lookup of `join value -> {metric: value}` from the
  Instagram data, then for every GA row appends the configured metrics in a
  stable order. Missing values are filled with a configurable default (0).
- New columns are added to `columnHeaders` as `INTEGER` so they flow through the
  existing CSV / TSV / DataTable transforms unchanged.

## Task checklist

- [x] Reconstruct `project.md` in the repo (root cause: work was laptop-only).
- [x] Add `INSTAGRAM_CONFIG` to `config.py`.
- [x] Register `instagram` format + constants in `co.py`.
- [x] Implement pure enrichment merge in `enrichers.py`.
- [x] Implement `instagram_helper.py` Graph API client with memcache caching.
- [x] Add `TransformInstagram` and wire into `GetTransform`.
- [x] Unit tests for the pure merge logic.
- [ ] Manual/integration test against a real Instagram Graph API token (needs a
      deployed env + credentials — cannot be done in this cloud session).
- [ ] Surface the new format in the admin/edit UI labels (inherited from
      `SUPPORTED_FORMATS`, verify rendering).
- [ ] Document setup steps in `README.md`.

## Open questions (resolve before production use)

1. **Join source of truth:** what GA dimension actually carries the Instagram
   media id? Default below assumes a custom dimension; adjust `JOIN_COLUMN`.
2. **Metric set:** which Instagram insight metrics to surface
   (`impressions`, `reach`, `likes`, `comments`, `saved`, ...).
3. **Token lifecycle:** long-lived IG tokens expire (~60 days). Decide on
   refresh strategy; for now the token is read from config.

## Notes

- Target runtime is Python 2.7 (App Engine standard, legacy). All new modules
  keep the existing license header, `__author__` convention, and 2-space
  indentation used throughout the codebase.
</content>
</invoke>
