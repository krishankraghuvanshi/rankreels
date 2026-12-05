# ReelRank architecture and implementation plan

ReelRank starts as a modular monolith. React talks to the FastAPI REST API through a same-origin proxy. FastAPI uses SQLAlchemy with a bounded PostgreSQL connection pool. PostgreSQL is the source of truth for accounts, sessions, the catalog, interactions and recommendation decisions. Redis handles short-lived rate limits first and will cache versioned feed pages later. S3-compatible storage will hold video assets and thumbnails. A separate worker process can use the same backend modules when ingestion or feature computation needs background work.

## Target recommendation flow

```mermaid
flowchart LR
    Uploads[Licensed and first-party uploads] --> Catalog[Moderated catalog]
    Catalog --> Candidates[Candidate retrieval]
    Events[Playback and feedback events] --> Features[Feature extraction]
    Interests[Onboarding interests] --> Features
    Features --> Candidates
    Candidates --> Rank[Ranking and diversity re-ranking]
    Rank --> Feed[Personalized feed]
    Feed --> Events
    Feed --> Impressions[Logged impressions]
    Impressions --> Evaluation[Offline evaluation]
    Events --> Evaluation
```

## Repository layout

| Path | Responsibility |
| --- | --- |
| `frontend/` | React routes, auth state, shared UI and API client |
| `backend/app/` | FastAPI composition, configuration, auth and persistence |
| `backend/migrations/` | Ordered Alembic schema revisions |
| `backend/tests/` | API and infrastructure integration tests |
| `docs/` | Architecture, schema and milestone acceptance criteria |
| `compose.yaml` | Local PostgreSQL, Redis, migrations, API and web services |

## Relational schema

| Milestone | Tables | Constraints and access paths |
| --- | --- | --- |
| 1 | `users`, `interests`, `user_preferences`, `auth_sessions` | Canonical unique emails. Composite preference key. Session UUID and unique refresh digest. User deletion cascades to preferences and sessions. |
| 1 | `creators`, `video_categories`, `videos`, `tags`, `video_tags` | Unique creator account, category slug, tag slug and media key. Composite tag membership. Index on moderation state and publish time, plus creator and category lookups. Source, license and attribution remain with the record. |
| 2 | `saved_videos`, `follows` | Composite keys enforce unique memberships. Creator-owned videos enter moderation before publication. |
| 3 | `user_interactions`, `feed_impressions` | Unique event IDs for idempotency. Typed duration, completion and timestamps. Index user plus occurrence time and video plus occurrence time. Store optional auxiliary metadata separately from hot query columns. Store session, rank and request identifiers on impressions. |
| 4 | `recommendation_events`, `user_embeddings`, `video_embeddings` | Record feed request, model and candidate provenance. Key embeddings by entity and model version. |

## Milestone 1 acceptance

A fresh Compose stack applies the schema before the API starts. Readiness checks validate PostgreSQL and Redis. Users can register, log in, reload to renew a session, log out, edit their profile and set onboarding interests. Passwords use Argon2id. Access JWTs expire quickly and are bound to revocable database sessions. Opaque refresh tokens rotate under a session lock, are stored as hashes and use an HttpOnly cookie. Cookie-backed writes require the configured browser origin. Redis rate limits authentication traffic. Alembic upgrades and downgrades and the browser-account lifecycle have automated coverage.

## Sequence after the foundation

1. **Video platform.** Implement creator and admin authorization, size and media type checks, private object storage, catalog search and moderation. Gate seed ingestion on documented redistribution rights, validate the import manifest and expand toward 500–1,000 licensed records as assets become available. Deliver a responsive, paginated autoplay feed and Explore, Search, Saved and Admin pages.
2. **Event tracking.** Capture played intervals using the media element, deduplicate by client-generated event ID and store acknowledged batches transactionally. Add retryable background feature extraction, search events and data export/deletion for newly introduced records.
3. **Recommendations.** Generate interest and content vectors, retrieve from content, trending and recent sources, and merge candidates. Start with cosine scoring and add a FAISS index when catalog size and benchmarks justify it. Rank using engagement quality and preference features, then diversify across categories and creators while penalizing skips and repeated exposures. Serve a cold-start feed from licensed catalog metadata alone.
4. **Advanced ML.** Add implicit matrix factorization once interaction density supports it. Train LightGBM on timestamped exposures and meaningful labels. Compare random, popularity, content, collaborative and hybrid methods on chronological splits. Report Recall, Precision, NDCG, MAP, Hit Rate, coverage, diversity, novelty and cold-start results. Add a PyTorch two-tower model after baseline comparisons establish a reason to invest.
5. **Production engineering.** Add cache invalidation keyed by preference and model versions, structured logs, Prometheus and Grafana, recommendation analytics, and Locust scenarios. Record throughput, p50/p95/p99, error rate, feed-generation latency and concurrent capacity at multiple measured load levels. Expand CI and document deploy and rollback procedures.

Keep PostgreSQL transactions and an outbox as the initial source of durable background work. Consider dedicated workers when media processing or feature computation affects API latency. Consider Kafka or Redpanda when outbox throughput, retention or independent consumers justify the operational cost. Separate recommendation serving when it requires an independent deployment cadence or resource profile.
