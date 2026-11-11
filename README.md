# Papilio Downloader

An independent Telegram media downloader: send one supported public link and
receive complete files in the chat.

Deployment checked on **2026-11-11**, application release
`6b142af9225ea57306884269a177a0f8e72ed3a6`: downloads require membership in
**@porteghal_net**. Real Telegram membership and all six HTTP admission denials
were checked; no test download job or Telegram message was created. All seven
application processes run this release with zero restarts, readiness is healthy,
and all six queue consumers were connected with no waiting/unacknowledged work.

## Current slice

- Downloads can require membership in **@porteghal_net** with
  `downloader.required_download_channel: "@porteghal_net"`. The bot must be a
  channel administrator. The API checks membership before admission, quota
  reservation or publication, including library replays and personal/shared
  playlists. Unknown checks deny admission with a retry action; they never
  become membership evidence. Already accepted work continues normally.
  The bot offers a channel link and a fresh membership check. Membership calls
  have bounded concurrency/timeouts and share an internal HTTP connection pool.
- Confirmed Telegram references have an independent admission allowance from
  fresh transfers: `queue_capacity` bounds each group, while the per-owner limit
  applies across both. Ownership, bot identity, profile, expiry and positive
  delivery/provenance checks still decide reference eligibility. A public URL
  hint alone cannot enter the fast group. Both groups retain the existing worker,
  upload and heavy-extractor concurrency; this does not promise immediate
  handling of a thousand distinct fresh downloads on the current 2 GB host.
  The isolated native HTTP/MySQL burst test processed 1,000 admission attempts
  at concurrency 16 in 9.14 seconds (p95 159 ms); 20 fresh jobs were admitted
  and 980 promptly reported busy. This measures admission only, with controlled
  membership and no media transfer or Telegram send. The full isolated suite
  passed 679 tests with one optional broker-restart skip; a separate 34-test
  bot regression run also passed. Formatting, Ruff and Pyright passed.
- Public HTTP(S) direct-file links, up to **2 GB** with the deployed local Telegram Bot API; cloud mode defaults to 50 MB.
  A complete 10-minute-35-second public video was verified on the deployment
  host on 2026-10-12: its 11,854,670-byte source became a verified
  11,854,557-byte MP4 with H.264/AAC and a 634.713-second duration after
  normalization. This source-file test does not prove a live Telegram upload.
- Instagram public photos, videos and carousels, and SoundCloud tracks through a bounded yt-dlp
  adapter. Complete downloads were verified locally and on the deployment host
  for a reel, a three-video post and a full SoundCloud track.
- Twitter/X images and videos, Pinterest original images, TikTok videos and
  RadioJavan audio/video have also completed normal downloads and Telegram
  delivery on the deployment server. The verification table below records
  individual files and ordered image/video collections.
- Audio files are normalized to **MP3**; videos to **MP4** with H.264/AAC when
  audio exists. FFmpeg converts codecs when needed, verifies full duration, and
  rejects oversized output. Media collections contain normalized members.
  Telegram uses its native audio/video player. Collections send separate files
  in source order; other directly linked files remain documents. Compatible source formats are preferred to avoid reencoding video.
- Spotify track, album and public playlist links resolve complete metadata and find
  full recordings. SoundCloud is the default source on the server. YouTube
  fallback is opt-in after that network has passed live verification. Title, artist, duration and version
  must match; previews, covers and arbitrary first search results are rejected.
  One complete 213-second alternative recording was verified as MP3 on the
  deployment host, with its actual source retained internally. No Spotify Premium
  account or paid downloader API was used.
- YouTube extraction uses a pinned Deno runtime with its supported jitless
  mode. The worker uses bounded, configurable task concurrency. Authenticated downloads run directly
  on the deployment server; the desktop helper is disabled in the current
  deployment. Cookie material remains encrypted in the independent source_auth
  capability. The short and ten-minute server samples below passed full
  download and Telegram delivery; this does not promise every public link works
  or that a login session never expires.
- Available public captions, creator details, engagement counts and provider-specific facts are retained with each file and collection member. Video covers and audio artwork accompany native Telegram media; a styled button opens complete owner-checked metadata pages. Cached media retains its metadata snapshot.
- Each request has an editable status card with whole-download progress,
  collection counts, refresh and cancellation. The Persian interface includes
  photo-based home/about/help/history screens, a quota meter, consistent Persian
  labels and the supplied artwork. Photo menus navigate in place; live download
  cards remain separate. An optional 2.5-second video sticker uses the supplied
  mascot artwork. Profile photo, short introduction and command menu are managed
  through the dedicated bot’s native Telegram API.
- Progress survives process restarts in MySQL. Known byte totals produce a
  byte-weighted collection percentage; otherwise collections use an explicitly
  labelled item-based percentage. A file with unknown length shows received
  bytes until its total becomes known. Completion requires file verification.
  HLS streams with known fragment counts show explicitly labelled part progress
  even when byte totals are unavailable. Changed cards refresh roughly every two
  seconds while data arrives; throttled changes are retained and reread from the
  backend. Verified 100% remains visible during sending and after completion.
  Progress edits are bounded and processed separately from transfer callbacks,
  so a slow Telegram edit does not hold up the download.
- Format selection chooses a complete video/audio combination within the
  transfer budget when size estimates permit; actual byte limits still apply.
  Videos are never shortened to fit. A download percentage is not an upload
  percentage or proof of Telegram delivery.
- Durable, idempotent admission and leased jobs in MySQL.
- Free 5 GB per anchored 30-day period for non-Spotify downloads. Spotify music
  is exempt; other transfers use atomic reservation and receipt-based consumption.
- Public-address checks at URL validation, DNS resolution and redirects;
  streaming limits, complete-length checks and SHA-256 artifact verification.
- Unknown Telegram sends retain their artifact and quota hold and are never
  automatically repeated. Administrative reconciliation is not implemented yet.

Non-Spotify multi-item sources are delivered as separate files in extractor order,
with at most 50 items and the configured total byte budget. Delivery begins after the bounded collection
has finished downloading and verifying. No artificial delay is added between
member sends. Larger collections fail explicitly rather than being truncated.
Each member has a durable intent and an independent Telegram receipt. Confirmed
bytes are charged atomically with that receipt; a known partial failure releases
unused reservation, while an uncertain send holds the unconfirmed remainder and
stops subsequent members. Interrupted sending intents are never resent automatically.
The card separately reports downloaded members and confirmed sent members.
An extractor-owned archive can be used privately for staging; it is not sent for
collections. Direct links to ZIP documents are ordinary file downloads.

This is a test slice. Spotify originals and Instagram photo-only collections, resumable transfers,
paid subscriptions, automatic unknown-send reconciliation and source benchmarks
are pending. An ordinary website page is not treated as a downloadable file.

Public HTTP(S) video pages and short links are accepted for a bounded download
attempt, including links without a filename extension. HTTP redirects are
followed through the existing public-network checks; known destinations use
their source adapter and other pages/manifests use yt-dlp extraction. Bare
domains, internationalized domains and URL fragments are accepted as well.
An HTTP 403 refusing the plain file client is handed to the bounded extractor
before any file bytes are read, regardless of the refusal's Content-Type.
Other non-200 responses still fail explicitly; network/integrity failures never
trigger an extra transfer.
Acceptance does not guarantee that a page contains downloadable media. DRM,
login requirements, unsupported players and unavailable sources still return
typed failures after the attempt; private network destinations remain blocked.

Source failures additionally emit a bounded operational diagnostic: source-operation UUID,
direct-response/handoff or extractor stage, a fixed reason category and, when
available, HTTP status. Wrapped yt-dlp errors are inspected inside the isolated
child; only these allowlisted fields cross into logs. URLs, upstream messages,
response bodies, headers and credentials are omitted. This does not alter retry,
admission, delivery or public error-code behavior, and cannot explain failures
recorded before the diagnostic was installed. Verification: 488 tests outside
the database integration suite passed, including controlled HTTP handoffs,
wrapped HTTP errors and child-to-parent diagnostic privacy; Ruff/Pyright passed.

The optional `deploy/compose.unknown-warp.yml` adds an isolated WARP network
sidecar and a standalone unknown-page engine. Only unknown pages/manifests and
HTTP 403 handoffs select it; ordinary direct files try their existing route
first, and recognized providers/redirects keep their configured adapters. The
worker retains its application heavy semaphore across remote extraction and
artifact reception. A configured engine outage never falls back to local
extraction. No paid WARP license, Worker, browser service or third-party proxy
is configured by this integration.

The engine has no database, bot, object-store or provider-session configuration.
It exposes only authenticated Unix IPC with a separate key. Its unprivileged
process shares only WARP's network namespace. Existing URL/DNS/socket checks
remain active; a UID-specific firewall permits its network traffic only through
the WARP interface, including public DNS. Missing/stale WARP readiness returns an
unavailable result; a disconnected tunnel cannot leak a direct transfer. WARP
control privileges apply only to the sidecar, never the host or application
workers. The engine uses a dedicated disk workspace and a 512 MiB memory cap;
the native WARP daemon has a writable container filesystem for DNS configuration,
while the application engine remains read-only outside its dedicated scratch.
WARP has a separate 256 MiB cap and bounded logs. The configured per-file byte
limit and deadline are inherited from the worker, including larger local Bot
API limits. A single extraction bounds active scratch to twice that byte limit,
checks free disk throughout, and removes temporary output after streaming.
An exclusive workspace lock and explicit scratch marker allow stale source-only
attempts to be cleared at startup without touching worker delivery artifacts.
These are configuration limits, not a claim of measured source peak usage.

The standalone engine uses a separate stdlib HTTP transport beneath yt-dlp.
Existing provider children keep their original transport. The new transport
preserves signed request paths, anonymous session cookies and range requests,
validates every redirect and uses the existing public DNS/socket fence. HTTPS
certificate verification stays enabled; no additional proxy is accepted.
Connections close with their responses, including cancellation and refusal.
Responses are bounded by the configured file budget; whole-page/API reads also
have an 8 MiB bound. Requests require identity encoding and explicitly fail if
the upstream sends compressed data anyway. No browser or new dependency is
required. A source-only server probe of a previously refused input downloaded
88,074,445 bytes with verified integrity through the existing full WARP tunnel
in 28.06 seconds; no private content was displayed or Telegram media sent, and
the temporary file was removed. This is an individual probe, not a benchmark.

To opt in, provision `/opt/papilio-downloader/unknown-engine/socket` and
`/opt/papilio-downloader/unknown-engine/artifacts` as
`10001:10001`, with socket-directory mode `0770` and artifact-directory mode
`0700`. Copy `deploy/unknown-engine.config.yml.sample` to the
ignored `unknown-engine.config.yml`, provide a new random service key, and set
the worker's matching `downloader.unknown_engine_key` and
`downloader.unknown_engine_socket: /run/unknown-engine/engine.sock`. Include this
override **after** the local Bot API and capacity overrides for every Compose
operation. Build `deploy/warp/Dockerfile` separately from a committed-source
archive, tag it with its verified Git release, and set `PD_WARP_RELEASE` to that
tag. Its image version is independent of `PD_RELEASE`; ordinary backend updates
do not rebuild or recreate the network sidecar. Start and verify the sidecar and
engine before enabling worker routing. Recreate the engine if the sidecar's
network namespace is replaced.
`PD_UNKNOWN_ENGINE_RELEASE` can pin the helper independently as well; when
unset it follows `PD_RELEASE`. Keep its configuration's `release` consistent
with its actual image.
Disable worker routing before stopping/removing the standalone services. Tunnel
connectivity does not guarantee that an arbitrary site's video is extractable.

Inputs outside the recognized source families are temporary: they do not create
new Arvan archives, even when a short link resolves to a recognized platform.
After a confirmed send, their local artifacts are removed. Uncertain sends keep
their artifacts and are never automatically repeated. Existing remote objects
are not deleted by this policy. Recognized platform aliases retain their current
archive behavior. A combined playlist artifact containing an unknown-source
member also stays temporary; independently transferred known members retain
their archive policy.

Latest isolated verification: **650 passed, two optional skips**, followed by
26 focused checks; Ruff and Pyright passed. The suite used an isolated MySQL database with controlled source,
Telegram and object-store boundaries. It covers both delivery pipelines, archive
recovery, uncertain sends, missing-file integrity and the existing quota and
ownership regressions. The optional load and broker-restart probes were skipped.
The live unknown-page helper downloaded the public MDN flower video
(1,130,940 bytes) with verified integrity in 21.54 seconds. The disconnected
tunnel blocked public connections and made helper readiness return 503;
reconnection restored a verified WARP connection. These probes sent no Telegram
media. The previous transport's user-authorized private source test returned
HTTP 403 through the full-tunnel extractor; no private URL, response body or
media metadata was displayed. Connectivity and this public control do not prove
arbitrary-site support.

Before the transport change, a disposable WARP SOCKS5 status probe returned 200
for the private input, but the bounded extractor through that route still
returned 403. Repeating its initial request with default and application
User-Agent headers also returned 403. The disposable services and output were
removed; no production SOCKS fallback was enabled. A page's 200 response is not
download evidence, and these observations do not establish a geographic block.

Latest verified application runtime:
`89b5642b4771768f7296f9719a9a092725c99b53`; independently pinned WARP image:
`666a11635791be8e24584bb606ca017caeab5921`; independently pinned unknown-page
helper and Compose override: `47fbba2910e2af2ec9d06efde0a93aa8318797e6`.
The cleanup cutover drained accepted work and updated seven application roles;
the WARP and helper containers retained their IDs/images.
Schema remains `k1f793d64c02`. All nine application/network roles are
running with zero restart/OOM and configured health checks pass. Six Rabbit
lanes have six consumers and no pending/unacknowledged work. Installed source
fingerprints, native worker routing, shared heavy-slot identity and contract
parity were checked. Host task, upload and heavy-extractor limits are unchanged.

The earlier helper-rollout probes used the existing worker's authenticated Unix client
against the new helper. The public control with profile `v480` produced 316,684
verified bytes in 24.56 seconds; the authorized private source produced
88,074,445 verified bytes in 52.09 seconds. Both temporary outputs were removed,
with no Telegram send or private content displayed. Helper peak memory was
381,116,416 bytes within its 512 MiB cap; host available memory stayed above
319,324,160 bytes, with no OOM or memory-limit events. This validates this source
and the existing IPC contract, not arbitrary providers or worst-case 2 GB jobs.

No uncertain Telegram send was retried.

## Artifact cleanup

Active attempts hold shared kernel file locks across source preparation,
cache restoration, collection staging, recognition and Telegram delivery.
Worker-launched extractor children hold their own leases, including after a
worker exits. Cleanup and archive discovery skip a busy attempt; scheduler
deletion acquires an exclusive nonblocking lock and rechecks download/recognition
retention before touching the file. A stale scheduler snapshot, old directory
timestamp or expired database lease cannot authorize deleting an active writer.
Database errors fail closed, and cancellation waits for pending deletion work.
Unknown Telegram sends remain retained. Completed temporary artifacts still
clean up after confirmed sends, and abandoned attempts remain reclaimable.

The existing artifact paths and five-minute cleanup grace remain compatible.
`.artifact-locks/` contains at most 256 persistent lock files; they must not be
unlinked while the application runs. Hash collisions only postpone cleanup.
The updated transient-workspace implementation also refuses to clear a leased
child workspace; the standalone helper remains independently pinned above.
No schema, dependency, quota or host concurrency limit changed.
Verification: the full isolated suite passed 650 tests with two optional skips;
26 subsequent focused tests also passed, including two added cancellation and
unknown-send cases. Cross-process writer/cleaner races and native worker,
delivery and MySQL retention behavior are covered. Ruff/Pyright passed.

On the deployed artifact volume, a controlled writer and a cleaner in separate
containers verified exclusion with old timestamps and an empty protection
snapshot: zero of four fixture entries were deleted while the writer held its
lease, and all four were reclaimed after release. Fixtures were removed; no
user media or Telegram sends were involved. Existing uncertain-send artifact
metadata matched before and after the cutover. Installed source fingerprints,
native DI, shared lease/heavy-slot instances and API/gateway wire parity passed.
All nine roles were running without restart/OOM, with six queue consumers.

## Platform search

Platform-search verification runtime (2026-10-26):
`12acc4a96197e9378cebf41299f2418b51a9543c`, unchanged schema
`k1f793d64c02`. All seven roles are healthy, with zero restarts/OOM and one
consumer per configured task lane. The existing capacity/upload/heavy-transfer
limits remain unchanged.

Five real SoundCloud API phrases returned five covered, titled hits each:
Tycho, Emancipator, a Persian phrase, Bonobo and Forss Flickermood. Native
continuation returned distinct results beyond the first ten, cached-repeat
identity held, public selection worked and restricted selection returned the
explicit typed failure. Observed API times were 0.408–0.703 s after the first
3.188 s request; the cached repeat was 19 ms. These individual measurements are
not load percentiles and exclude Telegram typing debounce/rendering.

A real search selection completed a new Telegram delivery of
`Flickermood.mp3` (5,135,338 bytes) in 8.604 s with a positive persisted Telegram
message receipt. Earlier uncached delivery of the same source took 22.760 s;
this is not an isolated network download benchmark. The actual gateway image
against the current API generated five titled SoundCloud articles/covers, a
large selected preview and a restricted-result label. That controller check used
a Telegram answer double; a separate real `getMe` confirmed inline is enabled.
Owner visual confirmation for SoundCloud is pending. No new announcement was
sent during this repair.

Full correction suite: 521 passed, two optional skips; the final idle-lifetime
adjustment passed 20 focused tests, Ruff and Pyright. The 130-second readiness check preserved the same child and returned five
covered results for a fresh SoundCloud phrase in 3.437 s. This confirms ready
process retention, not a universal subsecond latency guarantee.


SoundCloud catalogue correction (2026-10-26, deployed; see current runtime above): post-deployment
checks of warm-child release `7f854f3` still found source errors for Tycho and
Emancipator and inconsistent latency. Those checks did not establish a healthy
SoundCloud feature. Search was invoking the pinned media-format helper for every
hit; its geo/DRM policy may reject a blocked track even during flat extraction,
which failed the entire search page. Catalogue mapping now reads metadata only.
Blocked, preview-only and exclusively DRM-format hits remain visible with a lock
label and cannot be selected for download. No media restrictions are bypassed.

SoundCloud requests now fetch ten source hits at a time with the provider's real
continuation, instead of fetching fifty before showing the first five. This is a
page-size change, not a total-result cap. Public user/track/artwork/duration fields
are retained. New snapshots use cache version `search.v5`; no database migration.
A real isolated server check returned ten covered SoundCloud hits for each of
Tycho, Emancipator, a Persian phrase, Bonobo and Forss in 0.433–1.557 s with no
page failures; restricted items were explicitly flagged. YouTube and Pinterest
also passed that same check. Subsequent deployed API/pagination/delivery checks are recorded above.


SoundCloud verification and search-engine optimization (2026-10-26;
first warm-child release deployed as `7f854f3`, see correction above): five real API queries (English/Persian) returned five covered hits each;
selection and the boundary from result 50 into the native continuation succeeded.
Cold API latency was 5.737–11.469 s, which is unsuitable for responsive typeahead.
The engine now prewarms and reuses one isolated anonymous metadata child, retaining
public HTTP connections/imports; it recycles after 128 responses or shutdown.
Each request retains its wall deadline, bounded input/output, public-socket
boundary and CPU budget. Timeout/cancellation kills and reaps the process before
a new request; shutdown closes it. No worker/extractor/upload capacity is raised.

A real isolated server probe returned 50 SoundCloud hits per query in
1.747–2.370 s, 20 YouTube hits in 0.578 s and 18 Pinterest hits in 1.648 s;
child prewarm was 3.392 s before requests. Container peak was 142,094,336 bytes
within its existing 192 MiB budget. These are source probes, not load percentiles
or Telegram rendering times; deployed API verification follows rollout.

A selected SoundCloud result, Forss / Flickermood, completed delivery as a
5,135,338-byte MP3 in 22.760 s. Another search result, Bonobo / Cycles, failed:
the pinned extractor identified DRM. A successful catalogue query does not prove
every listed track is downloadable; DRM restrictions are not bypassed.

Spotify search remains unavailable without developer access. Actual server
probes found the public web shell contains no initial results, while anonymous
Web API search returned HTTP 403; the embed page did not grant usable search
access. The official Web API [requires authorization](https://developer.spotify.com/documentation/web-api/concepts/api-calls). No unrelated-platform
results, previews or cached local catalogue are advertised as native Spotify
search; existing Spotify download workflows are unchanged.


A real inline attempt on 2026-10-26 exposed a deployment defect in the earlier
cover release: the API had the new `cover_url` contract but the gateway overlay
image retained the older installed contracts. API health and artwork probes did
not catch that renderer failure. The gateway builder now overlays the shared
contracts as well as gateway code. Release verification must compare the actual
contract sources in both images and run the new gateway image against the real
API before cutover; source-tree tests alone are insufficient.

The repaired renderer uses native inline photo results for compatible JPEG
covers (with article thumbnails retained for other image formats). Selection
still sends the owner-bound text/deep link into the existing quality flow,
rather than accidentally downloading the cover. The selected message requests a
large image preview above its text. Layout remains controlled by Telegram.
YouTube uses its native anonymous default search context first, with one bounded
fresh-context fallback that retains continuation. SoundCloud's native public
client-id cache lives in the search container's bounded temporary filesystem,
so a new phrase does not repeat homepage/JS bootstrap. No account session or
worker concurrency increase is involved. New local regression: 517 passed, two
optional checks skipped; Ruff and Pyright passed. The repair was deployed on
2026-10-26 as `cc948ba9aba14965be43d6c604ccbbcb69651f66`. Both built
images passed an installed-contract checksum comparison; the new gateway image
returned five covered results against the real API using a Telegram answer test
double before cutover. All seven roles were healthy, with no restarts/OOM and
one consumer per configured task lane. Live API checks returned five covered
results per provider; bounded public-network reads confirmed JPEG bodies for all
three providers. These checks still require a real Telegram client query to
confirm inline rendering; no public announcement has been sent.

Measured API latency on this shared host: repeated YouTube query 12 ms; next
page 40 ms; uncached YouTube queries 2.795–8.974 s; Pinterest 2.832–2.951 s;
uncached SoundCloud 9.658–10.566 s. A cached SoundCloud phrase took 38 ms.
These are individual real-source probes, not load-test percentiles or client
rendering times; cold search remains slower than desired. The 600 ms typing
debounce and Telegram delivery/rendering time are additional.


Search result snapshots now include an optional validated public CDN cover URL.
The YouTube/SoundCloud extractors retain the thumbnail already returned in search
metadata; Pinterest retains its original image/poster. No per-result metadata or
image-download request is added on the server. Telegram inline articles use the
cover as their native thumbnail, with creator and duration in the description.
Untrusted/non-HTTPS image hosts are omitted. The optional field is stored in the
existing JSON snapshot; no schema revision is required. The search cache key is
versioned so earlier snapshots without artwork are not reused as new results.
Current code verification: 513 passed, two optional checks skipped, Ruff/Pyright
passed. Live verification on application release
`a0ebca51b5b94bc4d4fd91180f879dbb64e3b8f4`: all five returned hits for each
of YouTube, SoundCloud and Pinterest retained covers. One image per provider was
fetched through the isolated public-socket boundary with a bounded range read;
all three returned valid image bodies (WebP/JPEG, HTTP 200/206). All seven roles
were healthy with zero restarts/OOM. This proves metadata/image retrieval, not a
real Telegram inline session. After the initial activation report on 2026-10-25, local and cloud `getMe`
returned false. On 2026-10-26 both returned `supports_inline_queries=true` for
`@amu_downloader_bot`. Accepted jobs and transport queues were drained before
restarting the gateway to refresh its startup capability. All seven roles were
then checked healthy. Owner-only native inline launcher buttons were delivered;
a real client query/rendering confirmation is still pending. No public
announcement was sent.

The Telegram gateway also implements inline typeahead with a 600 ms debounce,
latest-query fencing, at most three concurrent backend lookups, personal Telegram
result caching and owner-bound pagination/deep links. Selection uses the existing
quality menu; it does not start a download or bypass admission. This requires
`/setinline` in BotFather. On 2026-10-25 the owner first lacked BotFather access, then reported enabling
inline. Subsequent local and cloud `getMe.supports_inline_queries` checks still
returned false on that date. On 2026-10-26 both APIs confirmed activation and
the gateway was reloaded after an idle-work cutover. The source picker now opens
native inline input; legacy source callbacks redirect to that picker. Polling accepts `inline_query`;
the live router and inline picker buttons activate only when Telegram reports
support on bot startup. No inline-feedback setting is required.

The home menu, source picker and result cards were redesigned together. Result
buttons carry titles; direct-link and collection flows retain their existing
callbacks. A user-approved broadcast is pending; no announcement has been sent.
Pre-deployment verification: 511 tests passed, two optional checks skipped;
Ruff and Pyright passed. Native DB/HTTP/Telegram-update-shape checks cover inline
selection through the ordinary quality flow and rejection by a different owner.
Typing races, cancellation cleanup and capacity rejection were also tested.
These checks do not prove an actual Telegram inline session.

`/search` provides native YouTube, SoundCloud and Pinterest results without a
user-supplied API key. Select a platform, enter a phrase, browse five results per
screen, then choose a result and its download quality. Platform order is retained;
no synthetic relevance scores or sample results are inserted. Spotify and TikTok
search are not enabled: the tested free search endpoints returned HTTP 403 on
this deployment network. Their existing link download paths remain independent.
The earlier music recognition/lyrics/discovery UI remains retired.

Search metadata runs in a separate private `search-engine` process on port 8092
with no host publication, one isolated child at a time, a 12-second deadline and
a 192 MiB container limit. It does not acquire the transfer extractor semaphore,
download media, hold database transactions during network calls or patch API/bot
network sockets. Only the child installs the public-address socket boundary.
The pinned integrations are yt-dlp 2026.8.19 and gallery-dl 1.32.16.

Immutable MySQL pages are owner-bound, cached for five minutes and selectable for
15 minutes. Continuation data stays server-side. Five-result UI pages reuse the
same upstream snapshot; further upstream pages use native continuation tokens,
without fetching the preceding pages again. Concurrent successor inserts retain
one immutable winner. Old pages are pruned in bounded batches during new page
persistence, after an additional one-hour retention grace. Cache hits do not
contact the metadata engine. A busy engine returns a retryable failure; there is
no unbounded in-process search queue.

Anonymous Pinterest search may return opaque pin IDs. Single-media results use
the platform-supplied, validated pinimg.com file through the ordinary download
path; those direct CDN requests currently appear under Other in download history.
Opaque multi-file pins fail explicitly rather than sending a partial carousel.
Quality ceilings and ordinary admission, quota, integrity, archive and delivery
rules still apply to selections.

Production verification on 2026-10-25: application release
`b2351fd2d27f279121953650082242649a1cf772`, schema `k1f793d64c02`.
All seven application roles were healthy with zero restarts/OOM. All six active
Rabbit lanes had one consumer and no pending or unacknowledged messages at the
check. Full regression: **504 passed, two optional checks skipped**; Ruff and
Pyright passed. Telegram's default and Persian command menus both include
`/search`; retired music/lyrics/recognition commands remain absent.

Real selections produced a 744,360-byte YouTube MP4 and a 5,914,684-byte
SoundCloud MP3 with positive Telegram receipts. On the final release their
confirmed-reference repeats completed in 1.139 s and 1.453 s. Pinterest video
selection produced a verified 564,797-byte MP4 in 21.330 s; the previously
incorrect manifest URL then produced a 671,212-byte MP4 in 12.321 s, both with
positive receipts. The initial manifest document is **not** counted as successful
video verification. HLS/DASH descriptors now enter the bounded native extractor;
they are not delivered as completed media documents. Legacy manifest filenames
are excluded from both Telegram-reference and materialized artifact reuse,
including the metadata-only fast-lane admission hint.

These are individual server measurements, not concurrent-search capacity claims:

| Platform | Uncached metadata | Same-query cache | Next cached UI page |
| --- | ---: | ---: | ---: |
| YouTube | 4.955 s | 0.030 s | 0.057 s |
| SoundCloud | 4.705 s on retry | 0.013 s | 0.017 s |
| Pinterest | 3.868 s | 0.026 s | 0.023 s |

One uncached SoundCloud request returned a typed HTTP 503; its retry succeeded.
An earlier cold YouTube request took 13.096 s. Upstream availability and initial
lookup latency are not guaranteed. API readiness answered in 0.033 s while the
uncached YouTube request was still running; network search did not block that
API request. The isolated metadata-engine resource probe used a
130,420,736-byte cgroup memory peak without OOM. Transfer concurrency, heavy
extractor and upload limits were retained.

Two real upstream pages were also verified for each platform. API/MySQL tests
cover ownership, immutable continuation races, expiry and quality-selection
routing; they do not establish that every platform query or media link succeeds.
Rollback retains the additive search table and accepted download intents; queues
and receipt evidence must not be purged. Spotify/TikTok search and complete
opaque Pinterest carousels remain pending.

## Architecture

The backend uses Papilio API/bootstrap/DI, MySQLProvider, request-scoped
MySQLUnitOfWork, typed MySQLRepository subclasses and short @transactional use
cases. Persistence models use Papilio entity/field conventions; their mapped
BaseTable subclasses live in each module's infrastructure layer. Alembic owns
schema revisions. Papilio Tasks transports leased work through a dedicated durable RabbitMQ queue.
Redis retains only native scheduling data and expiring task results.

API, transfer workers, scheduling and Telegram run as separate processes.
The bot owns Telegram updates and calls; it uses authenticated shared contracts
and receives no MySQL or Redis credentials. Network calls, extraction and
Telegram uploads run outside database transactions.

```text
api/src/apps/                Backend process composition
api/src/config/              Validated Papilio settings and infrastructure DI
api/src/modules/*/domain/    Models and pure policy
api/src/modules/*/app/       Use cases and transaction boundaries
api/src/modules/*/interfaces.py Capability-owned application/infrastructure ports
api/src/modules/*/infra/     Papilio repositories and external adapters
api/src/modules/*/routers/   Thin HTTP boundaries
api/migrations/             Alembic revisions
bots/downloader_bot/         Independent aiogram Telegram gateway
packages/contracts/         Shared wire contracts
```

## Development

Use Python 3.13+ and the pinned requirements:

```bash
python3.13 -m venv .venv
.venv/bin/pip install -r api/requirements.lock -r bots/requirements.lock
.venv/bin/pip install --no-deps ./packages/contracts ./api ./bots
.venv/bin/pip install pytest==9.0.3 pytest-asyncio==1.3.0
PYTHONPATH=api:bots:packages/contracts .venv/bin/pytest tests -q
```

Runtime settings live in private `config.yml` and `bot.config.yml` files copied
from `config.yml.sample` and `bot.config.yml.sample`. Compose mounts both
read-only. Do not place production secrets in samples or Git. Application
settings are loaded from YAML; `.env` is not a runtime settings source.
`PAPILIO_CONFIG` and `PD_BOT_CONFIG` select alternate private file paths.

The optional Arvan S3 adapter stores verified artifacts from recognized source
families under deterministic SHA-256 object keys. After a confirmed eligible
delivery, the job transaction stages a
durable `storage.archive.v1` outbox event. Papilio Tasks uploads the local file,
checks its SHA-256 metadata and size in S3, commits an immutable receipt, then
removes the local copy. A retry verifies the receipt before cleanup, so a lost
acknowledgement does not need the source file. The event is separate from the
Telegram delivery path; an unavailable bucket does not delay a user's send.
When storage is enabled, the retention scheduler also queues up to five old
local attempts per minute for retention processing. Before any upload, the
archive application rechecks the authoritative job, attempt and source policy.
Terminal temporary artifacts are removed; active or uncertain attempts remain
protected. Eligible files stay local until S3 verification succeeds.
Hashing and S3 calls run outside the event loop. Identical bytes reuse
the stored object after a metadata check. This avoids duplicate object storage
only: it does **not** cache source URLs, skip provider discovery or avoid
downloading and hashing the same media again. A single synthetic 8 MiB live-
bucket test on 2026-10-15 took 15.891 seconds to upload, 18 ms to recognize the
duplicate and 1.976 seconds to read back and verify. This identifies bucket
transfer as a latency bottleneck; it is one sample, not a media or Telegram
benchmark. A separate 8 MiB synthetic artifact passed through the live Papilio
Tasks queue and worker on 2026-10-15: the inbox acknowledged the task, the S3
receipt's SHA-256 and size were verified, and the worker removed the local copy
only after verification. The worker's missing private-config mount was found
and fixed during deployment. API readiness, bot health and worker config access
then passed. This validates archival, not media extraction or Telegram delivery.

Real MySQL integration tests require an isolated database named `downloader_test`
and `PD_TEST_DATABASE_URL`; they clean only that explicitly selected test schema.
Set `db.dsn` in a private test YAML file to the isolated schema and apply the
revisions before running the integration suite:

```bash
PAPILIO_CONFIG=/path/to/private/test-config.yml PYTHONPATH=api:packages/contracts \
  .venv/bin/python -m src.apps.initialize
```

Verification: the baseline backend release passed **87 tests**, including
policy and real MySQL/API tests for the progress migration,
durable progress, pagination, owner checks and event-loop responsiveness in
addition to admission, quota and delivery. The current Telegram redesign passed
**19 relevant tests** for navigation, progress, delivery and media output.
Ruff, Pyright and dependency checks passed.
Tests cover duplicate admission, rollback, concurrent quota, ownership, stale
workers, delivery uncertainty and private-address rejection. Controlled delivery
ports in tests do not prove a live Telegram media-download upload. Live UI
verification includes a real quota photo, four native photo-menu edits and a
video-sticker delivery to an explicitly authorized test chat.
Tests also exercise real MP3/MP4 conversion, alternative-source matching,
encrypted session storage, revocation and stale refresh fencing. A real privately imported cookie export passed the server-side login probe.
That login check alone did not make the deployment host able to download the
YouTube sample. Live download/renewal verification is reported separately below.

Extractor children receive no bot/database secrets, validate public DNS and
socket destinations, and use one HTTP handler. Network media fetching uses native
Python downloaders; FFmpeg merges and probes local files with network protocols
disabled. Downloads have byte/time/disk limits and cancellation kills the whole
extractor process group. Duration checks reject truncated media when the source
provides its full duration. Spotify has no extractor in the pinned yt-dlp release;
previews or tracks from another source are not presented as Spotify originals.

Application ports separate source routing, delivery outcomes and artifact
cleanup from their network/disk adapters. Download state transitions and
admission policies belong to application code; repositories execute typed
queries and mutations. Extractor process monitoring and disk hashing run off
the event loop; database work and progress callbacks stay on their owning loop.

## Source login sessions

The independent `source_auth` capability owns imports, encrypted credentials,
verification, renewal and login-required state in `tbl_source_accounts`.
Its fields include provider/account alias, encrypted cookies, encryption-key ID,
version, expiration, last check/verification/transfer, last error and check lease.
`downloader.source_session_key` is a dedicated 32-byte URL-safe Base64 key in
private `config.yml`; `downloader.source_session_key_id` identifies it. Neither
has a hardcoded secret default. The bot receives neither this key nor cookie
data.

Import only a privately exported YouTube Netscape cookie file through the
operator CLI; it is an import input, not the runtime source of credentials:

```bash
PYTHONPATH=api:packages/contracts .venv/bin/python -m src.apps.source_sessions \
  import --provider youtube --account your-configured-alias --file /private/youtube.cookies.txt
PYTHONPATH=api:packages/contracts .venv/bin/python -m src.apps.source_sessions \
  check --provider youtube --account your-configured-alias
```

The same CLI provides `status` and `disable`. Configure
`downloader.youtube_account` with the selected alias; set it to `null` for guest
extraction. Non-YouTube cookies are
discarded at import. Decrypted material is leased to an extractor through private
IPC and transient files with restricted permissions; it is excluded from logs,
user-facing responses and artifacts. Updated cookie jars are encrypted and committed
with version checks, so an old transfer or check cannot overwrite a reimport.

The native scheduler enqueues durable checks; workers verify the session over
bounded public HTTPS outside transactions and retain server-issued cookie
updates. Check/retry intervals are configurable. Recognized expiry/revocation
requires a fresh operator login/export and stops automatic retries. Expiration
metadata can be unknown and is not proof that a session will remain valid.
Cookies do not guarantee unrestricted downloads or eliminate IP/PO-token limits.
No automatic Google password login, CAPTCHA solving or OAuth refresh is claimed.

## Test deployment

The Compose project is `papilio-downloader`, with independent RabbitMQ, Redis and artifact
volumes. It connects to an existing MySQL server through the configured private
network, using its own `papilio_downloader` schema and account. It does not
publish internal ports. Copy the samples to private `config.yml` and
`bot.config.yml` and `rabbitmq.conf` (from `rabbitmq.conf.sample`). Set a
dedicated RabbitMQ user/password/vhost in the private broker file and the same
AMQP URL in `tasks.broker_url`. The Redis URL remains `tasks.url`. Set the other
dedicated credentials, ensure the shared MySQL
network/account exist, then use:

```bash
docker compose up -d --build
```

For a source-only release with **unchanged dependency manifests**, the Dockerfiles
under `deploy/` can reuse a verified previous runtime image through
`PD_BASE_IMAGE`, with `PD_RELEASE` set to the new commit. Compare both lockfiles
and all package manifests against the parent commit first. Build from committed
source, run the Alembic initializer before starting the new processes, and check
image revision labels and health. Retain the previous images for rollback. The
progress migration preserves existing rows and supplies defaults for old writers;
rolling back application images does not roll back database state.

The Telegram gateway uses long polling and takes over the configured token's
webhook without discarding pending updates. This affects only that configured
bot. The Compose default allows two concurrent worker tasks and one Telegram
upload. These are host safety limits, not a production capacity benchmark.

## Repository policy

README is the only published documentation. Other design documents, contributor
instructions, agent working files, private settings and downloaded media remain
local and are excluded from Git and Docker build contexts. Application source,
tests and runtime infrastructure are published here.

The operator command `python -m downloader_bot.configure_profile` applies the
supplied profile picture, name, default/Persian introduction and command menu.
Bot startup performs no cosmetic configuration writes; Telegram profile rate
limits therefore do not prevent startup. Existing matching identity settings
are left in place by the operator command.
The animated mascot is available from About on demand. These profile changes
persist in Telegram independently of application image rollback.

The full suite passed **108 tests**, including real MySQL checks for partial charges,
interrupted intents, ownership fencing and atomic receipt rollback, plus bounded
artifact expansion tests. Application rollback must retain additive schema and
support partially consumed held reservations; do not downgrade collection state.

A live public three-video Instagram collection was delivered to an authorized
test chat as three separate MP4 files in source order in 21.5 seconds. All three
Telegram receipts were confirmed and the sent-item count reached 3/3. An earlier
attempt failed upstream before delivery; provider availability is not guaranteed.


## Optional private source engine

`python -m src.apps.source_engine` runs a separate, loopback-only extractor on a
computer whose network can access YouTube. It receives no database, Redis or bot
credentials and cannot accept jobs, bill users or send Telegram media. Papilio
DI composes its extraction use case and bounded adapters independently.

The worker's source application selects this engine for configured providers
when `downloader.source_engine_socket` is set. Configure
`downloader.source_engine_sources` to select providers; it defaults to YouTube.
Spotify downloads run on the deployment server unless explicitly selected for
the optional residential engine. Other sources keep their ordinary adapters. If the computer or tunnel is offline, the job returns an explicit
`source_engine_unavailable` failure; availability requires that computer to stay
online. This is an optional free execution location, not a permanent guarantee
of provider access.

Configure `source_engine` and `downloader.source_engine_*` in private YAML
files. Both ends must use the same maximum byte limit and a dedicated engine key.
An authenticated private stream carries download progress, verified metadata and
the artifact. The worker independently checks length, SHA-256, collection budget
and available disk before making the artifact deliverable. Truncated, altered or
interrupted streams are discarded. Encrypted database sessions remain owned by
`source_auth`; transient cookies travel only over this authenticated SSH channel
and returned jars use the existing fenced renewal path.

The operator script `deploy/provision-source-tunnel.sh` provisions a dedicated
forwarding-only SSH user from a public key. Its SSH policy disables sessions and
TCP forwarding and allows remote Unix-socket forwarding. Forward
`/opt/papilio-downloader/source-engine/socket/engine.sock` to the helper's
`127.0.0.1:8091`, using the verified host key. Configure the worker's
the socket path and group ID from the provisioned user. Only the worker mounts that
directory and receives the engine key. No public listener or shared application
credentials are needed. Keep private keys, runtime files and operator units out
of Git and deployment archives.

The 20 MB application ceiling has been replaced by the cloud Telegram upload
capacity of 50 MB; `downloader.max_bytes` is configurable up to that capacity. Collections
remain bounded in total size. Larger Telegram uploads require a separately
provisioned Local Bot API server and Telegram application credentials; that mode
is not configured by this release. Transfer time, scratch disk, concurrency and
quota limits remain enforced.

Earlier verification on 2026-10-12 used the private residential engine with the
server's normal admission, quota and Telegram delivery path:

| Input | Verified full output | Download and send |
| --- | --- | --- |
| YouTube: Me at the zoo | MP4, 745,418 bytes | 19.47 seconds |
| YouTube: official Big Buck Bunny short | MP4, H.264/AAC, 634.601 seconds, 38,914,328 bytes | 69.37 seconds |
| Spotify: Never Gonna Give You Up | Related full MP3 from YouTube, 213.072 seconds, 5,114,348 bytes | 33.64 seconds |

All three jobs completed with confirmed Telegram receipts. The long-video sample
exceeded the retired 20 MB limit and reported changing download percentages
before sending. This verifies these samples with this execution location and
cookie session, not every link or perpetual cookie validity. The direct
deployment-host network failed the YouTube sample despite a successful login
probe; that earlier verified path used the residential helper. The later
server-side remediation below supersedes that deployment configuration.

The complete suite passed **118 tests**, including native MySQL checks, private
Unix-socket transport authentication, integrity, interrupted stream cleanup and
configured upload limits. Ruff, Pyright and dependency checks passed.


## Spotify server execution and playlists

Spotify runs through the server's bounded source process by default, even when a
YouTube residential helper is configured. `PD_SPOTIFY_PRIMARY_SOURCE` selects the
first matching catalogue (`soundcloud` by default). `PD_SPOTIFY_YOUTUBE_FALLBACK`
is false by default: an unavailable server YouTube path does not delay a failed
match or consume its JavaScript worker memory. Enable it only after live network
verification. Searches and metadata checks are bounded. Protected and preview-only
formats are excluded, and full duration and artifact integrity remain required.
Public source availability varies by track; metadata alone is not a download.

Public playlist parsing checks the authoritative declared `totalCount` against
returned rows. Missing rows and unavailable entries fail explicitly. Original
order and duplicate positions are preserved. Spotify collections now use the
per-track durable pipeline described below, without the former 50-track or
aggregate-file-size cap. Each MP3 is sent and archived independently before the
next member is dispatched; no ZIP is delivered.

Spotify captions and job cards now show the ordinary file presentation without
extra source explanations. Source provenance remains stored internally and this
README describes the actual retrieval mechanism; files are not claimed to be
Spotify's original encrypted media. Server-only live verification is recorded
after deployment.

Server-only live verification on 2026-10-12 completed normal admission, download
and Telegram delivery for these Spotify track links:

| Track | Full MP3 size | Download and send |
| --- | --- | --- |
| Kevin MacLeod — Monkeys Spinning Monkeys | 3,010,603 bytes | 23.74 seconds |
| Scott Buckley — Permafrost | 10,763,954 bytes | 37.43 seconds |
| Scott Buckley — Cirrus | 10,044,229 bytes | 37.22 seconds |

All three had positive distinct Telegram receipts, exact committed quota charges
and cleaned artifacts. The worker's running configuration enabled residential
execution only for YouTube; Spotify used public SoundCloud audio directly on the
server. Extra source explanations were absent from captions/cards. No Premium
account, paid download API or desktop extraction was used for these jobs. The
complete suite passed **125 tests**, including native per-member provenance and
receipt/quota checks; formatting, lint, types and dependency checks passed.

The live two-track playlist test (Blinding Lights / Shape of You) parsed its full
catalogue after the HTTP-profile correction, but could not obtain a usable full
recording for its first track. With the unverified YouTube fallback disabled,
that request failed explicitly in 14.43 seconds instead of waiting 188.7 seconds.
No playlist members were sent and no complete live Spotify playlist delivery is
claimed. Individual track verification does not establish universal source
availability. Final checks passed for runtime release
`bcbb6a3a2c7d6a962fb2918f188eca2ba3738641`; the full suite passed **126 tests**.

## Additional source adapters

The eight providers listed by MSC72m/media_downloader are routed through the
bounded source process: YouTube, Instagram, SoundCloud, Spotify, Twitter/X,
Pinterest, TikTok and RadioJavan. Provider identity checks domain boundaries;
a lookalike hostname cannot select an extractor. This project uses its own
adapters and the existing pinned yt-dlp package rather than copying the desktop
application or introducing its GUI/runtime dependencies.

Twitter/X handles tweet videos and original photos in source order; replayable
Spaces use the native extractor. Active live streams remain unsupported.
Pinterest pins use the source's original image record or its video extractor,
never a video thumbnail as a replacement. A video without usable formats fails;
multipart story/carousel pins fail explicitly instead of returning one cover.
Images retain their original format
and are sent as documents to preserve their bytes. TikTok videos and short links
use the native extractor. RadioJavan uses public catalogue records for songs,
videos, podcasts and complete ordered MP3 playlists; it does not guess CDN
filenames. Unsupported catalogue types return an error. Spotify artist catalogues and RadioJavan album/artist catalogues are not yet implemented; Spotify albums are now supported as described below.

All adapters retain the 50-file, aggregate 50 MB, process/time/disk and public
network restrictions. Audio/video output remains MP3/MP4. Collection files are
sent separately with confirmed ordered receipts; internal transport archives
are never sent to users. An HTTP response, detected link or parsed catalogue is
not proof of a successful live download.

### Deployment-host verification, 2026-10-12

Verification application revision: `19a6be70f6b002b4a68f4b76787680e5c02d84c3`.
All six requests used normal authenticated admission, durable MySQL jobs,
the production source worker and the Telegram gateway, with no desktop
extraction for these additional sources.

| Public sample | Delivered output | Verified bytes | Observed completion |
| --- | --- | ---: | ---: |
| [RadioJavan: Omid Hajili — Boro Boro](https://play.radiojavan.com/song/omid-hajili-boro-boro) | Complete MP3 | 9,432,484 | 17.47 s |
| [Pinterest: NASA logo pin](https://www.pinterest.com/pin/340584790566261812/) | Original JPG document | 13,873 | 13.27 s |
| [X: NASA four-photo post](https://x.com/NASA/status/2041557036274475228) | Four original JPG documents, in order | 5,373,477 total | 21.52 s |
| [TikTok: public video](https://www.tiktok.com/share/video/7668090902816017671/) | Complete MP4 | 2,972,910 | 14.43 s |
| [RadioJavan: Arash — Boro Boro](https://play.radiojavan.com/video/arash-boro-boro) | Complete MP4 | 25,499,000 | 18.46 s |
| [X: SpaceX mixed post](https://x.com/SpaceX/status/2082186658162626898) | Original JPG and two complete MP4 files, in order | 8,937,340 total | 30.13 s |

Native database verification confirmed **11 distinct positive Telegram receipts**,
seven ordered collection members, exact charges of **52,229,084 bytes**, released
unused reservations and removal of the tested artifacts. The live four-photo
card advanced through 1%, 25%, 26%, 39%, 50%, 76% and 100%; the mixed three-file
card advanced through 0%, 33%, 54%, 66%, 81%, 98% and 100%. Sent counts continued
to update independently during delivery. No collection archive was sent.

The full suite passed **146 tests**, including isolated native MySQL checks;
Ruff, format checking, Pyright and dependency consistency also passed. API
health/readiness, gateway health/getMe and all four running revision labels
were checked. Existing applications were preserved and runtime roles had zero
restarts or OOM events. These results apply to the recorded public samples.
That release used the separately documented residential helper and required
its computer and tunnel to remain online; the current server-side path below
supersedes this configuration.

Final running revision: `795e55d714e8c13db35c4f79c53cec44e41ab12d`. This follow-up
prevents inaccessible Pinterest videos from becoming poster-image downloads and
rejects unsupported multipart pins without truncation. The 34 relevant transfer,
artifact, source and media tests passed after the change, with Ruff/Pyright and
dependency checks passing. The same real Pinterest image completed again on
the final server revision: 13,873 bytes in 13.35 seconds, with a new confirmed
Telegram receipt. Native verification across both runs confirmed seven completed
requests, **12 distinct receipts**, **52,242,957 charged bytes**, correct ordered
members, no remaining tested reservations and no retained tested artifacts.
Final API/gateway health and all four running revision labels matched this
release, with zero runtime restarts/OOM events and no published container ports.

## Telegram source report and navigation

`/stats` (or **گزارش من**) displays a branded chart with service logos, file counts and percentages for all confirmed deliveries owned by the user. Collection members count individually; acknowledged partial deliveries are included, while failed and unacknowledged sends are excluded. Reports cover all time and classify Spotify by its original request link. Display percentages use tenths and sum to 100.0% for nonempty reports. Empty reports show zero without an invented distribution.

Home, help, history and quota use a compact wide header based on the supplied butterfly artwork. Report images render in a bounded background thread, without blocking Telegram updates. The standard animated butterfly sticker remains available in About. Custom animated emoji are disabled because the bot owner does not have Premium; Telegram restricts their use ([Bot API](https://core.telegram.org/bots/api)).

New rendering dependency: Pillow **12.3.0**, with Debian `libfribidi0=1.0.16-1` for Persian shaping. Docker builds assert Raqm support before releasing the image ([Pillow installation](https://pillow.readthedocs.io/en/stable/installation/building-from-source.html)). Service marks come from [Simple Icons](https://github.com/simple-icons/simple-icons) (CC0); the RadioJavan logo comes from [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Radio_Javan_Logo.png) (CC0). [Vazirmatn](https://github.com/rastikerdar/vazirmatn) is bundled under OFL, with its license alongside the font. The home header was generated with the built-in image tool from the supplied mascot.

UI verification: **150 tests passed**, including native MySQL ownership, all-time receipt aggregation, partial collections, unknown sends, exact percentage allocation and event-loop responsiveness. Ruff and Pyright checks pass. Deployed release: `23098abd882faefd155e83f09e8dd285628b77d0`. Live server preview verified three photo sends, two in-place media edits, the animated video sticker and the `/stats` command. The authorized user’s real report contained 29 confirmed files; no sample counts were substituted. API health/readiness, gateway readiness and Telegram `getMe` passed. All four process images have the release label, zero restarts/OOM events and no published ports. No schema changes were required.

## Current download regression check (2026-10-12)

Fresh queued tests on release `23098ab` reached confirmed completion for the Instagram carousel, SoundCloud MP3, Spotify single track, X mixed collection, Pinterest photo, TikTok MP4 and RadioJavan audio/video samples. The test Spotify playlist failed with `matching_track_unavailable`; the ten-minute YouTube sample failed with `source_unavailable`. These failures prevent declaring the downloader complete. The first direct-server YouTube diagnosis was interrupted by a shared-database outage; the later serialized diagnosis and remediation are recorded below.

Two overlapping diagnostic containers exhausted host memory and the shared MySQL service automatically restarted. Database/API readiness recovered; subsequent diagnostics and live tests are serialized. No complete live playlist success is claimed.

Album catalogue support now validates full counts, paging and unique disc/track positions before resolving recordings. Relevant source, format, navigation and matching checks: **47 tests passed**, Ruff/Pyright/formatting and dependency checks passed. The supplied Farshad album URL contains one track, **Romane Moztareb (232.62 seconds)**. Full server download and Telegram delivery passed on release `65c2346f223021d705f850286113855ddce7a846`: MP3, **232.724898 seconds**, **5,586,067 bytes**, **26.75 seconds** end to end. Preview URLs are never used as delivered recordings.

A second real Farshad collection, [Siah Chaaleh](https://open.spotify.com/album/1TxugxG4Kf7ooZM8BcV9gq), also passed on the deployment server: **all four MP3 files**, **26,033,802 bytes total**, **66.28 seconds** end to end. Delivery order was Jahesh → Ofoghe Rouydad → Enteghal → Siah Chaale. Probed durations were 270.132245, 257.097143, 240.352653 and 317.048163 seconds, consistent with the full Spotify catalogue. Four distinct positive Telegram receipts, exact quota charges, ordered member positions and artifact cleanup were verified against native MySQL records. No ZIP was sent. Spotify extraction ran on the server; at that release the desktop helper was restricted to YouTube.

Across the fresh regression matrix and these two Farshad albums, **10 requests succeeded with 17 confirmed file deliveries**. The earlier Spotify playlist and YouTube failures remain recorded. The YouTube sample subsequently passed after the server-side remediation below. These album successes do not prove every Spotify playlist or YouTube link works. The project is not declared complete.

## Current server-side YouTube verification (2026-10-12)

The local network returns private/poisoned YouTube DNS answers, which the public-address boundary rejects. The deployment server can reach the source, but guest clients required login and the earlier 384 MB worker could not reliably fit the Deno challenge process. No DNS exceptions, public proxy, paid API or dependency upgrades were introduced.

The existing yt-dlp **2026.8.19** Deno provider now uses its supported `youtube-ejs:jitless=true` setting. `PD_SOURCE_JS_JITLESS` is a validated boolean, enabled by default; the serial worker is bounded to **512 MB**, one process worker and one asynchronous task. Cookies remain encrypted in MySQL through `source_auth`; returned jars use the existing version-fenced renewal path. The current deployment has a blank helper socket/key, and both desktop helper/tunnel services were stopped during the final long-video test.

Final deployed runtime release: `51ff5e633eedb98e5b1c1118837128cb1fa04ce5`.

| YouTube input | Probed full MP4 | Admission through Telegram delivery |
| --- | --- | --- |
| [Me at the zoo](https://www.youtube.com/watch?v=jNQXAC9IVRw) | H.264/AAC, 19.021 seconds, 745,418 bytes | 26.67 seconds |
| [Big Buck Bunny](https://www.youtube.com/watch?v=aqz-KE-bpKQ) | H.264/AAC, 634.601 seconds, 38,914,328 bytes | 57.64 seconds |

Both final-release jobs reached verified 100% and confirmed completion. Native MySQL checks across both the initial repaired run and the final-release repeat verified **four distinct positive Telegram receipts**, exact consumed bytes, no held tested reservations and no remaining tested artifacts. The session recorded returned-cookie renewal and transfer time. The final worker recorded zero cgroup memory-limit/OOM events; API health/readiness and gateway readiness passed, all four revision labels matched, and no container ports were published. Existing application health was checked after these serialized tests.

Relevant extraction, source policy/authentication, Spotify catalogue and output-format checks: **40 tests passed**; Ruff and Pyright passed. This verifies two complete public videos with the supplied session on the server, including a file above the retired 20 MB ceiling. It does not guarantee every video, unrestricted collections or permanent cookie validity. Source sessions can expire or be revoked. The previously recorded Spotify playlist matching failure remains unresolved; these YouTube results do not declare the entire project complete.

## Personal playlists and bot introduction

`/playlists` or **پلی‌لیست‌های من** opens the user's saved library. Create a named playlist, add one public music/video link per line, rename it, move members up/down, remove members or delete the playlist. Lists persist in MySQL and are owner-scoped; stale mutation buttons must refresh the current revision. Duplicate URLs are retained only once. Limits: 20 active playlists per user and 50 links per playlist.

**دریافت همهٔ فایل‌ها** admits one durable request with an immutable copy of the chosen title, revision and ordered links. Editing or deleting the saved list cannot alter that request. Ordinary source adapters normalize each file to MP3/MP4; Storage stages integrity-checked files directly in order, without creating or sending a ZIP. Provider collections nested inside a personal playlist and non-media files fail explicitly. The existing 50 MB combined transfer budget and 180-second download deadline still apply. Progress describes the whole playlist using completed entries and the current entry's fraction; it is explicitly item-based, not a byte-weighted estimate. Uploads use the existing independent per-item receipt/uncertain-send policy.

Reports classify personal playlist members by their original request source, while preserving alternative recording URLs separately. Confirmed partial deliveries count individually. Bot input prompts are transient until submitted; `/start` or `/playlists` returns to the saved library. The gateway receives only shared wire contracts and has no database credentials.

The native Telegram introduction text and command menu are synchronized at gateway startup. The supplied mascot is used in a new 640×360 [introduction picture](bots/downloader_bot/resources/introduction.png). The bot owner must install this picture in **BotFather → /mybots → Edit Bot → Edit Description Picture**, as described by [Telegram](https://core.telegram.org/bots/features). This picture belongs to the bot's introduction before Start, independently of chat navigation headers. No Telegram user session is requested.

Alembic revision `a903d72e184b` adds playlist aggregates, optional job snapshots and per-member origin URLs. Retain this additive schema on application rollback and drain personal playlist jobs first: an older worker cannot interpret their snapshots, and an older report cannot classify mixed-source playlist history correctly. Dependency pins are unchanged.

Verification before rollout: **172 tests passed**, including native MySQL concurrency/ownership, immutable snapshot/recovery, duplicate admission, HTTP authentication/revision conflicts, integrity, non-media/nested-collection rejection, combined budget, exact receipt-based usage, uncertain sends, mixed-source reporting, event-loop responsiveness and Telegram caption/callback limits. A subsequent UI-only fix for leaving unsubmitted playlist prompts passed **24 relevant bot tests** and Pyright. Offline checks alone are not evidence of live provider or Telegram delivery success.

Live verification on 2026-10-13 used feature release `429ea346cca7776e10ca181ad2065e278620f258`: one saved mixed playlist completed **three separate ordered sends**, **13,289,922 bytes** total, in **56.37 seconds**. The real API exercised creation/replay, unique additions, rename, move, removal, ownership rejection and duplicate download admission. Editing the saved playlist from revision 7 to 10 after admission preserved the request's original snapshot. Percentages included 21%, 33%, 39%, 62%, 66%, 87% and 100%; confirmed send counts advanced separately.

| Personal playlist member | Verified file received from Telegram |
| --- | --- |
| YouTube: Me at the zoo | MP4, H.264/AAC, 19.021 seconds, 745,418 bytes |
| SoundCloud: The Following | MP3, 397.217959 seconds, 9,533,901 bytes |
| Spotify: Monkeys Spinning Monkeys | Matching full MP3, 125.413878 seconds, 3,010,603 bytes |

Native MySQL audit verified three distinct positive receipts in order, original member sources, unchanged admitted links/title/revision, exact receipt-based quota consumption, report inclusion and artifact cleanup. The actual sent files were downloaded back through their known Telegram receipts and independently probed in a network-disabled container; verification copies were removed. No file was resent to perform this check. Spotify's alternative recording URL remains internal alongside the original request source.

Final running UI release: `829eb52449f9d5839bbb17baeb6a3fd127debbf3`; backend, contracts and transfer code are identical to the live-tested feature release. Default/Persian native introduction text and the playlists command were checked. Interactive library/detail previews and the ready introduction photo were sent to the authorized owner. The **description picture still needs the owner's BotFather action**; sending its preview does not install it. Final API health/readiness and gateway readiness passed; all four labels matched, with zero runtime restarts/OOMs and no published ports. Other applications remained healthy. These results verify this playlist and the recorded sources, not every possible provider link.


## Voluntary Telegram Stars support

`/support` offers an amount chosen by the user (1–10,000 Stars), followed by explicit acceptance of `/terms` and a native Telegram invoice. The currency is `XTR`; no card processor or provider token is needed. This is voluntary support: it does not change quota, download priority or subscription. Paid quota/subscription checkout remains disabled. `bot.stars_enabled` defaults to `false`; enable it only after payment and recovery verification.

Billing owns durable orders, checkout authorization, unique Telegram charge evidence, refunds and payment support records. The Telegram gateway translates updates and reads native transaction pages; it never accesses the database. Checkout validates payer, amount, currency, expiry and a single checkout-query identity within Telegram's ten-second deadline. Only `successful_payment` or authoritative transaction history records payment. Telegram's native receipt is the payment notification; recovery does not charge again or resend invoices.

The scheduler requests one bounded 100-transaction gateway reconciliation page every minute; the serial task worker may delay the trigger while a transfer is running. The gateway records native receipts through authenticated billing endpoints and cycles back to the start. MySQL owns the scan cursor; compare-and-set advancement, database constraints and transactions make concurrent triggers and restart replay safe. Transfer workers only trigger the gateway and never create payment evidence. A failed page is retried without advancing, while other receipts in that page are still attempted. Original payments cannot undo recorded refunds; refunds without invoice payload are retained by charge ID and matched when the original payment arrives. Foreign legacy invoices are not assigned to Papilio tip orders. Source authentication, quota and media transfer are independent of this ledger.

`/paysupport <explanation>` stores a payment-support request. An operator with private server-shell access can inspect successive pages using `python -m src.apps.payment_support --offset 0` in the configured backend environment. Support requests contain personal information and must stay in private operator output. Refund execution is manual through Telegram's `refundStarPayment` after operator review; this release does not automatically transfer or refund Stars. Withdrawal is also an owner action, subject to Telegram/Fragment eligibility and holding periods. See [Telegram Stars payments](https://core.telegram.org/bots/payments-stars) and [bot developer terms](https://telegram.org/tos/bot-developers).

Telegram's own ads are separate from user Stars payments. Telegram documents a **50% share of advertising revenue** for bot/channel owners; eligibility and activation for this bot require the owner's revenue interface. The Bot API token cannot establish that the bot is eligible or enable native sponsored-message inventory. This application does not imitate Telegram ads or inject advertiser messages. See [Telegram revenue](https://core.telegram.org/api/revenue) and [native sponsored messages](https://core.telegram.org/api/sponsored-messages).

The Persian/default native descriptions and supplied butterfly profile photo were applied on 2026-10-13 and read back successfully. The native Stars balance was zero and the transaction history was empty at that check. The separate introduction/description picture still requires the owner to install the ready `introduction.png` through BotFather; a profile-photo API update does not install that picture.

Pre-rollout verification: **184 tests passed**, including isolated native MySQL concurrent checkout/capture, charge uniqueness, payer/amount conflicts, lost-update recovery, refund-before-payment ordering, payloadless refunds, unchanged quota and durable support requests. Runtime deployment and actual payment receipt verification are recorded separately after rollout; invoice creation alone is not proof of receiving Stars. Dependency pins are unchanged. Retain the additive `d104e83f295c` schema on rollback, and disable Stars checkout before reverting to a release without payment handlers.


Live runtime release: `888acbb3f680efe47ebb78fd2f471e38d06b7185` (2026-10-13), with `PD_STARS_ENABLED=true`. Real authenticated server requests created and replayed a durable one-Star operator smoke order, and Telegram accepted a native invoice link for that order. No payment was initiated; its state remains pending with no charge evidence, and quota was unchanged. An authorized home preview with the working support entry was sent. Default/Persian native descriptions, profile-photo presence and support/terms/paysupport commands were read back successfully.

Both direct authenticated gateway reconciliation and an actual queued Papilio Tasks reconciliation completed successfully on the running server. The registered task's schedule is 60 seconds. Native MySQL verification found the persisted scan cursor and **zero paid/refunded tip orders**. The protected payment-support operator command also ran successfully with an empty queue. The native Stars balance remains **zero**. The owner deferred a real payment, so successful real Stars receipt/capture and real refund execution remain **unverified**; invoice creation and offline financial tests are not represented as payment completion.

All four running process labels matched the runtime release. API health/readiness, gateway readiness and server-native YouTube configuration passed, with zero runtime restarts/OOM events and no published container ports. Other applications remained healthy. Native advertising eligibility/revenue for this particular bot is still unverified and was not enabled through the Bot API. `/balance` is not a command implemented by this application. In [Telegram's official Android profile code](https://github.com/DrKLO/Telegram/blob/master/TMessagesProj/src/main/java/org/telegram/ui/ProfileActivity.java#L10212), the Stars balance entry is shown for a positive balance or transaction history; this can explain its absence while both are empty. A missing balance entry does not establish ad eligibility.


## Optional local Telegram Bot API and five-minute cleanup

`deploy/compose.local-bot-api.yml` adds a private Bot API process using the
aiogram-maintained image pinned by digest (Bot API 10.3). It publishes no host
ports. Store `TELEGRAM_API_ID` and `TELEGRAM_API_HASH` in a private file and set
`PD_TELEGRAM_APP_ENV_FILE` to its absolute path. Never commit this file.
Provision the dedicated `papilio-downloader_telegram-api-data` volume with
ownership 101:101 before starting the service. Launch Compose with both
`compose.yml` and `deploy/compose.local-bot-api.yml`.

Before switching, drain accepted jobs, stop admission and polling, then call
`logOut` against the previous cloud Bot API. Do not drop pending updates.
Telegram disallows returning to the cloud API for ten minutes after logout;
a code rollback must retain the local endpoint during this window. See the
[official migration instructions](https://github.com/tdlib/telegram-bot-api#moving-a-bot-to-a-local-server).

Set `downloader.max_bytes`, `bot.max_bytes` and `source_engine.max_bytes`
consistently in private YAML. For local Bot API mode, set `bot.upload_seconds`
high enough for the configured maximum; `PD_TELEGRAM_API_URL` selects its
private endpoint.
The validated maximum is 2,000,000,000 bytes, including a collection's aggregate
budget. Cloud mode retains the 50,000,000-byte default and rejects a larger bot
setting without a local endpoint. For large local-API transfers, configure
`downloader.transfer_seconds: 600`, `downloader.delivery_seconds: 620` and
`bot.upload_seconds: 600`; job leases include a margin over their deadlines.
Disk checks, quota and bounded worker concurrency remain enforced. Actual
throughput depends on the source and network.

Papilio Tasks queues artifact cleanup every 300 seconds. It removes recognized
inactive attempt files/directories untouched for at least 300 seconds, while
protecting attempts currently downloading or delivering in MySQL. Unknown
filenames are ignored and symlinks are unlinked without following targets.
History, receipts and library data remain in MySQL. Successful/definitely failed
attempts still clean up immediately; abandoned artifacts normally expire within
five to ten minutes. Bot API protocol/session data in its separate volume is
retained and must never be deleted by the artifact sweeper.

This change requires no database migration. Verification: 37 native MySQL tests
(including a lifecycle sweep protecting an active attempt) and 14 filesystem,
transport and media tests passed. Scoped Ruff and Pyright checks passed.

Local Bot API rollout verified at source release: `b8ab7bff1c5d86aa0f8f555d71a23012f6f8d0aa`.
The local Bot API successfully authenticated this bot. The complete Big Buck
Bunny sample from Archive.org downloaded, normalized to MP4 and was sent to the
authorized test chat: **61,878,646 bytes**, completed in **27.31 seconds** from
admission to observation of completion. A positive Telegram receipt was verified
independently in MySQL and its artifact was absent after sending. A separately
created inactive/aged artifact was removed by the scheduled task without manual
cleanup; it was present at 227 seconds and absent at 336 seconds of observation.
This verifies the configured 300-second schedule, not an exact deletion deadline
under a busy transfer queue. Uploads near 2 GB have not been tested.

API health/readiness, gateway health, image revisions and lack of published
ports were verified. Diagnostic imports inside the tight running API and bot
containers each caused one restart; the successful media test ran in a separate
256 MB container. The final application release remained running afterward;
worker and local Bot API had zero restarts. The five-minute sweep applies to
application artifacts, not the Bot API's session/protocol database.


## Verified media naming and delivery paths

Metadata titles are sanitized as text rather than parsed as URLs. Characters
such as `#`, `?`, `/`, percent sequences and long titles preserve the verified
container extension within the 120-character filename budget. This applies to
single extractor outputs, collection members, direct-file normalization and
progress titles. YouTube video requests require an available video stream;
audio-only fallback is rejected with a typed source error. Music outputs retain
MP3 normalization.

Current running source release: `2fe05444010fbd44844cdd6fb303f7c61f13c9bf`.
Scoped verification: **104 tests passed**, plus Ruff and Pyright. Live server
checks confirmed YouTube/Instagram/direct-link MP4 and SoundCloud/Spotify MP3.
The user's YouTube example, `xXKL9YBWgCY`, now sends as
`Bitwise Operations tutorial _1 _ XOR_ Shift_ Subsets.mp4` (23,292,424 bytes).
A mixed personal playlist delivered MP3 then MP4 in order. The requested Farshad
album contains one track; its MP3 was delivered. A separate Spotify playlist
containing Blinding Lights and Shape of You delivered two ordered MP3 files,
10,444,855 bytes combined, in 46.74 seconds.

That Spotify playlist initially failed with `matching_track_unavailable` while
only SoundCloud resolution was enabled. The server worker now enables
`PD_SPOTIFY_YOUTUBE_FALLBACK=true` while retaining SoundCloud as primary. YouTube
is queried only when primary matching or full-file availability fails; title,
artist, version and duration checks remain unchanged. This does not establish
availability for every track or provider.

Nine successful live requests were independently verified against positive
MySQL receipts. All four collection member receipts were ordered, retained the
expected MP3/MP4 extensions, and no collection ZIP was sent to the user. Their
artifacts were absent after completion. The earlier matching failure remains
recorded without a delivery receipt. Final API readiness/health and gateway
health passed; all application images had the running release label, no public
ports, and zero restarts/OOMs during these checks. This change requires no schema
migration and preserves the private local Bot API and scheduled artifact sweep.


## Durable grouped messaging

The `messaging` group contains independent `outbox` and `inbox` capabilities,
with their own application ports, Papilio repositories and Alembic models.
Admission stages a `download.requested.v1` message for the
`downloads.transfer.v1` consumer group in the **same MySQL transaction** as the
job and quota reservation. `@stage_message` sits inside Papilio
`@transactional`; `@publish_message` wraps the outer transaction and immediately
publishes through native Papilio Tasks after commit. Nested use cases never
publish before their outer transaction commits.

RabbitMQ transports work; MySQL retains the immutable envelope until consumption
is acknowledged. Publication has a bounded deadline. A transport failure keeps
the accepted job and message recoverable. The ten-second recovery task is a
backstop, rather than the normal admission path. Batch publication claims a
bounded set with row locks and releases the transaction before network calls.

`@consume` fences each message/group pair with a database primary key and an
attempt token. Concurrent duplicates and completed receipts are skipped.
Download and inbox attempts share their token; delivery phase transitions and
ordered member receipts renew the lease atomically. Expired attempts can be
reclaimed, while an old token cannot acknowledge the new attempt. Existing job,
quota and Telegram receipt fences remain necessary: an inbox is not a promise
of exactly-once external side effects. Unknown Telegram sends remain unknown
and are never automatically sent again.

The additive messaging migration backfills existing active jobs. For code
rollback, retain these tables and roll application images back after draining
work. Downgrading the schema deletes messaging evidence and must not be done
while accepted jobs or uncertain outcomes exist.

MP4 format selection now prefers native AAC audio at the selected video height
and within the existing byte budget. H.264/AAC sources can be remuxed instead of
performing an unnecessary audio conversion. Music-only quality selection and
MP3 normalization retain their existing behavior. Live measurements of this
change must be verified separately from offline tests.

On this shared 2 GB host, heavy YouTube/Spotify extraction is additionally
bounded by an application-scoped asynchronous semaphore
(`PD_SOURCE_JS_CONCURRENCY=1`, configurable from 1 to 4). It does not block the
event loop or ordinary SoundCloud/direct transfers. Raise this value only after
measuring memory headroom: the new YouTube engine profile still peaked at
485 MB in its isolated 512 MB container. For the same video, native AAC
selection reduced normalization from 40.154 to 1.423 seconds and the engine
from 57.466 to 19.068 seconds. These are single-sample engine observations,
not a guaranteed network or end-to-end speedup.


### Live messaging and performance verification — 2026-10-13

Running source release: `bf781772faa73ae2c8cc47e46128e7b552be073a`.
The dedicated database was backed up before the additive Alembic migration.
API, Telegram gateway, native Taskiq worker and scheduler report the same
release; their internal ports remain unpublished. The local Telegram Bot API
remains on its existing private endpoint and volume.

With the scheduler **stopped**, four normal admissions completed download and
real Telegram delivery through immediate native task publication. Observation
polled every 0.5 seconds, so start times have that measurement granularity.
The same public samples were used before and after the change:

| Sample | Previous total | New total | New download observed after admission | Output bytes |
| --- | ---: | ---: | ---: | ---: |
| YouTube video | 75.983 s | 25.159 s | 0.877 s | 23,336,414 MP4 |
| Direct video | 18.662 s | 13.831 s | 0.606 s | 61,878,646 MP4 |
| SoundCloud track | 22.099 s | 18.413 s | 0.577 s | 6,155,328 MP3 |
| Spotify track | 16.008 s | 14.763 s | 0.619 s | 3,010,603 MP3 |

The scheduler was restarted after this test. A separate YouTube/SoundCloud
pair was observed downloading concurrently, and both were delivered
(51.462 and 47.739 seconds from the pair's common start). Parallelism does not
guarantee a lower total on this shared host; source/network conditions and
resource contention still matter. The worker's measured peak was 565 MB under
its 768 MB limit, with zero OOM events and zero container restarts.

Independent MySQL and disk checks confirmed all six single-file requests:
positive Telegram receipts, correct MP3/MP4 filenames, matching inbox/job
attempt tokens, completed inbox receipts, acknowledged outbox rows and removed
attempt artifacts. Three duplicate native tasks were then published for one
completed message. All three returned successful worker results, and the
recorded delivery receipts remained unchanged.

The two-track Spotify playlist `2AkYG9bRC20QiiwWHJCunT` additionally completed
in 52.201 seconds (10,444,855 bytes). It sent two separate MP3 members in order;
independent MySQL checks confirmed both positive, increasing Telegram
receipts, two sent members, completed inbox, acknowledged outbox, the matching
attempt token and removed artifacts.

Relevant local verification passed: 47 real MySQL persistence/transaction tests,
190 existing offline tests, the new extraction-concurrency/cancellation test
and its relevant source/loop regression checks, Ruff and Pyright. The local
knowledge graph was refreshed to include grouped messaging; agent graphs and
working documents remain excluded from Git and deployment archives.


### Instagram photos and carousels — 2026-10-13

Source release `9bfc42f863ba770ffb76cfae4e8963a9be96ce8c` adds a bounded
Instagram metadata adapter using the existing pinned yt-dlp extractor.
It preserves photo nodes and carousel order rather than treating every member
as video. When candidate dimensions exist, it selects the largest version.
For current logged-out responses containing dimensionless candidates, it uses
the canonical image belonging to that photo. A missing video is never replaced
with its cover image. Image bytes remain in their original delivered JPEG/PNG/
WebP format and are sent as separate Telegram documents to preserve the file;
videos remain MP4. No ZIP is sent to the user.

Normal server admissions and real Telegram delivery completed for:

| Public post | Result | Bytes | Total observed time |
| --- | --- | ---: | ---: |
| `BqvsDleB3lV` | One JPEG | 101,782 | 6.073 s |
| `BoHk1haB5tM` | Five ordered JPEGs | 341,593 | 9.380 s |
| `BQ0eAlwhDrw` | Three ordered MP4s | 3,526,792 | 10.519 s |

The first two sample links came from the
[gallery-dl Instagram test fixtures](https://github.com/mikf/gallery-dl/blob/master/test/results/instagram.py).
The mixed carousel linked in [yt-dlp issue 7569](https://github.com/yt-dlp/yt-dlp/issues/7569)
(`CtXtwOop1W5`) returned `login_required` on this server. Mixed-member ordering
and preventing cover substitution passed offline tests; **real mixed-carousel
Telegram delivery remains unverified**. Private/login-gated posts are not
represented as successful downloads.

Fifty relevant adapter, image safety, collection, delivery and subprocess
boundary tests passed, together with Ruff and Pyright. Runtime dependencies
and database schema were unchanged. Deployment used a committed-source delta
on the verified previous release, then matched every resulting tracked file
against the new commit's SHA-256 manifest before building images.

Independent MySQL checks confirmed positive receipts for all nine delivered
files, increasing member receipts in original order, completed inbox receipts,
acknowledged outbox messages and deleted temporary artifacts. API/gateway health
and readiness passed on the running source release; all roles matched its
revision, with zero restarts and zero OOM events. Worker peak was 364 MB during
this limited verification.

Instagram story photo/video preservation is implemented and covered by mocked upstream-response tests, including mixed order and a single-story selection. A server probe of two public account story URLs and one highlight URL returned `login_required` without an Instagram session; live authenticated story download and Telegram delivery remain unverified.


## Configuration migration recovery — 2026-10-15

A live regression was traced to private runtime settings omitted during the
`.env` to YAML migration: the configured YouTube account and session encryption
key, Spotify YouTube fallback, local Telegram Bot API endpoint, upload timeout,
2 GB limits and the existing voluntary Stars-support flag. The encrypted
YouTube session was still active and decrypted with its original key; no fresh
cookie export or credential replacement was needed. These settings were restored
from the private pre-migration runtime file and synchronized to local private
YAML. Current service/database credentials and Arvan keys were preserved.

The following server admissions completed with positive Telegram receipts in
the authorized test chat after recovery:

| Request | Delivered result | Bytes | Observed admission-to-completion |
| --- | --- | ---: | ---: |
| YouTube: Me at the zoo | MP4 | 744,360 | 20.88 s |
| Spotify: Monkeys Spinning Monkeys | MP3 | 3,010,603 | 12.39 s |
| Spotify: two-track playlist | Two ordered MP3 files | 10,444,855 | 40.78 s |
| YouTube: Big Buck Bunny, approximately ten minutes | MP4 | 38,776,343 | 26.55 s |
| Supplied Spotify album: Farshad, Romane Moztareb | One MP3 | 5,586,067 | 14.34 s |
| Archive.org: Big Buck Bunny | MP4 through the local Bot API | 61,878,646 | 16.48 s |

All six jobs had positive delivery evidence, including both ordered playlist
receipts. Independent Arvan HEAD checks verified every archived object's size
and checksum metadata; the corresponding temporary local media were removed.
The restored maximum is 2,000,000,000 bytes, but this recovery test verifies a
61.9 MB upload, not an upload near 2 GB. Unrestricted provider availability is
not implied by these samples.

Runtime recovery changed private configuration on the existing
`7a070aba50b192ef969a3ecf7e5f9c3f7d0f9df6` application images with Compose source
`18350e6e68bf80a9c05111a57fa903a34530fe5b`. Cloud logout and the private local
Bot API's `getMe` succeeded before switching transport back. Rollback must retain
the local Bot API endpoint, including Telegram's ten-minute cloud-login restriction
after logout. API and gateway health passed; worker, scheduler and local Bot API
remained running. No database migration was required.

The source configuration sample now exposes session-account/key fields, and
configuration validation rejects an account without its encryption key. This
additional validation is for the next application-image rollout; the incident
was resolved by the private configuration restoration. Offline verification:
219 tests passed, 61 integration tests skipped; scoped Ruff and Pyright passed.
Future configuration migrations must compare source-session settings, source
fallback, upload transport/limits and enabled product flags against the active
private configuration before restarting processes.


### Follow-up: playlist object persistence

A subsequent server check streamed the two previously delivered playlist MP3s
back from Arvan and computed SHA-256 over every byte, without retaining another
local media copy. Both matched the durable manifest and S3 checksum metadata:
`The Weeknd - Blinding Lights.mp3` (4,778,540 bytes) and
`Ed Sheeran - Shape of You.mp3` (5,666,315 bytes). Both original ordered Telegram
receipts remained present, and the original local artifacts were absent.
The full object-read verification took 4.04 seconds. The bucket reported no
lifecycle configuration; application artifact cleanup has no S3 delete path.

Two fresh admissions of that same Spotify playlist subsequently failed with
`source_unavailable` after 53.44 seconds and `matching_track_unavailable` after
6.20 seconds; neither produced a Telegram receipt. The earlier successful
sample does not establish stable fresh playlist extraction. Existing archived
media remained intact despite these failures.

Content hashes currently deduplicate storage writes. At the time of this follow-up, Downloads did not look
up an existing successful source URL/playlist manifest before invoking the
source adapter. Fresh duplicate requests could therefore fail even when an
earlier copy was safely archived. The owner-scoped restore implementation
described below addresses that missing reuse path. Fourteen relevant object-storage, messaging and personal
playlist unit tests passed; these are separate from the live provider results.


## Restore repeat downloads from object storage

Downloads now looks for a completed, positively receipted request belonging to
the same owner before invoking a source adapter. Matching uses the exact input
URL; personal playlists must also have the same ordered member URLs. Collection
members require their own confirmed ordered receipts. An owner-scoped MySQL
index bounds lookup of recent candidates.

Storage restores archived objects as a bounded stream to the new attempt's
private temporary files, computing SHA-256 incrementally and verifying exact
sizes before delivery. Hashing and boto3 network/disk I/O run in a background
thread; progress and database operations remain on the owning event loop.
Cancellation waits for background work to stop and removes partial files.
Missing/unavailable or corrupt archives fall back to normal source extraction;
cancellation and resource-limit failures do not silently fall back. Admission,
quota reservation, ordered delivery, ambiguity handling and background archival
still use the normal durable pipeline.

An unchanged personal playlist can restore its whole saved snapshot. An edited
playlist can reuse members previously completed as individual URL requests;
otherwise those members use the source adapter. Links with different spellings
or another owner's downloads are not shared. This does not synthesize an updated
Spotify/provider playlist catalogue from a previously cached snapshot.

`downloader.artifact_cache_seconds` defaults to 86,400 seconds since the prior
completed request; zero disables lookup. This is a sliding request-reuse window,
not an upstream freshness guarantee or an object-retention policy. Archived
objects remain retained independently. Deployment requires the additive Alembic
index revision `9d5f3b02c841`; rolling application code back can leave the index
in place. Live verification of this change is recorded after rollout below.


### Live restore verification — 2026-10-15

Earlier cached-download application/source release:
`ade60bcb8e754fd7dbb84981bb1dcc7d9b272125`; MySQL revision:
`9d5f3b02c841`. All four application image labels matched. Existing private
settings were retained; only their release fields changed. Dependencies matched
the verified parent release and were not upgraded.

| Repeat request through normal admission and native worker | Result | Bytes | Completion observation |
| --- | --- | ---: | ---: |
| Previously failing Spotify playlist URL | Two ordered MP3s | 10,444,855 | 8.01 s |
| YouTube: Me at the zoo | MP4 | 744,360 | 1.56 s |
| Personal playlist created through the bot's backend use cases | Ordered MP4 and MP3 | 12,405,394 | 5.15 s |
| Personal playlist with the member order reversed | Ordered MP3 and MP4 | 12,405,394 | 5.70 s |

All seven files received positive Telegram receipts. Ordered member receipts
increased in the requested order. The YouTube account's last-transfer timestamp
was unchanged across these tests. Fresh extraction/matching availability is
not inferred from cache success.

Independent full-object reads verified SHA-256 and sizes for the five distinct
objects referenced by these requests. Every object predated rollout, so none
was overwritten; reversing the personal playlist reused the same keys in
reverse order. New archive manifests were persisted and all corresponding local
media removed. Temporary test playlists were deleted; durable job/receipt and
archive evidence was retained. No ZIP was sent.

API/gateway health passed, worker/scheduler stayed running, and the new
containers had zero restarts/OOM events. Worker cgroup peak, including operator
verification processes, was 341,667,840 bytes. The two native async tasks, one
Telegram upload and one heavy extractor limits were retained. Offline/native
verification: 288 tests passed against isolated MySQL/Redis, plus scoped Ruff
and Pyright checks. Rollback may retain the additive lookup index and must keep
the restored private local Bot API/authentication settings.


## Per-track Spotify collection execution

Canonical Spotify album and playlist requests now use a durable catalogue snapshot
and one independently admitted track at a time. There is no application cap on the
number of Spotify members or the sum of their sizes. A native Papilio Tasks group
(`downloads.spotify.v1`) plans and advances the collection; the existing transfer
group downloads and sends each MP3 before the next track is admitted. Each
completed track is archived independently through the existing storage outbox.
The complete ordered catalogue must be available; incomplete source metadata is
rejected rather than silently shortened. A source response-size safety bound
still applies, and public Spotify pages may omit members of large collections.

Spotify transfers retain a per-file byte/time/disk boundary and the deployed
local Telegram Bot API's 2 GB per-file ceiling. They are exempt from account byte
quota. The reservation ledger still records each transfer and its delivery
evidence, but neither reserves nor charges the account bucket for these jobs.
Other sources keep their existing quota policy. Pure Spotify personal playlists
are also exempt; mixed-source personal playlists retain the normal policy.

The next track is staged in the same transaction as completion of the preceding
track. Duplicate events cannot advance the cursor twice. Definite download
failures permit the other members to proceed and leave a failed/partial parent;
an unknown Telegram send halts the chain. Recovery repairs interrupted child
handoffs in bounded batches. The existing two workers, single Telegram upload,
and heavy-extractor semaphore remain in place.

Native MySQL tests cover a 101-track snapshot and
3,030,000,000 aggregate bytes using simulated delivery state, quota exemption,
replayed events, cancellation/ownership, definite failure, and ambiguous sends.
This state simulation is not a live 101-track download benchmark. Live tests on
the preceding release delivered the complete two-track playlist
`2AkYG9bRC20QiiwWHJCunT` (10,444,855 bytes, 43.44 s) and all 14 MP3 members of
Kevin MacLeod's *Comedy Scoring*, album `4T7ySI8WnL9PAL6D6Ss9kf`
(38,252,749 bytes, 181.81 s), with a positive Telegram receipt for every member.
The final per-track rollout verification is recorded below.


Spotify source transfers now retry eligible pre-delivery failures up to
`downloader.spotify_transfer_attempts` (default 3), with asynchronous backoff
`spotify_retry_seconds` (default 1). The original transfer deadline and the same
heavy-extractor semaphore cover every attempt. Security failures, cancellation,
login requirements, storage exhaustion, integrity failures and uncertain Telegram
sends are not retried by this policy. No quota or Telegram delivery operation is
repeated during a source retry. Long catalogue titles retain their complete
snapshot while the job display filename is bounded to its database column.
Metadata parent jobs are excluded from source file totals, including one-track
albums. The full isolated suite now passes 310 tests, with scoped Ruff/Pyright
checks. Post-rollout verification is recorded below.


Repeat Spotify collections can also reuse the requesting owner's previously
completed catalogue snapshot for `artifact_cache_seconds` (24 hours by default).
This avoids a Spotify metadata lookup before the child artifact cache is checked.
Only complete, positively acknowledged snapshots qualify; other owners and
partial collections do not qualify. The snapshot reflects the earlier membership
until expiry; setting `artifact_cache_seconds: 0` disables both caches.


### Verified server release — 2026-10-16

Application/source release: `5b4bea1ae5b1d581aae37f2418c2ef75f0c60af6`.
Both application image labels and all four running processes matched this release;
MySQL Alembic revision is `b4c871d209a3`. All 357 archived source files were
SHA-256 checked against committed source before image construction. Dependency
manifests matched the verified parent; no framework or extractor pin changed.

| Normal admission and native task execution | Confirmed MP3s | Bytes | Observed completion |
| --- | ---: | ---: | ---: |
| Fresh Spotify track: Master of the Feast (`7zqYgxwYuA7SHPpU7zHOIc`) | 1/1 | 5,479,488 | 16.98 s |
| Playlist `2AkYG9bRC20QiiwWHJCunT`, from verified cached members | 2/2 | 10,444,855 | 10.36 s |
| Comedy Scoring, album `4T7ySI8WnL9PAL6D6Ss9kf`, from verified cached members | 14/14 | 38,252,749 | 40.49 s |
| Repeating the same playlist again | 2/2 | 10,444,855 | 8.25 s |

All 19 files had positive Telegram receipts in member order. Every corresponding
reservation was quota-exempt and committed with the delivered byte count.
Repeating each admission key returned its existing job. Catalogue snapshots and
member artifacts were reused for the cached requests; the YouTube account's
last-transfer timestamp did not change across those requests. The fresh track
used extraction on the deployment server. Cached results do not establish fresh
availability of every public track or arbitrarily large Spotify catalogue.

All 19 archive references were persisted and their local media removed.
Independent full-object GETs verified SHA-256, exact size and FFprobe MP3 codecs
for all 16 distinct objects (48,697,604 bytes). Repeated deliveries reused the
content-addressed objects. No ZIP was sent. API and bot readiness passed; worker
and scheduler remained running, with zero restarts and zero OOM events. Worker
cgroup peak including operator verification processes was 517,808,128 bytes.
Other applications and the existing local Telegram Bot API remained running.

The complete isolated MySQL/Redis suite passed 310 tests; scoped Ruff, formatting
and Pyright checks passed. Host bounds remain two async worker tasks, one Telegram
upload and one heavy extractor. Rollback to the preceding per-track release can
retain the additive schema, after draining work. Returning to a pre-exemption
release additionally requires reconciling held exempt reservations and pending
Spotify group messages; do not downgrade away their schema while they exist.

Instagram extraction retries transient `source_unavailable` and `transfer_failed`
failures before delivery, within the existing outer transfer deadline. The bounded
attempt count and asynchronous delay are configured by
`downloader.instagram_transfer_attempts` (default 3) and
`downloader.instagram_retry_seconds` (default 1). Authentication, integrity,
cancellation and network-boundary failures are not retried. Unknown Telegram
sends retain their existing recovery semantics. Public stories and highlights
must not be described as universally available: at that investigation, server
probes of the provided story and public sample accounts returned `login_required`
without an Instagram session. The later story/highlight repair is documented
below. A fresh YouTube MP4 and the previously failing Instagram reel both
succeeded on the preceding production release during this investigation.

Production verification on 2026-10-16 used runtime release
`fd02f05e96c1725a93777b1d50149b0db57bff87` and fresh URL keys:

| Live input | Delivered result | Admission through completion |
| --- | --- | --- |
| Previously failing Instagram reel | MP4, 3,098,268 bytes | 39.02 s |
| Instagram photo | JPG, 101,782 bytes | 7.25 s |
| Instagram photo carousel | All 5 images, 341,593 bytes | 9.27 s |
| Instagram video carousel | All 3 videos, 3,526,792 bytes | 9.22 s |
| Big Buck Bunny, approximately 10 minutes | MP4, 59,273,334 bytes | 23.56 s |

All 11 files had positive Telegram receipts; collection receipt order was
verified. Full S3 downloads matched SHA-256 and byte counts for all 11 objects
(66,341,769 bytes), FFprobe accepted every object, and local artifact copies
were removed after archive persistence. The isolated MySQL/Redis suite passed
317 tests. Changed-file Ruff, formatting and Pyright passed. All four runtime
images and API readiness matched the release, with zero restarts/OOM events.
These successful samples do not certify every public Instagram URL: the actual
submitted story and public story/highlight samples still failed without a
session. Anonymous profile API probes also returned HTTP 429; a web page HTTP
200 without media data does not constitute a successful extraction. No
unverified external provider was enabled and no universal availability claim
is made. Pinned dependencies and the heavy extractor limit are unchanged.

For URLs outside the named source list, a non-file response from the bounded
direct downloader now invokes the existing page extractor. This supports video
pages rather than requiring a raw media URL. Only `direct_link_required` starts
this fallback; unsafe addresses, oversized/incomplete transfers, cancellation
and network failures do not. Page extraction shares the application-scoped
heavy extractor slot with YouTube/Spotify because a page may embed those engines.
Both paths remain inside one transfer deadline and retain all DNS, redirect,
connection, scratch-disk and file-size checks. Direct files still use their
original streaming/normalization path. This is extractor support, not a promise
that inaccessible, expired or DRM-protected media can be downloaded.

Live checks on runtime release `1654f34cf8647231f159486fb701f2fe134fbea1`
(2026-10-16) exercised a fresh W3Schools HTML video page: both videos were sent
as MP4, 563,284 bytes total, in 14.68 seconds. Fresh YouTube and Instagram reel
requests also completed (744,360 bytes / 19.50 seconds and 3,098,268 bytes /
40.95 seconds). Four positive Telegram receipts, collection receipt order,
MP4 names/containers, full S3 GET SHA-256/size checks and local cleanup passed
for all four resulting objects (4,405,912 bytes). The separate Vimeo 76979871
sample failed with `login_required` and produced no receipt; it is not counted
as a working provider. The isolated database/Redis suite passed 325 tests;
changed-file Ruff, formatting and Pyright passed. Runtime image labels and
readiness matched the release; no automatic restarts or OOM events occurred.

Story/highlight investigation found an anonymous web-client path on the desktop
that returned the actual requested story, a photo and highlight membership.
The server independently downloaded the referenced full 9.587-second H.264/AAC
video and original JPEG through its bounded source adapter. Those were source
probes, not successful original-story admissions or Telegram delivery checks.
An isolated browser on the server returned `CAPTCHA_REQUIRED` from that web
provider; its measured memory peak was 462,229,504 bytes without OOM. The
experimental browser is not enabled in the bot. Original-story and highlight
support is still unresolved in the deployed application; neither an HTTP 200
metadata page nor a desktop-only result is reported as production completion.


### Public media metadata

Source extraction preserves versioned public metadata for individual files and
collection members: captions/descriptions, creator, available engagement counts,
dates, dimensions, duration and selected provider-specific facts. Unavailable
values stay absent; zero counts remain zero. Spotify metadata comes from its
catalogue rather than borrowing engagement counts from its audio match.

An additive Alembic revision stores snapshots in nullable JSON columns on jobs
and delivery items. Ordered delivery treats member metadata as immutable.
Owner-checked detail pages retain long captions; cached artifact restoration
retains the original snapshot and its capture time. Legacy Spotify audio cache
hits refresh public catalogue metadata without downloading the recording again;
this optional refresh shares the existing heavy extractor slot, has a bounded
deadline, and cannot turn a successful cache restore into an audio download.
Other legacy cached files may lack metadata until a fresh extraction.
Raw extractor responses, credentials
and signed media URLs are excluded from these snapshots.

Available artwork is fetched through the extractor's public network boundary,
converted to a bounded JPEG snapshot, and retained with the metadata. Video
covers and audio thumbnails travel with the original media send, preserving its
single receipt and unknown-outcome rules. Artwork failure cannot trigger a
second media send. Spotify artwork accepts both public `coverArt.sources` and
embed `visualIdentity.image` catalogues. Incomplete legacy artwork is refreshed
without another audio download; recorded artwork outcomes avoid repeated lookups.
Public metadata uses a compact caption and a styled details
button; longer descriptions are paginated inside the bot without another
download. Private owner checks are not bypassed by a forwarded button.

Local verification includes real MySQL persistence/ownership/immutability,
HTML and long-caption handling, artwork conversion and cleanup, validation,
and ambiguous-send behavior. Production verification is recorded separately
below after deployment; offline checks alone do not certify live providers.


#### Metadata regression verification

Verified running source: `83f3e7e4260451271e73efe9eb51c588cbdea74b`.
Schema: `c9d210ae7440`. Verification ran on 2026-10-16 UTC / 2026-10-17 Tehran.
API and bot readiness returned the exact running release. API, bot, worker and
scheduler image labels matched, with zero restarts and no OOM. Other host
applications and the independent local Telegram Bot API remained running.

The initial server matrix on `c36a8df` used normal admission, production workers
and the authorized owner's Telegram chat:

| Case | Positive file receipts | End-to-end seconds |
| --- | ---: | ---: |
| YouTube MP4 with caption, statistics and cover | 1 | 18.73 |
| Instagram reel with caption, statistics and cover | 1 | 38.95 |
| Instagram original photo with caption | 1 | 6.21 |
| Instagram three-video carousel, ordered, individual covers | 3 | 10.30 |
| Spotify track with original catalogue artwork | 1 | 22.62 |
| SoundCloud MP3 with artwork and available counts | 1 | 17.61 |
| Pinterest original image with metadata | 1 | 7.38 |
| X photo/two-video post, ordered, with metadata | 3 | 22.49 |
| TikTok MP4 with caption, counts and cover | 1 | 5.36 |
| RadioJavan MP3 with available metadata and artwork | 1 | 8.27 |
| Direct MP4 | 1 | 3.16 |
| HTML page containing two videos | 2 | 11.54 |
| Complete two-track Spotify playlist | 2 | 10.35 |
| Exact repeat of the Instagram reel, metadata/artwork preserved | 1 | 4.19 |

The first Spotify playlist reused legacy audio without metadata. Subsequent
server tests verified catalogue-only enrichment, then the embed artwork schema
fix. On the final running release the same complete playlist delivered both
MP3 files with both covers and metadata in **20.57 seconds**. Fresh YouTube and
Instagram reel requests again delivered MP4, captions, statistics and covers in
22.98 and 38.13 seconds respectively. The supplied single-track Farshad album
also delivered its complete MP3 and artwork (5,586,067 bytes, 17.58 seconds) in
the preceding regression run. These observations include provider/network and
Telegram time; they are not throughput guarantees or universal source claims.

A newly created personal playlist combined previously verified music/video,
changed their order, and delivered MP3 then MP4 with two independent positive
receipts, covers and metadata in **10.44 seconds**. Its only-new action correctly
rejected already delivered members. The temporary playlist was then deleted;
other playlists were preserved.

Across these runs, **31 file deliveries** had positive Telegram evidence. Full
Arvan GET/size/SHA-256/FFprobe verification covered all 31 file references,
**103,058,275 bytes** total, in two serialized audits. All corresponding local
artifacts had been removed; 21 JPEG cover snapshots passed integrity bounds.
Metadata detail ownership checks rejected a different owner. No ZIP was sent.

Offline verification: **342 tests passed** against isolated MySQL/Redis,
including metadata ownership/immutability, cache enrichment, complete long-text
pagination, artwork conversion, schema compatibility, heavy-slot sharing and
ambiguous-send behavior. Ruff, formatting of the changed Python files and
Pyright passed. Temporary local test containers were stopped.

At the time of this metadata release, Instagram stories/highlights and the
previously recorded Vimeo server failure remained unresolved. The subsequent
story/highlight repair is verified below; Vimeo is outside that repair.
No desktop helper or browser dependency was enabled. Rollback to `9be0eab`
requires draining active work and retaining the additive nullable JSON columns;
artwork availability remains in the existing version-one facts extension.


### Instagram story/highlight extraction repair

Stories keep the native Instagram adapter first. If a public story URL cannot
be resolved there, Sources can request the ordinary public viewer catalogue
using bounded HTTP polling inside the existing extractor child. No browser,
desktop relay, Instagram account session or additional runtime dependency is
required for this fallback. The requested account must match a public response;
a specific story ID must match exactly. Photo originals and video media remain
separate, with ordinary media request headers and optional video artwork.
Missing, duplicate or incomplete collection members fail rather than being
substituted with thumbnails. Public availability still depends on the upstream
provider and cannot be guaranteed for every account or expired story.

Highlights request the complete native media API directly using the supplied
highlight ID, avoiding an unnecessary dependency on login-wall HTML. Only an
explicitly public account and a nonempty, unique member list are accepted.
A tested anonymous alternative
reported 17 members where the native source returned 19, so that incomplete
alternative is deliberately excluded. FFmpeg progress may initially report
`out_time_us=N/A`; this now waits for numeric progress instead of aborting a valid
video conversion. The native story extractor also fails explicitly when a video
member has no formats, preventing its previous silent omission from highlights.
No queue, billing, delivery retry, schema, package pin or host concurrency policy
is changed. Existing non-Spotify collection, per-file, time and disk boundaries
remain active; collections are rejected rather than truncated above those bounds.

Production release `058e9df34ce1cb39ac9ce2a38aae0d1ee736d83f` was verified on
2026-10-17 (Tehran) with the unchanged schema `c9d210ae7440`. Nine ordinary
admission cases produced **33 positive Telegram file receipts**:

| Case | Files delivered | End-to-end seconds |
| --- | ---: | ---: |
| Exact public story video | 1 MP4 | 11.37 |
| Exact public story photo | 1 JPEG | 7.24 |
| Complete public story feed | 7 photos/videos | 31.73 |
| Complete public highlight | 19 photos/videos | 160.70 |
| Second public highlight | 1 JPEG | 4.30 |
| YouTube regression | 1 MP4 | 19.59 |
| Instagram reel regression | 1 MP4 | 35.88 |
| Spotify album regression | 1 MP3 | 15.58 |
| Exact story video repeat | 1 MP4 | 2.14 |

Receipts and collection ordering were independently read from MySQL. All 33
Arvan artifact references passed full GET, byte-size, SHA-256 and FFprobe checks
(33,752,668 bytes); all associated local artifacts had been removed. Fifteen
bounded JPEG artwork snapshots passed integrity checks. The exact repeat retained
the original metadata snapshot and the same content-addressed object, with a
separate positive delivery receipt. No ZIP was sent.

The owner's unrelated active request temporarily held a normal quota reservation;
non-Spotify test admissions correctly waited for normal availability. Quota
counters, reservations, ownership and subscription entitlements were not reset.
Spotify remained exempt under its existing policy.

During highlight transfer, ten API readiness requests measured median 9.28 ms
and maximum 134.19 ms; ten gateway health requests measured median 4.49 ms and
maximum 9.43 ms. These are sampled internal HTTP timings, not a universal latency
guarantee. The full isolated MySQL/Redis suite passed **362 tests**; Ruff,
changed-file formatting and full Pyright passed. Temporary local test containers
were stopped. All four deployed processes matched the source revision, API and
bot health checks passed, and restarts/OOM counts were zero. No browser or desktop
helper was enabled. Rollback restores `83f3e7e` after draining active work and
retains the already-existing additive JSON schema.

These live results establish the tested public URLs and observed complete
catalogues. They do not guarantee permanent upstream access, expired/private
stories, or every possible public account.


### Playlist catalogue and concurrent progress repair

Spotify's ordinary server-rendered playlist page may contain only 30 rows while
advertising 50. Sources can use the same playlist's complete public Embed list
when its identity, advertised total and initial ordered track prefix match.
Duplicate songs remain separate positions. An incomplete or mismatched snapshot
still fails; previews are never used and no fixed Spotify member cap is added.
Per-track extraction retains full track metadata and existing source matching.

SoundCloud's fragment downloader invokes progress callbacks on parallel threads.
Concurrent writers previously shared progress.tmp and could remove another
writer's file during rename, aborting a valid playlist after a variable number of
songs. ExtractionProgress now protects its snapshot state and atomic publication
with a reentrant child-local lock. Fragment transfer concurrency is unchanged.
No new service, browser, dependency, database schema or delivery retry is added.
The first production retest delivered all 16 SoundCloud tracks, 49/50 tracks
from the Persian Spotify playlist and 43/50 from the English playlist. Full
Arvan GET, SHA-256, size and FFprobe checks passed for all 108 delivered MP3s;
each had positive Telegram evidence and its local artifact was removed.
The Spotify collections remain partial; catalogue success is not complete delivery.

Further source matching now examines at most ten YouTube results rather than
three. Known collaborator credits and a trailing Bonus Track label are separated
from the recording title, while the credited collaborator must still appear in
the candidate identity. Remix/live/other version checks and the three-second
duration boundary are unchanged. A credited duet cannot match a solo recording.
Three new regressions reproduce these failures. All 370 isolated native tests,
scoped Ruff and full Pyright pass. Source-only production probes retrieved six
of the eight initially failed tracks with these matching changes. After deploying
31b8355, all six were admitted again through the normal authenticated API and
completed with positive Telegram receipts. Full Arvan GET/SHA-256/size/FFprobe,
cover and local-removal checks passed for these six additional MP3s (26,939,085
bytes). Combined live evidence covers 114 delivered files: SoundCloud 16/16 and
98 of the two Spotify playlists' 100 tracks. The six explicit retries are separate
jobs; the earlier partial parent records were not rewritten as completed.

Charlie Puth's Attention and Yas's Sarbaz E Vatan remain unmatched under the
preserved recording-identity/duration checks. These two Spotify playlists are
therefore not claimed fully successful. This is evidence for the tested URLs,
not a guarantee that every upstream recording is accessible.

### Shared Pinterest links

Pinterest short links can redirect to `/pin/<id>/sent/`. The Sources adapter
accepts this shared-pin suffix, including title-prefixed pin paths, and checks
that the resolved host belongs to pinterest.com before requesting that exact
pin's metadata. Existing redirect, public-network, byte, time and media-integrity
boundaries remain in place. Videos use their actual formats; cover images never
replace a missing video. Collection support and delivery retry rules are unchanged.

Regression tests reproduce the rejected shared links and unrelated redirect
hosts with the pinned native video extractor. A source-only probe on the server
retrieved and verified the previously failing short link's complete 14.5-second
MP4 (471,898 bytes) in 7.71 seconds. This probe did not send a Telegram message;
production rollout and normal-admission provider verification are recorded
separately after completion.

Production source release `0540e1d8adba3af89466d3a01ec81e76489d1d72` was verified
on 2026-10-18 (Tehran), with schema `c9d210ae7440` unchanged. All 381 isolated
native MySQL/Redis tests passed, together with scoped Ruff, changed-file formatting
and full Pyright. Thirteen fresh normal-admission cases tested every listed
provider, using distinct URLs to exercise retrieval rather than artifact reuse:

| Case | Delivered files | End-to-end seconds |
| --- | ---: | ---: |
| Shared Pinterest video | 1 MP4 | 10.53 |
| Pinterest original photo | 1 JPEG | 6.18 |
| YouTube video | 1 MP4 | 17.50 |
| Instagram reel | 1 MP4 | 38.09 |
| Instagram photo collection | 3 JPEGs | 17.40 |
| Instagram highlight | 1 JPEG | 4.17 |
| SoundCloud audio | 1 MP3 | 12.33 |
| Spotify audio | 1 MP3 | 13.47 |
| X mixed post | 1 JPEG and 2 MP4s | 9.32 |
| TikTok video | 1 MP4 | 10.31 |
| RadioJavan audio | 1 MP3 | 7.17 |
| RadioJavan video | 1 MP4 | 11.33 |
| Direct video | 1 MP4 | 5.18 |

An additional explicitly authorized retry sent the exact originally failed
Pinterest link to its original requester in 7.79 seconds, with a positive receipt.
The previous failed record was retained. Across all 14 completed jobs, independent
native MySQL reads confirmed **18 positive file receipts**, ordered collections
and committed quota evidence; Spotify retained its existing byte-quota exemption.
All 18 Arvan references passed full GET, size, SHA-256 and FFprobe checks
(64,190,281 bytes), 13 cover snapshots passed JPEG checks, and corresponding local
artifacts were removed. These results cover the tested public samples.

All four application processes reported the exact source revision, API and gateway
health/readiness passed, restarts and OOM counts were zero, and internal ports
remained unpublished. Existing Telegram Bot API and unrelated host applications
were preserved. During transfer, ten internal API readiness requests measured
median 8.96 ms / maximum 66.63 ms; ten gateway health requests measured median
4.84 ms / maximum 11.52 ms. These are sampled internal HTTP timings. Rollback
requires draining active work and restoring the previous `31b8355` source images
and private release markers; the unchanged additive schema is retained.


### RabbitMQ task transport and Redis queue recovery

The Redis stream previously retained acknowledged entries indefinitely. On the
inspected host, 99,238 historical entries filled its 32 MiB no-eviction limit,
rejecting new task publications despite green container health. Recovery removed
only acknowledged entries with Redis 8.2 ACKED deletion; pending and unread
messages were retained. Memory fell to approximately 1.8 MiB and consumption
resumed. This is a transport-capacity failure, not an extractor speed benchmark.

Native Papilio RabbitBroker/RabbitRegistrar/RabbitScheduler now carry download,
Spotify advancement, archive and recovery work. The durable quorum queue uses
publisher confirmations, native acknowledgements and prefetch two. Existing
MySQL outbox/inbox, attempt tokens, unknown-send handling, quota and heavy-source
concurrency are unchanged. Redis retains scheduling and 300-second results;
the old stream volume is preserved for rollback, not used for new downloads.

The RabbitMQ 4.2.4 image is digest-pinned. Its dedicated container exposes no host
ports, has stable node identity and a private data volume, a 256 MiB container
limit, a 128 MiB broker memory watermark and a 1 GB free-disk watermark. Private
credentials belong in ignored rabbitmq.conf and config.yml. RabbitMQ may apply
backpressure during an outage; MySQL intents remain recoverable.

The existing framework pins are unchanged. Added adapter pins are
taskiq-aio-pika 0.6.0, aio-pika 10.1.1, aiormq 7.2.2, aiostream 0.8.1 and pamqp
4.0.1. deploy/api-rabbit.Dockerfile adds only these pinned dependencies to a
verified parent runtime; ordinary source-only overlays still require unchanged
manifests. Local component integration verified that a confirmed task survived a
real RabbitMQ restart and that the actual beat/worker executed a scheduled task.
Production release 81c7566 is active on all four application processes, with
healthy API/gateway, zero restarts/OOM and Alembic c9d210ae7440 unchanged. The
RabbitMQ quorum queue has a live consumer and was observed with zero ready and
unacknowledged messages. The old Redis stream stayed at 463 entries after cutover.
The isolated component test also restarted the broker while a worker was live;
after the native channel restored, consumption resumed and beat execution passed.
Publishing while a channel is unavailable may defer; the durable MySQL outbox
remains authoritative during that window.

Actual normal-admission downloads from YouTube, Instagram and Spotify completed
and reached Telegram. Fresh independent MySQL reads confirmed four positive
receipts (including one repeat), four matching completed inbox attempts and four
acknowledged download envelopes. Full Arvan GET/hash/size/FFprobe checks passed
for all three distinct media files, totalling 7,264,688 bytes; local artifacts
were removed after archive persistence. The repeated YouTube file used the same
archived content object and completed in about 4 seconds. Existing VIP allowances
were preserved. Other host applications and the local Telegram API were retained.

Cold end-to-end observed times were 77.83 seconds for YouTube, 114.02 for
Instagram and 44.61 for Spotify; first observed transfer states occurred within
approximately 2–4 seconds after admission. Polling resolution was two seconds,
and the third request waited for the existing account capacity before admission.
These are sample observations on a shared 2 GiB host, including operator checks,
not a general throughput benchmark. Memory pressure was observed during the cold
concurrent tests. The queue outage is repaired; cold source performance remains
a separate follow-up and is not represented as solved by replacing transport.


### Library playlists and audio identity

Delivered individual MP3/MP4 files expose playlist-add actions. Playlist views show known owned filenames/titles and individual replay buttons. A first playlist can be created during the add flow. Collection-member artifact references remain pending. Audio sends include known performer/title metadata; newly normalized MP3s preserve or receive selected artist/title/album tags without inventing credits.

Production verification on 2a52677 delivered an owned MP3 and MP4 in order in 8.27 seconds; duplicate admission returned the same job. A full SoundCloud recording reached Telegram in 16.47 seconds. Its 5,135,338-byte Arvan object passed a full SHA-256 check; FFprobe confirmed a 213.94-second MP3 with Artist `Forss` and title `Flickermood`. Receipt, inbox and outbox evidence were verified independently. These are sample observations, not throughput guarantees.

The music search/discovery section was removed at the user's request. No catalogue index or ranked search session schema was deployed. Its menu entries, commands, result selection and text-input mode are retired; old buttons receive an explicit retired-feature response. Direct downloads, playlist operations and audio identity are retained. Audio recognition remains unverified on this host (provider HTTP 403) and is not offered as an available user feature.

A diagnostic run inside the bot container during df7826d caused one restart; the bot recovered and subsequent probes ran outside that container. The later 2a52677 processes were healthy with zero restarts at their check. Search-removal release a4c6b50 is active on all four application processes. API/gateway health passed; no restarts or OOM were observed on that release. Telegram default and Persian command menus were read back and contain no discovery commands; the removed search endpoint returns 404. Regression: 415 passed, one separately covered live broker test skipped; Ruff and Pyright passed. The removal introduced no schema change.

### Output quality and capacity

Sending a link opens an output selector: MP4 ceilings of 360p, 480p, 720p or
1080p, or MP3 audio at 128, 192 or 320 kbps. Source availability and existing
byte/time limits still apply. A higher MP3 bitrate does not recover missing
source detail. Saved preferences apply through the default button. The most
recent unsubmitted selection card stays active; accepted downloads remain durable.
Output intent persists through recovery, replay and Spotify child jobs, and cached
artifacts are matched by owner, source and profile. Equivalent YouTube share/watch
links without content-changing options share a canonical cache identity.

A controlled local ASGI/MySQL/native Rabbit producer benchmark used 5,000 owners
and 50 concurrent requests: 5,000 status reads succeeded (p95 642 ms); admission
accepted 20 and rejected 4,980 at the existing global capacity guard (p95 792 ms).
The test ran without transfer workers or Telegram sends and does not establish
production download throughput. Current limits remain two worker tasks, one heavy
extractor and one Telegram upload. The shared 2 GiB host is not validated for
5,000 concurrent downloads; queue limits and worker resources must be sized from
measured arrival rates and real transfer times before raising these limits.

Production verification on the shared VPS exercised all output profiles, direct
video-to-MP3, SoundCloud MP3, Spotify album handoff, and same-profile YouTube share
link reuse. A controlled same-video comparison measured 20.16 s with JavaScript
JIT disabled versus 12.36 s enabled, with peak container memory 463.0/490.3 MiB
and no OOM. The server and sample config now use `source_js_jitless: false` within
the existing 768 MiB worker limit and one-heavy-extractor slot. Actual cold HD
requests took 15.7–17.7 s through Telegram; cached samples took 3.1–7.6 s. These
are sampled source/host observations, not guarantees for arbitrary videos or
5,000 simultaneous transfers. An unavailable upstream test video remained a typed
failure; no preview, substitute file or automatic uncertain-send retry was used.

Quality cards use a lightweight, authenticated source-options endpoint before
admission. Spotify/SoundCloud, recognized Radio Javan audio paths and explicit
audio-file links offer MP3 128/192/320 only (recommended 192); explicit image
links offer original-image retrieval. Video links retain MP4 ceilings and audio
extraction. Opaque/mixed links remain unclassified until extraction; URL hints do
not promise upstream streams or improve source fidelity. Saved video defaults
cannot override an audio card, and admission rejects incompatible known-input
profiles before reserving quota or staging durable work. Existing accepted jobs
and their persisted profile identities are preserved.


### Optional channel and support reminders

The engagement capability stores opt-out preferences, daily/weekly campaigns,
batches and per-recipient delivery evidence in MySQL. `downloader.reminders`
is disabled by default. The production policy invites non-members of
`@amupouya_portal` nightly at 21:00 Asia/Tehran and sends a separate voluntary
Stars support reminder on Fridays at that time. Channel membership is optional
and never gates downloads. The bot must be a channel administrator to check
membership reliably; an unavailable membership check postpones the invitation.
Membership is checked again immediately before sending.

Each campaign snapshots an audience ceiling and plans at most 1,000 recipients
per batch, with a 60-second pause between batches. Small audiences use one batch.
Messages are paced individually (default 0.5 seconds apart), with bounded native
Papilio Tasks jobs on the existing RabbitMQ transport. Bot network calls run
outside database transactions. Concurrent claims use database row locks and
attempt tokens; a crashed or timed-out send becomes unknown and is never
silently retried. Explicit Telegram rate-limit rejections can be postponed.
Blocked private chats are suppressed until the user interacts again.

Every reminder offers a stop button. `/reminders_off` disables both reminder
types; `/reminders_on` enables them again. Starting the bot preserves an existing
opt-out. Existing registered users are seeded by the additive Alembic migration;
new start/link interactions register an audience record through the authenticated
backend port. No downloader, quality, quota or payment rules are changed.

Reminder verification: 459 tests passed with one optional live-provider test
skipped, including native MySQL concurrent planning, a 1,001-recipient two-batch
campaign, concurrent claims, persisted opt-out, stale tokens and unknown-send
recovery. Telegram adapter tests cover members, non-members, unavailable checks,
blocked chats, rate limits, ambiguous sends and authenticated gateway access.
These tests do not claim that a future scheduled broadcast has already run.

### Bounded capacity pipeline (2026-10-25)

The optional pipeline separates native RabbitMQ transfer, delivery, fast-reference,
archive, notification and background lanes. Enable `tasks.separate_queues` with
`deploy/compose.capacity.yml` during a drained cutover. Preparation commits a
separate delivery intent before acknowledging its inbox attempt. Each ordered
member has an immutable step envelope. A started send with a lost response stays
unknown; recovery never automatically repeats it. Legacy envelopes remain valid.

Confirmed Telegram file references are scoped to bot identity, output profile,
cache lifetime and positive completed delivery evidence. A reference hit skips
source extraction, object restore, local hashing and re-upload. An explicit
invalid-reference rejection can start a fresh source attempt; transport ambiguity
cannot. Reference-only receipts do not displace materialized Arvan cache entries.
Signed/authenticated inputs remain owner-scoped. Cross-owner reuse requires
conservative public input eligibility and proven unauthenticated extraction.
Concurrent duplicates retain separate jobs, quota reservations and receipts;
failed or cancelled leaders promote one durable waiter. Recovery repairs waiters
without retrying the original uncertain send.

Personal playlists can advance one member per task, preserving order and parent
quota while allowing other downloads between members. Spotify retains its
explicit collection-size and account-quota exemption. Host limits still permit
only one heavy extractor and one Telegram upload; additional lanes do not imply
additional heavy extraction slots.

Unlisted public video pages use guarded generic extraction and appear under
**Other**. This is an attempt capability, not a guarantee for every site, login,
DRM-protected stream or removed URL. TikTok short links can use a configurable
public resolver through the same DNS/redirect/connection boundary, with at least
1.1 seconds between starts. The resolver is an external availability dependency;
failed responses do not become preview or dummy files.

Verification includes native MySQL handoffs, concurrent duplicate admission,
owner/profile isolation, reference expiry, unknown sends, cancellation and fair
personal playlist advancement. A real Rabbit worker test held an external
Telegram response open while a second transfer reached durable delivery readiness.
Only the external media source and Telegram were doubled in that test.
An opt-in local load test performed **5,000 successful public reference lookups**
with 25 concurrent requests: 20.62 seconds total, 242.5 lookups/second,
p50 93.5 ms, p95 160.3 ms, p99 331.1 ms. Event-loop lag p95 was 6.0 ms
(maximum 272.3 ms). These are local database/cache measurements, not production
provider throughput or proof of 5,000 simultaneous downloads.

Server verification of runtime `827c9d892a3e6a3bf4750e593d2e82be7105d398`
completed after the capacity cutover. The pre-cutover empty-queue worker used
127.3 MiB anonymous memory, with 737.4 MiB available before that probe. All six
application processes matched the release, were running without restart/OOM,
and API/bot health passed. All six new native queues had one consumer and zero
ready/unacknowledged messages at the final check; the empty legacy queue was
retained. The source worker's observed cgroup memory peak was 513.6 MiB within
its 768 MiB limit. No other host application was redeployed.

Real admission, workers, production providers and Telegram delivery to the
owner's authorized test chat produced these sampled end-to-end timings:

| Case | Result | Seconds |
| --- | --- | ---: |
| TikTok `vt.tiktok.com` short link, MP4 | Complete, 696,937 bytes | 32.06 |
| Concurrent same-link request | Telegram reference, no second artifact | 31.93 from its admission |
| Repeat TikTok MP4 | Telegram reference | 1.21 |
| Unlisted direct video, MP4 | Complete, 11,053,548 bytes | 9.76 |
| Unlisted HTML video page, MP4 | Complete, 563,284 bytes | 16.54 |
| Public YouTube video, MP4 | Complete, 744,360 bytes | 18.21 |
| Same YouTube video, MP3 192 | Complete, 457,413 bytes | 12.82 |
| Same-profile YouTube share-link repeat | Telegram reference | 0.83 |
| SoundCloud, MP3 128 | Complete, 3,423,586 bytes | 20.90 |
| Spotify album | All members delivered, 5,586,155 bytes | 25.07 |
| Personal playlist, two valid videos | Both delivered in order | 18.30 |
| Repeat personal playlist | Both reference sends in order | 1.86 |

A separate older YouTube test URL returned `source_unavailable`; a collection
containing it correctly ended partial. These failures remain recorded and were
not substituted with another video. The successful YouTube video/audio cases
used a different available public video. This is a sample matrix, not universal
provider availability or a sustained bandwidth guarantee.

Evidence checks covered 22 parent/member jobs: 18 successful states, three
explicit unavailable-source failures and their partial parent. Ten archived
media files (31,340,934 bytes) were restored from Arvan and independently checked
against SHA-256, byte counts, duration and real MP3/H.264 streams. Six reference
sends had no new artifact or archive manifest. Completed materialized jobs had
positive receipts and acknowledged preparation, delivery-step and outbox records.
The native Rabbit integration additionally verified that a cached reference can
finish while a cold Telegram upload remains blocked.

For this split deployment, retain all three Compose files on future operations:
`docker compose -f compose.yml -f deploy/compose.local-bot-api.yml -f deploy/compose.capacity.yml up -d`.
Production's private `COMPOSE_FILE` records this selection. Rollback retains the
additive schema and must drain or migrate accepted pipeline work before returning
to an older worker. Private configuration, database backups and operational proof
files remain outside Git and deployment archives.

Duplicate coalescing also covers collection members, including an overlapping
member in two independently owned personal playlists. Its native database test
checks a single preparation/upload, an independent reference delivery, ordered
advancement and separate parent quota evidence. The current full regression run
passes 485 tests, with the opt-in cache load test and separately covered broker
restart test skipped in that ordinary run; Ruff and Pyright pass.

Recovery was additionally tested with 205 simultaneous duplicate waiters. It
releases bounded batches of 100/100/5 and selects the oldest remaining dependency
as the next cursor, so an acknowledged cursor cannot strand later batches. A
controlled database ordering fixture failed with the previous lexical-ID query
and passes with the native MySQL window query. The latest full regression is
486 passed, two optional tests skipped. Delivery's shared evidence and dispatch
vocabulary are deliberate exports from its public facade.

The final running release is
`dcbbf1b7958da9d41714bfcc2b1ecd91e39be0ff` (schema `j9e682c53b01`).
All six process revisions and health checks passed with zero restarts/OOM;
each lane had one consumer and every queue was empty at the final check.
A fresh server test completed two overlapping personal playlists in 25.66/26.62 s.
Their four URL members produced six MP4 sends because the shared HTML member
contained two videos. That shared bundle was prepared only once; four file sends
reused Telegram references. Per-step inbox/outbox acknowledgements, positive
receipts and all ordered member hashes matched. The common media matched the
previously stored Arvan object hashes despite the different page URL. The source
report returned nonzero **Other** usage. Only the four playlists created by these
probes were removed afterward; existing playlists, delivery evidence and archived
media were retained.


Latest platform-search runtime verification (2026-10-25):
`b2351fd2d27f279121953650082242649a1cf772`; see **Platform search** above.
This supersedes earlier search-removal UI status only for the newly requested
platform search. The old music recognition/lyrics/discovery routes remain retired.


Latest cover-search runtime verification (2026-10-25):
`a0ebca51b5b94bc4d4fd91180f879dbb64e3b8f4`, unchanged schema `k1f793d64c02`.
Telegram confirmed inline activation on 2026-10-26 and the gateway capability
was refreshed. Live client query/rendering still requires confirmation from the
owner; passing tests or enabling the Telegram flag does not authorize a broadcast.


Latest inline rendering repair runtime (2026-10-26):
`cc948ba9aba14965be43d6c604ccbbcb69651f66`; unchanged schema
`k1f793d64c02`. See **Platform search** for the installed-image gates, actual
latencies and the remaining real-client confirmation.

Production Telegram accepted multiple actual inline answers after rollout:
five results each, observed handler times 3,905 ms then 672, 829 and 686 ms
(including typing debounce). Safe logs record counts/outcomes/timing only. The
new gateway logged no cover AttributeError or traceback during this observation.
This confirms real inline answer acceptance, while visual satisfaction still
requires the owner; it does not prove every cold source query is subsecond.


Search title presentation update (2026-10-26): native inline
article cards retain the title, creator/duration and cover thumbnail in the result
list; selection retains a large image preview above the owner-bound quality
link. This replaces the photo gallery, whose titles Telegram may hide.
YouTube buttons use Telegram red, Pinterest blue, and SoundCloud uses an orange
marker with the default button background because Telegram supports no orange
button style. Spotify search remains pending and is not advertised as available.

Runtime `bc56f29ebc4e5698a80529e400803f9dc7add841` is deployed with
unchanged schema `k1f793d64c02`. All seven roles were healthy, no restarts/OOM,
and every configured queue lane retained one consumer. Seventeen relevant tests
passed; Ruff and Pyright passed. The built gateway image returned five titled
article cards with cover thumbnails, large selected previews and red YouTube
actions against the real API (Telegram answer doubled). Cold source latency is
still variable; the presentation change makes no new speed guarantee.

The user-authorized feature announcement was sent after runtime verification.
Telegram returned positive message receipts for all five eligible recipients;
none failed or remained unknown. Registered notification opt-outs/blocked flags
were excluded. The private campaign ledger fences interrupted sends as unknown
and avoids automatic resends; sends are paced and split into at most 1,000
recipients per batch. Spotify search was not included in the announcement.

Warm-child verification before deployment: 519 tests passed, two optional
checks skipped; 19 focused transport/typeahead tests passed. Timeout, cancellation,
process recycling, slot release and fresh-child recovery are covered.

Deployed correction `4b04adc434626cc45679627a1a339aa475cc6853` passed all
five real API phrases, covers, native continuation, cached-repeat identity and
restricted-selection rejection. Emancipator/Persian/Bonobo/Forss queries took
0.393–0.647 s; the first cold Tycho call took 10.071 s. Its cached repeat was
32 ms. The idle-child exit is removed in the follow-up so routine inactivity
does not discard the ready interpreter/connections. It still has one process,
128-response recycling, per-request deadlines, CPU/input/output bounds and the
same 192 MiB cgroup. No transfer concurrency or host memory limit is raised.
Full correction verification: 521 passed, two optional skips, Ruff/Pyright clean.

Spotify investigation also tested anonymous public web API query paths v1 and
v2: both returned HTTP 403 on this server. The web shell contains no initial
track-search results. No native Spotify search feature is enabled. Current
[Spotify development-mode rules](https://developer.spotify.com/documentation/web-api/tutorials/february-2026-migration-guide)
require an active Premium subscription for the app owner; official access has not
been configured or tested here. Existing Spotify download code is unchanged.

Earlier search-specific verified runtime: `12acc4a96197e9378cebf41299f2418b51a9543c`.
Live verification includes source queries, source continuation, guarded selection,
positive Telegram delivery evidence and the 130-second ready-child check above.
Native Spotify search remains unavailable under the current free/no-key setup.


## Input URL variants

The Telegram boundary accepts public domain/path links without an explicit
scheme, URL/text-link entities and surrounding message text. Personal/shared
playlist input uses the same parser. Active search prompts do not consume bare
download links. The backend still validates URL structure and public addresses.

YouTube mobile/music/watch, youtu.be, Shorts, embed (including youtube-nocookie),
live and legacy v paths share canonical video identities where safe. Playlist,
time and index options remain intact; opaque signed/credentialed URLs and
lookalike domains are not folded into public identities.

When an unknown link redirects to a supported provider, the bounded direct
transport hands the validated destination to the normal provider route before
requesting its landing page. This preserves source authentication, configured
private-engine routing and selected quality. Every actual connection still uses
public DNS/socket checks. Unknown original inputs remain owner-scoped; resolving
to a public provider cannot grant cross-owner artifact sharing. Unsafe redirects
and other failures never trigger extractor fallback. No heavy-slot/upload limits
are raised. This is URL-form support, not a claim that inaccessible media becomes
available. Live server verification is recorded below.

Deployed application runtime (2026-10-26):
`357f42340e8ef04005e7bc0e8a524a2a5d6e6632`, unchanged schema
`k1f793d64c02`. All seven roles passed installed-release/health checks with zero
restarts/OOM and one consumer per configured task lane. Full suite: 543 passed,
two optional skips; Ruff and Pyright passed.

Six actual owner-scoped API admissions completed Telegram MP4 delivery for
mobile/watch with a time parameter, youtu.be sharing, mobile Shorts, nocookie
embed, music.youtube and a public HTTP redirect to mobile YouTube. Each delivered
`Me at the zoo.mp4` (744,360 bytes) with a positive persisted Telegram receipt.
Aliases may reuse confirmed references after canonicalization; this does not
claim six independent upstream transfers. The generic redirect case completed
and its Telegram reference was explicitly verified non-public. The installed
gateway image also normalized a bare mobile URL and obtained video options from
the real API; that boundary check used a synthetic incoming message. No public
announcement was sent. Metadata search regression probes for all three existing
search providers passed before cutover.

## Unknown-source tunnel recovery — 2026-11-09

A WARP container restart can replace its network namespace while Docker leaves
an already-running `network_mode: service:warp` helper in the old namespace.
The shared readiness file can still be fresh in this state. The live incident
showed different namespace inodes, WARP trace HTTP 200, and failed helper egress.
Recreating only `unknown-engine` restored matching namespaces and verified
`warp=on` from the unprivileged helper. Application images, independent helper
and WARP release pins, quotas, delivery evidence and concurrency are unchanged.

`deploy/reconcile_unknown_network.py` detects this specific mismatch after WARP
is healthy and recreates only the running project-owned helper. It uses all four
production Compose files, refuses a pending helper image change, takes a host
lock and verifies the resulting namespace. Stopped services remain stopped.
The accompanying systemd service/timer checks every 30 seconds; install the
script under the existing application root and the units under
`/etc/systemd/system`, then enable
`papilio-downloader-unknown-network.timer`. Disable the timer during deliberate
network/deployment maintenance. Its host Docker access requires root; its output
contains fixed outcomes only. It neither downloads media nor replays jobs or
Telegram sends. Failed requests require a fresh normal admission.

Regression verification: 38 relevant tests passed; Ruff and scoped Pyright passed.
Live source IPC downloaded the public MP4 control (316,684 bytes) and the
previously authorized private input (88,360,593 bytes), both with verified
integrity. Private content was not displayed; temporary probe artifacts were
removed. These checks establish tunnel/source recovery, not a new Telegram
delivery.

Host recovery infrastructure `fba87cce464529b739caec4a28ddf19cfb337f4b` is
installed with the timer enabled. A separate no-network Docker fixture reproduced
namespace loss after a real container restart and verified automatic rejoining,
then a repeated check made no further changes. The repair also passed inside a
64 MiB systemd memory bound. Temporary fixture containers were removed. All nine
production roles passed health checks; API/gateway returned 200, with six active
queue consumers and no ready/unacknowledged work at the recorded check. Existing
application/helper/WARP images remain unchanged. Rollback disables the timer and
removes its units/script; restoring the stranded helper is not required and
would reintroduce the outage. No schema/data rollback is needed.

The separate source-only check of the most recent failed input also succeeded:
108,568,882 bytes in 97.17 seconds, with integrity verified and no content
shown. Probe artifacts were removed, and the temporarily paused transfer worker
was restored. No Telegram test send or automatic replay of failed jobs occurred.
