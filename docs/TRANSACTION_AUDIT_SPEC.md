# Transaction evidence for MCP retrieval

## Reviewer workflow

Given a transaction ID, an authorized reviewer can see which search was attempted (tool name only), when it ran, the observed access decision, whether retrieval completed, and whether an operational trace is available. Pilot on `search_kb` over the normal Streamable HTTP entry point. Cloud adapters load the corpus at startup. A successful search establishes retrieval from that snapshot, not a new cloud API call or delivery to the client.

## Capture and correlation

Implement an opt-in audit writer around tool dispatch. Commit a start event before retrieval and append a completion event before returning success. Use a server-generated transaction ID and a fresh attempt ID per execution. Return the IDs in response metadata without changing the existing tool result schema. Treat client request IDs as untrusted. Group retries only with a verified correlation reference scoped to the same principal. Otherwise give the retry a new transaction ID.

Use a versioned event schema with a unique event ID, UTC timestamp, transaction ID, attempt ID, event type, tool, actor reference and provenance, access decision and source, outcome, and optional result count and trace ID. Allowlist fields and enum values. Keep raw queries, document text, credentials, headers and exception messages out of both stores. Use a verified opaque actor identifier where available. Show “unavailable” for the local demo identity and “not evaluated” when no policy was consulted. Record a denial at the enforcement point only when it can be attributed to a tool attempt. A rejected HTTP Host alone does not establish a denied search.

Keep the existing filtered `rag.search` span for operational diagnostics. Capture its trace ID when available. Audit writes must work with sampling off and with no collector. Construct trace links only against a configured reviewer backend. A trace ID alone does not establish collector receipt.

## Storage and human review

For the single-instance pilot, write append-only events transactionally to SQLite on a dedicated writable volume behind the read-only container filesystem. Enforce unique event IDs for idempotent persistence. Treat multiple concurrent calls as distinct attempts. On a required audit-write failure, return a sanitized service error. Surface a bounded health signal for write failures. An interrupted attempt with no terminal event remains unconfirmed after restart. A client timeout alone establishes neither retrieval failure nor successful delivery.

Serve a consistent read-only snapshot in a separate Datasette instance with reviewer-only access. Include snapshot time, transaction lookup, chronological attempts, recorded outcome, trace availability, and an incomplete-attempts view. Keep the viewer outside the MCP tool surface. The pilot SQLite file is operator-modifiable. Production promotion requires an independently protected archive, agreed retention and access controls, and a tested restore procedure.

## Acceptance evidence for the implementation PR

| Synthetic check | Evidence required |
|---|---|
| Successful search over MCP | Existing client receives its usual result; returned ID opens one completed attempt with matching result count. |
| Denied request at a test policy boundary | Timeline records denial and its source; retrieval invocation count is zero. Identify the policy fixture explicitly. |
| Interruption after start | Fault injection leaves a durable start; after restart the viewer shows an unconfirmed attempt. A correlated retry has a different attempt ID. |
| Sampling and confidentiality | With sampling disabled, the same audit events persist. Sentinel query text, document text, credentials and exception details are absent from the database and exported spans. |
| Writer failure and concurrency | An unavailable writer prevents an audited success response. Concurrent searches have distinct IDs. Replaying an event cannot duplicate it. |
| Reviewer access | Authorized viewer finds the transaction; anonymous access and writes through the viewer are denied. Record a sanitized sample timeline. |

Run the implementation checks on Python 3.12 and 3.15 and the existing container smoke path. Record commit SHA, CI run links and fixture scope in [VALIDATION.md](VALIDATION.md). All feature checks above are proposed. Use a local corpus, SQLite, Datasette, mocked cloud adapters and an in-memory span exporter for pilot acceptance. To control costs, defer live AWS, Azure and GCP connections and external OTLP collector validation to a future phase (date TBD). These checks are outside the pilot merge criteria. Record their status as deferred when reporting coverage.

## References

- [Existing retrieval contract and architecture](../README.md)
- [Existing validation evidence](VALIDATION.md)
- [Datasette plugin walkthrough](https://datasette.io/videos/day-25-building-datasette-plugins)
- [Datasette reviewer access configuration](https://docs.datasette.io/en/latest/authentication.html)
