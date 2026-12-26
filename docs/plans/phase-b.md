# Phase B — The public harpface

The detailed plan for `harpguru-cloud`'s half of Phase B of the
[roadmap](https://github.com/js-jslog/harpguru/blob/master/roadmap-planning/roadmap.md#phase-b--the-public-harpface--30-hrs--both-repos).
The roadmap says what the phase is and why; this file says how this repo's part is being done
and how far it has got. **Ships:** harpguru.com serving the widget's three page types, `/t/`,
`/s/` and `/e/`, deployed from `harpguru` by a GitHub workflow holding no AWS keys.

Planned 2026-11-07, after the design was settled with the user the same day and recorded in
the roadmap: setup links are self-describing URLs made in the app, so **there is no API, no
DynamoDB and no WAF in this phase**. They move to Phase C.

## Status

Update this table in the PR that moves a row. **You** means the user.

| # | Step | Status | Blocked on |
| --- | --- | --- | --- |
| — | `1-phase-b-plan`: this file | **merged** 2026-11-07 | — |
| 1 | `1-pages`: the pages bucket, the `/t/`, `/s/`, `/e/` and `/w/` behaviours, their function, cache and headers policies | **merged** and deployed 2026-11-07; verified in a browser before the merge | — |
| 2 | `1-deploy-role`: the GitHub OIDC provider and the role `harpguru`'s workflow assumes | **merged** and deployed 2026-11-08; deployed and smoke-tested from the branch before the merge | — |
| 2a | GitHub settings in `js-jslog/harpguru`: the `harpguru.com` environment, and variables holding the role's ARN, the pages bucket and the distribution ID | **done** 2026-11-09, by you; proven by `harpguru`'s first deploy, 2026-11-11 | — |
| — | `harpguru`'s first deploy of the widget, on #182's merge | **verified** 2026-11-11: below, under "The first deploy" | — |
| 3 | `1-request-logs`: CloudFront access logs to S3, kept 90 days | **merged** and deployed 2026-11-09; deployed and smoke-tested from the branch before the merge | — |
| 4 | `1-aasa-browser-marker`: the AASA's `/s/*` becomes exactly `/s/`, leaving out the marker `/s/web` | **merged** 2026-11-12; deployed 2026-11-11 from the branch and smoke-tested before the merge | — |
| 5 | `1-privacy-notice`: the request logs stop recording IP addresses, and a privacy notice at `/privacy`; pulled forward from Phase D | **merged**; deployed 2026-11-27 from the branch and smoke-tested before the merge | — |
| — | `harpguru`'s step 7, the app's side of the links: the share sheet, `associatedDomains`, the intent filter on exactly `/s/`, the link picker, and links to `/privacy` | **merged** 2026-11-29 as `harpguru` #186, released as v18.6.0 to open testing; device-tested on both platforms before the merge: deep links work end to end | — |
| 6 | `1-homepage-tuning-link`, after the phase: the landing page links to the tuning library at `/t/major-diatonic`, and gains a card each for the library and the YouTube channel, side by side from 48rem wide. `smoke-site.sh` follows the link | **deployed** 2026-12-26 from the branch, 44 seconds of stack time, and smoke-tested before the merge | — |
| 7 | `1-traffic-script`, after the phase: `infra/scripts/traffic.py`, which counts page views per day or hour from the request logs, until Phase D's Athena table exists. Written to track the user's Reddit post of 2026-12-26 | **branch pushed** 2026-12-26 | — |

**Phase B is complete, 2026-11-29.** Every step of this plan is done, and `harpguru`'s step 7
merged the same day: a `/s/` link opens the app on both platforms, and `/s/web` stays in the
browser. The merge's three workflows all ran green: the release, which tagged v18.6.0 and
queued its builds; Beta App Review's submission for the iOS build; and the widget's redeploy,
whose live bundle carries the privacy link. The findings' "Where Phase B stands", item 4, has
the runs. Promoting v18.6.0 to the stores' production tracks is the user's step, outside this
repo.

**Next up:** the roadmap's "After Phase B: the order, settled 2026-11-29". Its first four items
are `harpguru`'s or the user's. The next work here is its item 5, and it is **undecided**:
Phase D's log-counting half, Glue and Athena over the request logs and a monthly report, before
Phase C, or Phase C first. Ask the user which; a plan file for it, `docs/plans/phase-<x>.md`,
follows the answer.

**Step 6 came after the phase closed**, 2026-12-26, because the site counts as live now that
the app's redesign has been built (`harpguru` #202). The landing page is the one page meant for
people who have never heard of the app. Until this step it had no link into the tuning library,
and with no sitemap, a crawler could reach the library only from outside links. The design was
chosen with the user on a design board. The library is presented as a free product that also
works as a demo, with no tuning count that would go stale. One link is enough, because each
tuning page's drawer links to all the others. A `/t/` index page was considered and turned
down, so `/t/` still returns 404.

**What step 6's diff showed:** both BucketDeployments, `Files` and `AppleAppSiteAssociation`,
got a new source zip and were marked "may be replaced". They read the same zip of
`infra/site/`, so a change to any file there gives both a new hash. The second deployment then
uploads only the AASA. Replacing them only reruns the upload, and CDK keeps the files on delete.
After the deploy, `smoke-site.sh` passed every check, including "the AASA served is this repo's"
and the new library link.

**Step 7 is a stopgap, not Phase D.** It downloads the day folders to `~/.cache` and counts
them in Python. That is fine at tens of views a day but won't scale, and it isn't the report
Phase D plans. Its "people" column leaves out robots that name themselves in their user agent,
and bursts of five or more pages within five seconds from one user agent. Monitors that
pretend to be browsers and call slowly still get through, which is most of the landing page's
steady 20 to 45 views a day. `/t/`, `/s/`, Reddit referrals and library clicks are the columns
to watch. Whether Phase D's log counting comes before Phase C is still the user's call.

**The learning material was refreshed for Phase B's close** on `1-phase-b-close`, 2026-11-29.
The app's side of the links is taught by `harpguru`'s own tutor, in its `docs/learning/`.

## The work in `harpguru`, for reference

Not tracked here, but it shapes what is built here. From the roadmap's Phase B:

- export the harp face from `harpguru-core` as one composed component (blocks the widget)
- the widget, its three page types, and the URL format they share
- the 51 prerendered tuning pages
- the share button and QR code in the app; opening a link app first, with the harp-face choice
- the deploy workflow, which assumes #2's role

**What this side needs from that side:**

- #1, built: **the widget's export puts every file under `/w/`.** A default Expo web export
  uses two prefixes, `/_expo/` and `/assets/`; Expo's base URL setting moves both. Its pages
  are `t/<slug>/index.html`, `s/index.html` and `e/index.html` in the pages bucket.
- #1, built: **the content security policy the pages are served with**, in
  `infra/lib/site-stack.ts`: the bundle's own scripts and fonts, `data:` images, and inline
  styles. A change needs a deploy here.
- #1: **the workflow sets `Cache-Control` on upload**, long and immutable for `/w/`'s hashed
  files and `no-cache` for the HTML, and invalidates the HTML's paths after a deploy.
  CloudFront keeps copies a day otherwise.
- #2: the deploy job runs in the GitHub environment `harpguru.com`, with `id-token: write`
  permission, and assumes the role with `aws-actions/configure-aws-credentials` in
  `eu-west-2`. The role's ARN, the bucket name and the distribution ID are the environment's
  variables `AWS_PAGES_DEPLOY_ROLE_ARN`, `AWS_PAGES_BUCKET` and `AWS_DISTRIBUTION_ID`, made in
  #2a. The role can list but not read objects:
  `aws s3 sync --delete` needs only that, comparing by size and time from the listing.
- #4: the open-in-browser marker. **Named 2026-11-09: the path `/s/web`**, in the findings
  doc's "Phase B: the open-in-browser marker".

## Steps

**1 · `1-pages`.** All in `HarpguruSite`: the behaviours must hang off the existing
distribution, which is the point of having one.

- **A second bucket, `Pages`**, private, behind the same distribution with its own OAC origin.
  `harpguru`'s workflow owns its contents. It is separate because the site's
  `BucketDeployment` prunes its bucket: anything it did not upload, it deletes, so sharing
  would wipe the widget on the next `cdk deploy` here. Nothing in this repo uploads to it.
- **Four behaviours**, ahead of the default:

  | Path | Serves | Headers policy |
  | --- | --- | --- |
  | `/w/*` | the widget's bundle and assets | pages |
  | `/t/*` | one prerendered page per tuning | pages |
  | `/s/*` | one setup shell for every setup link | pages |
  | `/e/*` | one embed shell for every embed | embed |

  How long each is cached is set by the upload's `Cache-Control`, so it is `harpguru`'s
  workflow's choice, within the cache policy below.
- **A viewer-request CloudFront Function maps a path to its object**: `/t/<slug>` to
  `/t/<slug>/index.html`, and anything under `/s/` or `/e/` to that path's one shell. A
  function rather than S3's website hosting, which does index documents but can't sit behind
  OAC.
- **The `www` redirect has to cover the new paths too.** It was attached to the default
  behaviour only, so `www.harpguru.com/t/…` would have been served on `www`, not redirected. A
  behaviour takes one viewer-request function, so the redirect and the mapping are one
  function, `harpguru-viewer-request`, on every behaviour, replacing `harpguru-www-redirect`.
  It also adds the missing slash to `/t`, `/s` and `/e`.
- **The cache key ignores query strings**: AWS's managed `CachingOptimized` policy, which the
  default behaviour already had as CDK's default. The parameters are read by the bundle after
  load, so one cached copy of each page serves every configuration. They still reach the logs
  (#3).
- **Two new response headers policies.** Both keep the site policy's HSTS, `nosniff` and
  referrer policy, and differ in framing:
  - *pages*: `X-Frame-Options: DENY` and `frame-ancestors 'none'`.
  - *embed*: no `X-Frame-Options`, which can't express a list, and
    `frame-ancestors 'self'` plus the partner allowlist. The list starts empty and lives in
    code: it is public by nature, being sent in every response.

  Their content security policy allows the bundle's own scripts and fonts, `data:` images,
  and inline styles, and no `eval`. Checked 2026-11-07 against a real web export of the app,
  a superset of the widget: `index.html` carries an inline `<style>` and react-native-web
  writes styles at run time, so styles need `'unsafe-inline'`; the bundle's two `eval` calls
  can't run in a browser; its fonts are its own `.ttf` files. A static check only: the
  widget's first deploy is the test in a browser.
- **Deployed 2026-11-07**, from the branch, before merging: 70 seconds of stack time. Only
  the function was replaced: CloudFormation made the new one, pointed every behaviour at it,
  then deleted the old one. The
  distribution was `Deployed` within minutes. `scripts/smoke-site.sh` and
  `scripts/smoke-pages.sh` both passed; the bucket was empty again afterwards. With
  `--pause`, a local page framing `/e/` was refused by the browser: "The page's settings blocked
  the loading of a resource (frame-ancestors) … because it violates the following directive:
  'frame-ancestors 'self''".
- **Smoke test, `scripts/smoke-pages.sh`:** placeholder pages uploaded by the script, then
  removed, and any real page left as it is. `/t/x?k=C` then
  `/t/x?k=D` is a cache hit the second time; `/s/` and `/e/` with any path or query return
  their shell; `www` redirects on every path; each path carries its own policy's headers.
  In a browser, a local page framing `/e/` is refused, its origin not being on the empty
  allowlist: `--pause` holds the placeholders up and prints that page. Allowing an origin is
  tested when the first partner is added.

**2 · `1-deploy-role`.** In the workload account: the GitHub OIDC identity provider, and one
role. No access keys anywhere.

- **Trust:** `token.actions.githubusercontent.com`, audience `sts.amazonaws.com`, subject
  `repo:js-jslog/harpguru:environment:harpguru.com`. An environment rather than a branch, so its
  protection rules in GitHub decide who may deploy, and no other workflow in the repo can.
- **Permissions:** list, put and delete in the `Pages` bucket only, abort a multipart upload
  there (added in the branch review, below), and `cloudfront:CreateInvalidation` on this
  distribution only.
- **The role's ARN goes into `harpguru` as a GitHub variable**, not into either repo's files:
  it carries the account ID.
- **Built 2026-11-08** as a stack of its own, `HarpguruGitHub`, in London beside the site: the
  provider is one per issuer per account, and Phase F's role for this repo's deploys will trust
  it too. The bucket and distribution arrive as weak cross-stack references, so `HarpguruSite`
  gains only two outputs: the pages bucket's ARN and the distribution's ID, with generated names
  starting `PublishOutput`. The two the workflow reads are older: `PagesBucketName`, from step
  1, and `DistributionId`, from Phase A's step 8. The role is named, `harpguru-pages-deploy`.
  The provider is the native `AWS::IAM::OIDCProvider`, with no thumbprints and no custom
  resource. The role may also `s3:AbortMultipartUpload` on the bucket's objects: the CLI uploads
  files over 8 MB in parts, and when one fails it aborts, which would otherwise be denied and
  leave the parts in the bucket, billed, with no lifecycle rule to remove them.
- **Deployed 2026-11-08**, from the branch, before merging: 43 seconds of stack time.
  `HarpguruSite` gained only its two outputs. `scripts/smoke-deploy-role.sh` passed all 13
  checks. **Re-checked 2026-11-12:** the script has 14 checks, and all 14 passed, abort
  included. `HarpguruGitHub` was created once, at 21:42 that evening, after abort was added at
  21:33, and the live role's policy lists `s3:AbortMultipartUpload`, so the role has had it
  from the start; the 13 was a miscount. Given no thumbprint, IAM recorded one itself. CDK's
  approval prompt for the IAM changes can't be answered from Claude Code's `!` prompt, so the
  deploy ran with
  `--require-approval never`, after the diff was read.
- **Smoke test, `scripts/smoke-deploy-role.sh`:** read-only. It reads the provider and the trust
  policy, and asks IAM's policy simulator what the role may do: list, put, delete and abort
  uploads in the pages bucket and invalidate the distribution, but not read objects, touch the
  site's bucket, invalidate another distribution or change this one. The simulator can't present
  a GitHub token, so the trust policy's real test is `harpguru`'s first workflow run.

**3 · `1-request-logs`.** CloudFront's standard logs, delivered to an S3 bucket in the workload
account, with a lifecycle rule deleting them after the retention the user chooses.

- They hold viewers' IP addresses. Phase D turns them into anonymous aggregates; until then
  they are personal data, which is the case for a short retention.
- **Verified 2026-11-09, before building:** standard logging (v2) delivers through CloudWatch
  Logs' vended delivery, as three resources: a delivery source, the distribution; a delivery
  destination, the bucket; and a delivery joining them. CloudFront's guide says all three are
  made in `us-east-1`, whatever region the bucket is in, so they get a small edge stack, and the
  bucket can stay in London. The legacy logging was ruled out: it writes with ACLs, which every
  bucket here has switched off. The account had no delivery source yet.
- **Built 2026-11-09.** The bucket, `RequestLogs`, is in `HarpguruSite`, beside the
  distribution: private, TLS only, SSE-S3, ACLs off, and a lifecycle rule deleting each file
  after 90 days, and clearing any upload left unfinished after a day. The delivery is a new
  stack, `HarpguruRequestLogsEdge`, in `us-east-1`, reading the distribution's ID from London as
  a weak reference; `HarpguruSite` already publishes it, for `HarpguruGitHub`, so it gains only
  the bucket, its policy and a `RequestLogsBucketName` output.
  - **Where:** under `cloudfront/` in the bucket, one Hive-style folder per day,
    `cloudfront/year=2026/month=11/day=09/`, so Phase D's Athena table can take its
    partitions from the path. For CloudFront, a prefix on the destination replaces the default
    `AWSLogs/<account id>/CloudFront/`, which keeps the account ID out of the keys.
  - **Format:** JSON, one object per line, gzip-compressed, read by Athena as it is.
    A destination's format can't be changed once made; Parquet would mean a new one.
  - **Fields:** CloudFront's defaults, read from the account with
    `aws logs describe-configuration-templates`, without cookies, which the site doesn't set,
    and with `c-country` and `cache-behavior-path-pattern` added, which aren't defaults and
    which Phase D's counts need.
  - **The bucket policy is CDK's.** If a delivery finds no statement it recognises, it adds its
    own to the bucket's policy, which the next deploy of `HarpguruSite` would remove. So CDK
    writes the two statements the CloudWatch guide gives, limited to this account's one source,
    `harpguru-request-logs`, and to `cloudfront/*`. The delivery recognised them: after the
    deploy the policy held CDK's three statements and no others.
  - **The bucket's name is generated by CDK**, not CloudFormation: CDK's `Bucket` refuses to
    be used from another region unless its name is known at synthesis. The distribution's ID
    crosses as a weak reference without that, because `Distribution` builds its ARN from it.
- **Smoke test, `scripts/smoke-request-logs.sh`:** reads the source, delivery and destination in
  `us-east-1`, the bucket's lifecycle rule and policy in London, then requests
  `/?smoke-request-logs=<marker>` and waits, 20 minutes by default, for that request's line to
  land. It checks the folders, that the line is JSON and which fields it has, and prints it
  without the IP address, port, forwarded-for address or user agent.
- **Deployed 2026-11-09 from the branch, and the smoke test passed.** `HarpguruSite` took 28
  seconds and `HarpguruRequestLogsEdge` 11. What the deploy showed:
  - **The request's line landed about 100 seconds after it was made**, in
    `cloudfront/year=2026/month=11/day=09/<distribution id>.2026-11-09-14.<id>.gz`: named by
    the hour and an ID, so an hour may have several files; gzip-compressed,
    `Content-Type: application/x-gzip`, encrypted with SSE-S3.
  - **Making the delivery wrote an empty `cloudfront/` object**, about a minute and a half before the request,
    seemingly a test write. Being empty, it adds no rows.
  - **Every value is a string**, numbers included (`"sc-bytes": "1982"`), and an empty field is
    `"-"`. Phase D's table casts them.
  - **`cs(Host)` is the distribution's own domain, `d….cloudfront.net`; `x-host-header` is
    `harpguru.com`.** Phase D counts by `x-host-header`.
  - **`c-country` was `GB` and `cache-behavior-path-pattern` was `*`**, the default behaviour,
    for a request to `/`.
- **Deploy:** `HarpguruSite` first, then `HarpguruRequestLogsEdge`; CDK orders them itself if
  both are named. The site's change only adds resources: the distribution is not touched,
  because v2 logging is configured outside it.
- **Cost:** CloudFront's guide says delivery to S3 is free, and CloudWatch's says vended delivery
  to S3 is billed per GB. At a few megabytes a month either is nothing; the bill will say which.

**4 · `1-aasa-browser-marker`.** The open-in-browser marker, which the app adds when the user
chooses to open a setup in the browser, must not open the app.

- **The marker is the path `/s/web`**, decided in `harpguru` on 2026-11-09: Android can't
  exclude by query parameter below Android 15, so a query marker was ruled out, and with it the
  planned exclusion. A setup link is always `/s/?<params>`, path exactly `/s/`.
- **So the change is one line of the AASA file:** the component `{ "/": "/s/*" }` becomes
  `{ "/": "/s/" }`, an exact path. A component with no `?` matcher ignores the query, so
  `/s/?<anything>` opens the app and `/s/web?<anything>` doesn't. No new behaviour:
  CloudFront already maps every `/s/` path to the one shell. Android's side is the app's intent
  filter, matching `android:path="/s/"`, in `harpguru`'s step 7.
- **Safe to ship before the app:** v18.5.0 has no `associatedDomains`, so nothing claims the
  links yet.
- **`scripts/smoke-site.sh` now checks the served AASA is this repo's**, compared as JSON, so a
  deploy that changed it can be seen to have reached the edge.
- **Apple doesn't fetch the file from the site.** Devices read it from Apple's CDN,
  `https://app-site-association.cdn-apple.com/a/v1/harpguru.com`, which said
  `Cache-Control: max-age=21600`, six hours, on 2026-11-11 and still held `/s/*`. Phase A's
  plan allowed "a day" for a change to reach devices, which this neither confirms nor
  contradicts: the header is how long a fetched copy is reused, not how often Apple fetches.
  Check it there before a device test of step 7.
- **Deployed 2026-11-11, from the branch**, before merging: 45 seconds of stack time. Only the
  two file uploads ran again, both taking the new zip of `site/`; the distribution and buckets
  were untouched. The AASA upload's invalidation of `/*` completed at 22:02. Then
  `scripts/smoke-site.sh` passed, its new check included, the served file being
  `[{"/":"/s/"}]`, and `scripts/smoke-pages.sh` passed, leaving the bucket's 13 real objects as
  they were. Apple's CDN still held `/s/*` a minute later, as expected, and carried
  `[{"/":"/s/"}]` when next checked, 2026-11-12 09:17 UTC; when it changed in between isn't
  known.

**The first deploy, 2026-11-11.** `harpguru`'s #182 merged to `master`, and its
`deploy-widget.yml` ran 21:43:31 to 21:44:34 UTC, successfully: build 40 seconds, deploy 16.
`release.yml` ran beside it and tagged `v18.5.0`. Checked from here the same evening:

- **The trust policy's first real test passed.** CloudTrail in `eu-west-2` holds one
  `AssumeRoleWithWebIdentity`, at 21:44:22, by a `WebIdentityUser` named
  `repo:js-jslog/harpguru:environment:harpguru.com`, from `token.actions.githubusercontent.com`,
  audience `sts.amazonaws.com`, for `harpguru-pages-deploy`, session `GitHubActions`, with no
  error. None in `us-east-1`: the action uses the regional endpoint.
- **The pages bucket holds 13 objects**: one bundle file,
  `w/_expo/static/js/web/index-<hash>.js`, 1.8 MB, `public, max-age=31536000, immutable`;
  `s/index.html`, `e/index.html` and ten `t/<slug>/index.html`, each `no-cache`. All
  `text/…` as they should be, and SSE-S3.
- **The invalidation ran**: `/e/*`, `/t/*` and `/s/*`, created 21:44:30, `Completed`.
- **The live pages load with no CSP violation**, in headless Chromium 131 at 1280×720 and
  390×844, listening for `securitypolicyviolation` events, console errors and failed requests:
  `/t/major-diatonic`, `/s/?t=major-diatonic&k=C&p=2&s=blues`, the same at `/s/web`, and
  `/e/?t=major-diatonic&k=C&p=1&s=major`. Each fetched the page and the bundle, and nothing
  else; headless Chromium doesn't fetch the icon, the site bucket's `/icon.png`, which `curl`
  found served as `image/png`.
  `/t/no-such-tuning` returns the site's 404 page, with a 404. A page on `http://localhost`
  framing `/e/` was refused under `frame-ancestors 'self'`, and framing `/s/` under
  `'none'`.
- **The request logs record those views**, query strings included, about two minutes later.
  `cs-uri-stem` is the path the viewer asked for, `/s/web` or `/t/major-diatonic`, not the
  object the function mapped it to, and `cache-behavior-path-pattern` names the behaviour.
- **What the logs don't see:** the pages correct their own address after loading, with
  `history.replaceState` and no request, as `harpguru`'s URL format intends ("reading is
  lenient, writing is canonical"). `/t/major-diatonic` became `?p=2`, its first preset, and
  `s=blues` became the degrees it stands for, `d=1,3b,4,5b,5,7b`. The logs keep the URL as it
  was opened, which is what Phase D wants to count.
- **`no-cache` pages are revalidated, not refetched**: `CachingOptimized`'s minimum TTL of one
  second holds them that long, then CloudFront asks S3, and an unchanged page is a
  `RefreshHit`.
- **`assetlinks.json` carries the fingerprint received on 2026-11-06 as Play's app signing
  key**, not the upload key, and Google's Digital Asset Links API returns it for
  `com.jslog.harpguru`.

**5 · `1-privacy-notice`.** Pulled forward from Phase D, where the roadmap's bullet "A privacy
notice for harpguru.com, which shouldn't wait for the rest of this phase" (harpguru #187)
asked for it: the request logs have held viewers' IP addresses since step 3, the pages went live
on 2026-11-11, and nothing on the site said so. `harpguru`'s v18.6.0 share button sends more
people to `/s/`.

- **The logs stop recording IP addresses**, in all three fields that carry one: `c-ip`;
  `x-forwarded-for`, which AWS's field reference says holds "the IP address of the viewer that
  originated the request" when they come through a proxy; and `c-port`, meaningless without
  the address. Cookies were already left out at step 3. 31 fields remain. The user agent and
  referrer stay: Phase D needs them to tell browsers from bots and to count embeds per partner
  site, and neither names a person alone.
- **The country stays.** CloudFront works out `c-country` from the address at the edge, "as
  determined by the viewer's IP address", and nothing in AWS's documentation ties it to `c-ip`
  being logged. The smoke test now checks both: no IP field in a new line, and a two-letter
  country.
- **Changed in place.** `AWS::Logs::Delivery`'s `RecordFields` updates without replacing the
  delivery: the diff showed an update, and the deploy took 9 seconds. Before it, the live
  delivery had 34 fields, the three IP fields among them, as the repo said.
- **The files already written keep their addresses** and age out under the 90-day rule, the
  last by the end of February 2027. The user's choice: deleting them would lose the first weeks
  of views, and the notice says when the addresses stopped.
- **The notice is `site/privacy.html`, served at `https://harpguru.com/privacy`**: the
  viewer-request function maps that exact path to the file, so the address the app and the pages
  link to has no extension. The landing page and the 404 page link to it. It covers what the ICO
  lists as always required, read 2026-11-27: who the controller is and how to reach them, the
  purposes, the lawful basis and, for legitimate interests, what they are, how long, the rights,
  the right to object set apart, and the right to complain to the ICO, linked rather than given
  as an address, since its head office moved in September 2026. Wording approved by the user;
  not legal advice.
- **The controller is named, by the user's choice**, and the contact is `contact@harpguru.com`,
  the site's public role address, already named throughout this repo.
- **Deployed 2026-11-27, from the branch**, before merging: `HarpguruSite` 84 seconds, the function
  and the two uploads; `HarpguruRequestLogsEdge` 9 seconds. `scripts/smoke-site.sh` passed,
  `/privacy` included, and so did `scripts/smoke-request-logs.sh`, with two new checks: its
  request at 22:08 UTC landed within 6 minutes with no IP field and `c-country` `GB`. The
  change took effect at once, though AWS allows 12 hours.

## Cost

Near nothing over Phase A: two more buckets' storage, CloudFront Function invocations at
$0.10 per million, and a few megabytes of logs a month. No new fixed monthly charge.

## Inputs needed from the user

- Received 2026-11-09: **#2a, the GitHub settings, are made.** The `harpguru.com` environment
  in `js-jslog/harpguru` is restricted to deployments from `master`, so, since the role trusts
  only jobs in that environment, only `master` can deploy. It holds three environment
  variables, which the deploy workflow reads as `${{ vars.<name> }}`:

  | Variable | Value, from |
  | --- | --- |
  | `AWS_PAGES_DEPLOY_ROLE_ARN` | `HarpguruGitHub`'s `PagesDeployRoleArn` output |
  | `AWS_PAGES_BUCKET` | `HarpguruSite`'s `PagesBucketName` output |
  | `AWS_DISTRIBUTION_ID` | `HarpguruSite`'s `DistributionId` output |

  Variables, not secrets: none is secret, but the ARN carries the account ID, so none goes in
  either repo's files. The bucket and distribution are variables too, because the role can't
  read stack outputs.
- Received 2026-11-07: #2's GitHub environment is **`harpguru.com`**; #3's logs are kept
  **90 days**.

## Decisions

- 2026-11-07: **setup links are self-describing URLs, made by a share button in the app.**
  No API, DynamoDB or WAF in Phase B; they move to Phase C, where tuning documents need them.
  The user's choice; the reasoning is in the roadmap's "Settled since writing".
- 2026-11-07: **configuration and cell interaction never share a page**; `/t/` validates its
  parameters against its own option lists. The user's choice; the table is in the roadmap's
  locked decisions.
- 2026-11-07: **links open the app first**, which asks where the setup goes or hands it to the
  browser. The user's choice.
- 2026-11-07: **the pages get a second bucket**, so the site's pruning upload can never delete
  them. Proposed by the agent.
- 2026-11-07: **the deploy job runs in a GitHub environment named `harpguru.com`, and request
  logs are kept 90 days.** Proposed by the agent, accepted by the user.
- 2026-11-07: **one viewer-request function on every behaviour**, `harpguru-viewer-request`,
  replacing `harpguru-www-redirect`, because a behaviour takes only one, and every one needs the
  redirect. Proposed by the agent.
- 2026-11-07: **every behaviour uses the managed `CachingOptimized` policy**, rather than a
  custom one with a short TTL: cache lifetimes are set per file by `harpguru`'s upload, and its
  deploys invalidate. Proposed by the agent.
- 2026-11-07: **request logs arrive in Phase B's step 3**, overtaking Phase A's 2026-11-06
  choice of none until Phase D: counting which setups and embeds are opened is now what makes
  the logs worth reading. Settled with the user's 90-day retention, above.
- 2026-11-07: **the GitHub OIDC provider arrives in Phase B**, for `harpguru`'s deploys, not
  Phase F. The roadmap already required it in "How the two connect"; its Phase F line now
  covers this repo's own deploys. Proposed by the agent.
- 2026-11-08: **the provider and role get a stack of their own, `HarpguruGitHub`**, rather than
  joining `HarpguruSite`: the provider is account-wide and outlives any one site. Proposed by
  the agent.
- 2026-11-08: **the deploy role may also abort multipart uploads** in the pages bucket, beyond
  the planned list, put and delete, so a failed upload of a file over 8 MB leaves nothing
  billed behind. Proposed by the agent in the branch review, accepted by the user.
- 2026-11-09: **request logs use standard logging (v2), delivered from a stack of its own in
  `us-east-1`, `HarpguruRequestLogsEdge`, to a bucket in London in `HarpguruSite`.** The legacy
  logging needs bucket ACLs, which are off everywhere here. Proposed by the agent.
- 2026-11-09: **the logs are JSON, filed by day in Hive-style folders, with CloudFront's default
  fields less cookies, plus the country and the behaviour's path pattern.** JSON over Parquet
  because it can be read by eye, and nothing at this scale needs Parquet's cheaper scans; Phase D
  can change it with a new destination. Proposed by the agent.
- 2026-11-27: **the request logs drop `c-ip`, `x-forwarded-for` and `c-port`, and keep the user
  agent and referrer**; the files already written age out rather than being deleted. The user's
  choices, from options the agent set out, after harpguru's roadmap raised the privacy notice.
- 2026-11-27: **a privacy notice at `/privacy`**, naming the user as controller, with
  `contact@harpguru.com` as the contact. The user's choices; wording drafted by the agent,
  approved by the user.
